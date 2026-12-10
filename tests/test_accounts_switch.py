# Several accounts in one browser, on the user's own tabcat server: the Account dialog's arrow opens the
# other accounts; adding one signs in beside the first; picking one opens the dashboard as it (its data);
# one can be signed out of from the list; signing out goes on to the next.
# (Needs fastapi and uvicorn: pip install fastapi uvicorn)
import os, sys, tempfile, threading
from harness import *
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'server'))
import uvicorn
from tabcat_server import config as C
from tabcat_server.app import create_app
import tabcat_server.app as A
A.API_PER_MINUTE = 100_000  # (every page here from one address, many at once: not held back as too many)

PORT = 8767
SERVER = f'http://tabcat.localhost:{PORT}'
WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'web')
APP = create_app(C.load(tempfile.mkdtemp(), dashboard=WEB))
srv = uvicorn.Server(uvicorn.Config(APP, host='127.0.0.1', port=PORT, log_level='warning'))
threading.Thread(target=srv.run, daemon=True).start()
while not srv.started: time.sleep(.05)

errors = []
with sync_playwright() as p:
    ctx, sw = launch(p, manifest={'host_permissions': ['*://tabcat.localhost/*']})
    d = ctx.new_page(); d.on('pageerror', lambda e: errors.append(str(e)))
    d.goto(SERVER + '/'); time.sleep(1)
    ext = sw.url.rsplit('/', 1)[0]
    c = ctx.new_page(); c.goto(f'{ext}/connect.html'); time.sleep(.3)
    c.evaluate(f"chrome.runtime.sendMessage({{ cmd: 'connectServer', args: {{ origin: '{SERVER}' }} }})")
    d.wait_for_selector('#username', timeout=15000); d.bring_to_front()
    d.fill('#username', 'boss'); d.fill('#password', 'correct horse'); d.fill('#again', 'correct horse'); d.click('#go')
    d.wait_for_url('**/admin'); d.wait_for_selector('#users tr')
    d.fill('#add-name', 'kid'); d.fill('#add-pw', 'kidpass99'); d.click('#add-form button[type=submit]'); until(lambda: 'kid' in d.inner_text('#users'))
    with ctx.expect_page(lambda pg: pg.url.startswith(SERVER), timeout=15000) as opened:
        d.goto(SERVER + '/')
    d = opened.value; d.on('pageerror', lambda e: errors.append(str(e))); d.bring_to_front()
    d.set_viewport_size({'width': 1200, 'height': 800}); d.wait_for_selector('.ws-item', timeout=15000); time.sleep(1)
    sw.evaluate("chrome.storage.local.get('tabcat').then(r=>{const s=r.tabcat; s.workspaces.push({id:'bossws',type:'workspace',name:'BossOnly',symbol:'',description:'',categories:[{id:'bossc',type:'category',name:'C',groups:[]}]}); return chrome.storage.local.set({tabcat:s})})")
    names = lambda: d.evaluate("[...document.querySelectorAll('.ws-item')].map(e => e.querySelector('.name').textContent)")
    who = lambda: d.inner_text('#account-name')
    until(lambda: 'BossOnly' in names())

    d.click('#btn-account'); settle(d)
    d.click('#account-more')
    check(until(lambda: d.is_visible('#account-list') and d.get_attribute('#account-more', 'aria-expanded') == 'true' and d.locator('.account-other').count() == 0 and d.is_enabled('.account-add')),
          'the arrow opens the other accounts: none yet, Add another account')
    d.click('.account-add'); d.wait_for_url('**/login?add=1', timeout=10000); d.wait_for_selector('#username:visible')
    check(until(lambda: d.is_visible('#back-btn') and d.is_hidden('#other')), 'adding one: the sign-in page, Back beside Sign in')  # (shown once the page has asked the extension)
    d.fill('#username', 'kid'); d.fill('#password', 'kidpass99'); d.click('#go')
    d.wait_for_url(SERVER + '/'); d.wait_for_selector('.ws-item', timeout=15000); until(lambda: who() == 'kid'); settle(d)
    d.click('#btn-account'); settle(d)
    check(who() == 'kid' and 'BossOnly' not in names(), f"signed in as kid beside boss: kid's dashboard ({who()}, {names()})")
    d.click('#account-more')
    check(until(lambda: [n.split('\n')[0] for n in d.locator('.account-other .account-name').all_inner_texts()] == ['boss']), 'boss is among the other accounts')
    # (what the page's root is through the switch, recorded as it changes, in this page and the one loaded in its
    # place (kept in sessionStorage): some of it lasts a moment only. Asked by evaluate, not wait_for_function, which the
    # server's Content-Security-Policy keeps from running in a page the extension opened)
    record = """(() => { const note = () => { const root = document.documentElement, boot = document.querySelector('#boot'); if (!root) return;
        const all = JSON.parse(sessionStorage.getItem('__classes') || '[]'); all.push([root.className, boot ? getComputedStyle(boot).opacity : '']);
        sessionStorage.setItem('__classes', JSON.stringify(all.slice(-400))); };
      new MutationObserver(note).observe(document, { attributes: true, subtree: true, attributeFilter: ['class'] }); setInterval(note, 16); })()"""
    d.add_init_script(record); d.evaluate(f"() => {{ sessionStorage.removeItem('__classes'); {record}; }}")
    d.click('.account-other .account-pick')
    seen = lambda: d.evaluate("JSON.parse(sessionStorage.getItem('__classes') || '[]')")
    check(until(lambda: any('booting' in c.split() and float(o or 0) > .95 for c, o in seen()), 5), 'switching: the spinner comes up as the dashboard goes')
    check(until(lambda: any('opening' in c.split() for c, _ in seen()), 15), 'and the dashboard opens again')
    check(not d.evaluate("document.documentElement.classList.contains('reloaded')"), 'and the dashboard opens as another account would come, not as a reload')
    d.wait_for_selector('.ws-item', timeout=15000); until(lambda: who() == 'boss' and 'BossOnly' in names()); settle(d)
    d.click('#btn-account'); settle(d)
    check(who() == 'boss' and 'BossOnly' in names(), f"picked: the dashboard opens as boss, with boss's data ({who()}, {names()})")
    d.click('#account-more'); until(lambda: d.locator('.account-other').count() == 1); settle(d)
    d.click('.account-other .account-out')
    check(until(lambda: d.locator('.account-other').count() == 1 and 'armed' in d.get_attribute('.account-other .account-out', 'class')), 'the first click on × only asks: a red Sign out in its place')
    d.mouse.move(5, 5)
    check(until(lambda: 'armed' not in d.get_attribute('.account-other .account-out', 'class')), 'the pointer leaving: back to ×')
    settle(d); d.click('.account-other .account-out'); until(lambda: 'armed' in d.get_attribute('.account-other .account-out', 'class')); settle(d)
    d.click('.account-other .account-out')
    check(until(lambda: d.locator('.account-other').count() == 0), 'pressed again: kid signed out of, gone from the list')
    d.keyboard.press('Escape'); settle(d)
    # the account in use signed out of elsewhere: the next takes over, the dashboard saying so
    d.evaluate("fetch('/api/login', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({username: 'kid', password: 'kidpass99'})})"); time.sleep(.4)
    APP.state.db.run("delete from sessions where user_id = (select id from users where username = 'kid')")
    d.goto(SERVER + '/'); d.wait_for_selector('.ws-item', timeout=15000)
    check(until(lambda: 'boss' in d.evaluate("document.querySelector('#toast')?.innerText || ''") and 'switched' not in d.url), f"kid's sign-in ended elsewhere: boss takes over, a toast says so ({d.url})")
    # at the limit: the sign-in page asks which to sign out of first
    for n in ('u1', 'u2', 'u3', 'u4'):
        d.evaluate(f"fetch('/api/admin/users', {{method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify({{username: '{n}', password: 'password99'}})}})"); time.sleep(.2)
    for n in ('u1', 'u2', 'u3', 'u4'):
        d.evaluate(f"fetch('/api/login', {{method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify({{username: '{n}', password: 'password99'}})}})"); time.sleep(.25)
    d.goto(SERVER + '/login?add=1'); d.wait_for_selector('#choose:visible', timeout=10000)
    check(until(lambda: d.locator('.choose-row').count() == 5 and d.is_disabled('#username') and d.is_disabled('#go')), 'five signed in: the sign-in page lists them, the form waiting')
    d.locator('.choose-row').nth(4).click()
    check(until(lambda: d.is_hidden('#choose') and d.is_enabled('#username')), 'one picked: signed out of it, the form ready')
    # (each sign-out goes on to the next account, the dashboard loading again as it; the last to the sign-in page)
    gone = lambda: d.url.endswith('/login')
    ready = lambda: gone() or (d.is_visible('.ws-item') and d.is_visible('#btn-account') and d.inner_text('#account-name').strip())
    d.goto(SERVER + '/'); d.wait_for_selector('.ws-item', timeout=15000)
    for _ in range(7):
        until(ready, timeout=30); settle(d)
        if not until(ready) or gone(): break
        d.evaluate("window.stale = 1"); d.click('#btn-account'); settle(d); d.click('#account-signout')
        until(lambda: gone() or d.evaluate("!window.stale"), timeout=30)  # (the page there: a new one)
    check(d.url.endswith('/login'), 'signing out, one by one, to the sign-in page')
    d.goto(SERVER + '/login?add=1'); d.wait_for_selector('#username:visible'); time.sleep(.4)
    check(d.is_hidden('#back-btn'), 'the adding address, signed out: the plain sign-in page (no Back to nowhere)')
    check(not errors, f'no page errors {errors}')
    ctx.close()
srv.should_exit = True
done()
