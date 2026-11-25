# tabcat-server in a browser, with the extension: not connected, its pages say how to connect; then the first
# account (an admin) is made on first visit; the
# admin page lists it and adds a user; the dashboard opens signed in, with Account in Settings; connected,
# the extension links up with it there; signed out, it asks to sign in again.
# (Needs fastapi and uvicorn: pip install fastapi uvicorn)
import os, sys, tempfile, threading
from harness import *
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'server'))
import uvicorn
from tabcat_server import config as C
from tabcat_server.app import create_app

PORT = 8766
SERVER = f'http://tabcat.localhost:{PORT}'
WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'web')
DATA = tempfile.mkdtemp()
srv = uvicorn.Server(uvicorn.Config(create_app(C.load(DATA, dashboard=WEB)), host='127.0.0.1', port=PORT, log_level='warning'))
threading.Thread(target=srv.run, daemon=True).start()
while not srv.started: time.sleep(.05)

errors = []
with sync_playwright() as p:
    ctx, sw = launch(p, manifest={'host_permissions': ['*://tabcat.localhost/*']})
    d = ctx.new_page(); d.on('pageerror', lambda e: errors.append(str(e)))
    d.set_viewport_size({'width': 1300, 'height': 800})
    d.goto(SERVER + '/'); d.wait_for_load_state('networkidle')
    ext = sw.url.rsplit('/', 1)[0]
    # not connected yet, tabcat installed: the setup page asks to use it on this server (nothing of installing);
    # Connect opens tabcat's window about it
    check(until(lambda: d.url.endswith('/setup') and not d.is_visible('#username') and 'Use tabcat on this server?' in d.inner_text('#form')
                and f'tabcat.localhost:{PORT}' in d.inner_text('#form') and 'Install' not in d.inner_text('#form')),
          f"not connected yet: the setup page asks to use tabcat here, not the form ({d.url}, {d.inner_text('#form')[:80]!r})")
    check(d.get_attribute('#form a.btn', 'href') == 'https://tabcat.ghyeok.com/explore', 'and below, find other servers')
    with ctx.expect_page() as w: d.click('#form button.btn.primary')
    cw = w.value; cw.wait_for_load_state()
    check(until(lambda: cw.inner_text('#asked') == SERVER), f"Connect: tabcat's window asks about this server ({cw.url})")
    cw.close()
    # no tabcat (a browser without it): installing it, only
    bare = p.chromium.launch(); b = bare.new_page(); b.goto(SERVER + '/')
    check(until(lambda: 'tabcat extension not found.' in b.inner_text('#form')) and 'connect' not in b.inner_text('#form').lower(), f"no tabcat: the setup page says to install it, only ({b.inner_text('#form')[:100]!r})")
    bare.close()
    c = ctx.new_page(); c.goto(f'{ext}/connect.html'); time.sleep(.3)
    c.evaluate(f"chrome.runtime.sendMessage({{ cmd: 'connectServer', args: {{ origin: '{SERVER}' }} }})")
    d.wait_for_selector('#username', timeout=15000)
    check(d.url.endswith('/setup') and d.is_visible('#username'), f'connected (it loads again): make the first account ({d.url})')
    # a page on this computer in front: a tabcat server (it answers /api/hello) is one to switch to (or, not connected,
    # to fill in); the dashboard alone served there isn't
    import harness; harness.serve()
    sw.evaluate("globalThis.__titles = []; const up = chrome.contextMenus.update.bind(chrome.contextMenus); chrome.contextMenus.update = (...a) => { if (a[0] === 'server' && a[1]?.title) __titles.push(a[1].title); return up(...a); }; 0")
    loc = ctx.new_page(); loc.goto(f'http://localhost:{PORT}/'); loc.bring_to_front()
    check(until(lambda: (sw.evaluate('__titles') or [''])[-1] == f'Switch to localhost:{PORT}…'), f"a tabcat server on localhost in front: switch to it ({sw.evaluate('__titles')[-1:]})")
    plain = ctx.new_page(); plain.goto(f'http://localhost:{harness.PORT}/'); plain.bring_to_front()
    check(until(lambda: (sw.evaluate('__titles') or [''])[-1].startswith('Disconnect')), f"the dashboard alone on localhost: not a server ({sw.evaluate('__titles')[-1:]})")
    loc.close(); plain.close()
    # a server from before /api/hello (1.0.0: /api/server only): its page says it's one, asked by the extension
    import functools, http.server, json as J
    class Old(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if self.path.startswith('/api/server'):
                body = J.dumps({'tabcat': True, 'version': '1.0.0'}).encode()
                self.send_response(200); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(body)
            elif self.path.startswith('/api/'): self.send_error(404)
            else: super().do_GET()
    OLD = PORT + 3
    old_srv = http.server.ThreadingHTTPServer(('localhost', OLD), functools.partial(Old, directory=WEB))
    threading.Thread(target=old_srv.serve_forever, daemon=True).start()
    o = ctx.new_page(); o.goto(f'http://localhost:{OLD}/'); o.bring_to_front()
    check(until(lambda: (sw.evaluate('__titles') or [''])[-1] == f'Switch to localhost:{OLD}…'), f"a server from before /api/hello on localhost: switch to it all the same ({sw.evaluate('__titles')[-1:]})")
    # its dashboard, not connected to (never yet, or disconnected since): as anyone first coming, use tabcat on this
    # server? (Connect, find others), no window popping up asking to allow it
    check(until(lambda: o.wait_for_timeout(100) or o.is_visible('#no-ext-server')) and o.inner_text('#no-ext-title') == 'Use tabcat on this server?'
          and not o.is_visible('#no-ext-allow'), f"a server's dashboard on this computer, not connected: use tabcat on this server? ({o.inner_text('#no-ext-title')!r})")
    o.wait_for_timeout(1500)
    check(not [pg for pg in ctx.pages if 'allow.html' in pg.url and f'localhost%3A{OLD}' in pg.url], 'and no window asking to allow it')
    with ctx.expect_page() as w: o.click('#no-ext-connect')
    cw = w.value; cw.wait_for_load_state()
    check(until(lambda: cw.inner_text('#asked') == f'http://localhost:{OLD}'), f"Connect: tabcat's window asks about it ({cw.url})")
    cw.close()
    o.close()
    for pg in [pg for pg in ctx.pages if 'allow.html' in pg.url]: pg.close()
    # asked about a page on this computer: a tabcat server is offered connecting (allowed only, it'd show the
    # browser's own data, with nothing to disconnect); the dashboard alone, allowing
    for at, want in ((PORT, 'Connect to this tabcat server?'), (harness.PORT, 'Let this page use tabcat?')):
        a = ctx.new_page(); a.goto(f"{ext}/allow.html?origin=http%3A%2F%2Flocalhost%3A{at}")
        check(until(lambda: a.inner_text('.brand') == want), f"the allow window for localhost:{at}: {want!r} ({a.inner_text('.brand')!r}, {a.inner_text('#go')!r})")
        a.close()
    # the toolbar popup: no saving before the server is set up (and signed in); what to do instead
    def popup():
        pp = ctx.new_page(); pp.goto(sw.url.replace('background.js', 'popup.html'))
        try: pp.wait_for_selector('#server-card:visible, #save-card:visible', timeout=5000)  # (it asks the server first)
        except Exception: pass
        time.sleep(.4)
        out = (pp.is_visible('#server-card'), pp.inner_text('#server-card') if pp.is_visible('#server-card') else '', pp.is_visible('#save-card'), pp.is_visible('#suspend') or pp.is_visible('#open'))
        pp.close(); return out
    pop = popup()
    check(pop[0] and 'isn’t ready' in pop[1] and 'Set up' in pop[1] and not pop[2] and not pop[3], f'popup, server not set up: none of tabcat, set it up first {pop}')
    # the right-click menu's saving items: greyed out meanwhile, back once signed in (watched where the
    # extension sets them: the browser can't be asked)
    sw.evaluate("self.__menu = {}; const up = chrome.contextMenus.update.bind(chrome.contextMenus); chrome.contextMenus.update = (id, p, cb) => { if ('enabled' in p) __menu[id] = p.enabled; return up(id, p, cb); }; 0")
    d.reload(); d.wait_for_selector('#username')
    menu = until(lambda: (m := sw.evaluate('__menu')) and all(m.get(k) is False for k in ('go-tabcat', 'save-tab', 'save-link', 'save-window', 'suspend', 'dedupe')) and m) or sw.evaluate('__menu')
    check(all(menu.get(k) is False for k in ('go-tabcat', 'save-tab', 'save-link', 'save-window', 'suspend', 'dedupe')), f'menu, server not set up: all of tabcat greyed out {menu}')
    bg = d.evaluate("getComputedStyle(document.querySelector('#go')).backgroundColor")
    check('300' in bg, f"in tabcat's own purple, with no look kept yet ({bg})")
    # the password's show button shows it and its repeat at once; again, both hidden; the slash draws in
    d.fill('#password', 'correct horse'); d.fill('#again', 'correct horse')
    d.bring_to_front()  # (a background tab's transitions don't run)
    eyes = d.locator('.pw-eye')
    check(eyes.count() == 2 and d.evaluate("getComputedStyle(document.querySelector('.pw-eye .slash')).strokeDashoffset") in ('0', '0px'), 'each password field has a show button, the eye slashed (hidden)')
    eyes.nth(1).click()
    until(lambda: d.evaluate("[...document.querySelectorAll('.pw input')].map(i => i.type)") == ['text', 'text'] and d.evaluate("getComputedStyle(document.querySelector('.pw-eye .slash')).strokeDashoffset") == '23px')
    shown = d.evaluate("[...document.querySelectorAll('.pw input')].map(i => i.type)")
    dash = d.evaluate("getComputedStyle(document.querySelector('.pw-eye .slash')).strokeDashoffset")
    check(shown == ['text', 'text'] and dash == '23px', f"one shows both; the eye unslashed, as the text now is ({shown}, {dash})")
    d.focus('#password'); d.keyboard.press('Tab')
    check(d.evaluate('document.activeElement.id') == 'again', f"Tab goes from the password on to its repeat, past the show button ({d.evaluate('document.activeElement.id')})")
    d.keyboard.press('Tab')  # (on to the button)
    ring = d.evaluate("(() => { const cs = getComputedStyle(document.activeElement); return [document.activeElement.id, cs.outlineStyle, cs.outlineWidth]; })()")
    check(ring[1] == 'solid' and ring[2] == '1px', f'a focused button: the thin accent ring, as on the dashboard ({ring})')
    eyes.nth(0).click()
    check(until(lambda: d.evaluate("[...document.querySelectorAll('.pw input')].map(i => i.type)") == ['password', 'password']), 'again: both hidden')
    d.fill('#username', 'boss'); d.fill('#name', 'The Boss'); d.click('#go')
    d.wait_for_url('**/admin'); d.wait_for_selector('#users tr')
    pop = popup()
    check(not pop[0] and pop[2] and pop[3], f'popup, signed in: all of it as ever {pop}')
    menu = until(lambda: (m := sw.evaluate('__menu')) and all(m.get(k) is True for k in ('go-tabcat', 'save-tab', 'suspend', 'dedupe')) and m) or sw.evaluate('__menu')
    check(all(menu.get(k) is True for k in ('go-tabcat', 'save-tab', 'suspend', 'dedupe')), f'menu, signed in: all of it back {menu}')
    check(d.locator('#users tr').count() == 1 and 'boss' in d.inner_text('#users'), 'the admin page lists it')
    d.fill('#add-name', 'kid'); d.fill('#add-pw', 'kidpass99'); d.click('#add-form button[type=submit]')
    d.wait_for_function("document.querySelectorAll('#users tr').length === 2", timeout=5000)
    check(d.locator('#users tr').count() == 2, 'and adds a user')
    d.locator('#signup input[value=invite]').check()
    d.wait_for_function("document.querySelector('#settings-msg').textContent", timeout=5000)
    check('Saved' in d.inner_text('#settings-msg'), 'sign-up is set to by invitation')
    d.click('#invite-form button[type=submit]'); d.wait_for_selector('#invites code', timeout=5000)
    check(d.locator('#invites code').count() == 1, 'an invitation is made')
    check('github' not in d.inner_text('#info').lower() and 'web' in d.inner_text('#info'), 'the server tells where its dashboard comes from')
    gap = d.evaluate("document.querySelector('#backup-now').getBoundingClientRect().top - document.querySelector('#backups').closest('table').getBoundingClientRect().bottom")
    check(gap >= 12, f'Backups: Back up now apart from the list above it ({gap}px)')
    # an automatic backup skipped, nothing new since the newest: that one says so (told from one missed)
    import json as _json
    newest = d.locator('#backups tr').first.get_attribute('data-key')
    st = os.path.join(DATA, 'backups', 'state.json'); state = _json.load(open(st))
    state['skipped'] = {'at': time.time(), 'same': newest}; _json.dump(state, open(st, 'w'))
    d.reload(); d.wait_for_selector('#backups tr .backup-same', timeout=10000)
    check('No change since' in d.inner_text('#backups tr:first-child'), f"Backups: one skipped, the newest says nothing changed since ({d.inner_text('#backups tr:first-child')!r})")
    # the dashboard: linked up, the board; Settings has the account. (Going to its address in a tab, the
    # extension shows it in its own pinned tab, as on tabcat.ghyeok.com, and that tab goes back)
    with ctx.expect_page(lambda pg: pg.url.startswith(SERVER), timeout=15000) as opened:
        d.goto(SERVER + '/')
    dash = opened.value
    dash.on('pageerror', lambda e: errors.append(str(e)))
    dash.set_viewport_size({'width': 1300, 'height': 800})
    dash.wait_for_selector('.ws-item', timeout=15000); until(lambda: dash.get_attribute('#btn-account', 'title') == 'The Boss\nboss'); settle(dash)
    d = dash
    check(d.evaluate("document.querySelector('#no-ext').hidden"), 'connected: the board')
    check(d.is_visible('#btn-account') and d.get_attribute('#btn-account', 'title') == 'The Boss\nboss', "the sidebar's Account button, its tooltip saying who (the name, the username)")
    d.click('#ws-toggle'); time.sleep(.5)
    check(d.get_attribute('#btn-account', 'title') == 'The Boss\nboss', f"collapsed too: the name and username, not the word Account ({d.get_attribute('#btn-account', 'title')!r})")
    d.click('#ws-toggle'); settle(d)
    d.click('#btn-settings'); time.sleep(.4)
    check(not d.locator('#settings #account-name').count(), 'Settings has no account part any more')
    d.keyboard.press('Escape'); settle(d)
    d.click('#btn-account')
    check(until(lambda: d.is_visible('#account') and d.inner_text('#account-name') == 'The Boss' and d.inner_text('#account-role').startswith('boss') and d.is_visible('#account-admin')), 'the Account dialog shows the account (its name, then the username), and the admin page for an admin')
    # boss's look: dark, green (theirs only: see kid below)
    sw.evaluate("chrome.storage.local.get('tabcat:settings').then(r => chrome.storage.local.set({'tabcat:settings': {...r['tabcat:settings'], theme: 'dark', accent: 'green'}}))"); time.sleep(.3)
    # something of boss's: theirs only
    sw.evaluate("chrome.storage.local.get('tabcat').then(r=>{const s=r.tabcat; s.workspaces.push({id:'bossws',type:'workspace',name:'BossOnly',symbol:'',description:'',categories:[{id:'bossc',type:'category',name:'C',groups:[]}]}); return chrome.storage.local.set({tabcat:s})})")
    time.sleep(.6)
    d.keyboard.press('Escape'); settle(d)
    # signed out: the dashboard asks to sign in again
    d.evaluate("fetch('/api/logout', { method: 'POST' })"); time.sleep(.3)
    d.reload(); d.wait_for_url('**/login*'); d.wait_for_selector('#username', timeout=10000)
    at = d.evaluate('location.pathname')
    check(at == '/login', f'signed out, the dashboard asks to sign in ({at})')
    pop = popup()
    check(pop[0] and 'Sign in' in pop[1] and not pop[2] and not pop[3], f'popup, signed out: none of tabcat, sign in first {pop}')
    with ctx.expect_page(lambda pg: pg.url.endswith('/login'), timeout=10000):
        res = c.evaluate("chrome.runtime.sendMessage({ cmd: 'saveTabs', args: { tabs: [{ url: 'https://example.com/', title: 'x' }] } })")
    check(res.get('result') is None, f'saving anyway (a shortcut, the menu): not saved, the sign-in page opens ({res})')
    d.fill('#username', 'kid'); d.fill('#password', 'kidpass99'); d.click('#go'); d.wait_for_url(SERVER + '/'); d.wait_for_selector('.ws-item', timeout=15000)
    d.click('#btn-account'); d.wait_for_function("document.querySelector('#account-name').textContent === 'kid'", timeout=5000)
    check(d.inner_text('#account-name') == 'kid' and not d.is_visible('#account-admin'), 'a user signs in: no admin page for them')
    look = sw.evaluate("chrome.storage.local.get('tabcat:settings').then(r => [r['tabcat:settings'].theme, r['tabcat:settings'].accent])")
    check(look == ['auto', 'purple'], f"each account has its own look: kid, who never set one, gets the defaults ({look})")
    names = lambda: d.evaluate("[...document.querySelectorAll('.ws-item')].map(e => e.querySelector('.name').textContent)")
    check('BossOnly' not in names(), f"each account has its own data: kid doesn't see boss's ({names()})")
    d.keyboard.press('Escape'); settle(d)
    d.evaluate("fetch('/api/logout', { method: 'POST' })"); time.sleep(.3)
    d.reload(); d.wait_for_selector('#username', timeout=10000)
    d.fill('#username', 'boss'); d.fill('#password', 'correct horse'); d.click('#go'); d.wait_for_url(SERVER + '/'); d.wait_for_selector('.ws-item', timeout=15000)
    check(until(lambda: 'BossOnly' in names()), f"and boss's is back for boss ({names()})")
    look = sw.evaluate("chrome.storage.local.get('tabcat:settings').then(r => [r['tabcat:settings'].theme, r['tabcat:settings'].accent])")
    if look != ['dark', 'green'] or d.evaluate("document.documentElement.dataset.theme") != 'dark':
        until(lambda: sw.evaluate("chrome.storage.local.get('tabcat:settings').then(r => [r['tabcat:settings'].theme, r['tabcat:settings'].accent])") == ['dark', 'green'] and d.evaluate("document.documentElement.dataset.theme") == 'dark')
        look = sw.evaluate("chrome.storage.local.get('tabcat:settings').then(r => [r['tabcat:settings'].theme, r['tabcat:settings'].accent])")
    check(look == ['dark', 'green'] and d.evaluate("document.documentElement.dataset.theme") == 'dark', f"and boss's look with it ({look})")
    check(not errors, f'no page errors {errors}')
    ctx.close()
srv.should_exit = True
done()
