# The user's own server: connected (from the toolbar button's menu, through connect.html, once the browser
# allows tabcat there), the extension links up with the dashboard it hosts as it does with tabcat.ghyeok.com:
# the dashboard there connects, opens on the shortcut, and shows the sites' icons (the extension hands them
# over: the browser won't let that page load them itself). The server has data of its own, apart from the
# browser's; open dashboards load again on connecting and disconnecting; the browser's own dashboard says
# tabcat is on the server meanwhile. Before connecting, the server's dashboard says how to connect.
# (The browser's "allow" prompt can't be clicked here: the test copy of the extension is allowed already.)
import os, re
from harness import *

SERVER = f'http://tabcat.localhost:{PORT}'  # (any *.localhost is this computer, and a secure context: as a server over https)
WS = "chrome.storage.local.get('tabcat').then(r=>r.tabcat.workspaces.map(w=>w.name))"
serve()
errors = []
with sync_playwright() as p:
    ctx, sw = launch(p, manifest={'host_permissions': ['*://tabcat.localhost/*']})
    menu = lambda: sw.evaluate("new Promise(r => chrome.contextMenus.update('server', {}, () => r(!chrome.runtime.lastError)))")
    check(menu(), 'the toolbar button has the server item')
    has = lambda i: sw.evaluate(f"new Promise(r => chrome.contextMenus.update('{i}', {{}}, () => r(!chrome.runtime.lastError)))")
    check(has('server-menu') and has('explore-servers'), 'in its Server menu, with Find servers below')
    check(all(has(i) for i in ('linked-menu', 'linked-here', 'linked-find', 'linked-manage')), "and the CSW Studio family's Linked addresses there: link this site, find, manage")
    # (what the menu's made with, each time it's made: Find servers greyed while connected)
    sw.evaluate("globalThis.__made = []; const mk = chrome.contextMenus.create.bind(chrome.contextMenus); chrome.contextMenus.create = (p, ...a) => { if (p.id === 'explore-servers') __made.push(p.enabled); if (p.id === 'server') __made.push(p.parentId); return mk(p, ...a); }; 0")
    # (the browser shows only the first ACTION_MENU_TOP_LEVEL_LIMIT of the button's items: it must be among them)
    n = sw.evaluate("Promise.resolve(chrome.contextMenus.ACTION_MENU_TOP_LEVEL_LIMIT)")
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'background.js')).read()
    on_button = len(re.findall(r"^\s*\['[\w-]+', '\w+', \[[^\]]*'action'", src, re.M)) + 1 + len(re.findall(r"create\(\{ id: '[\w-]+', type: 'separator', contexts: \['action'\]", src))  # (top-level ones: not those in a submenu, with a parentId)
    check(on_button <= n, f'the toolbar button has no more items than the browser shows ({on_button} of {n})')

    # the browser's own dashboard (here: localhost), with data of its own
    local = dashboard(ctx, errors)
    seed(sw, local, workspace('Mine', [group('G', [link('a')])]))
    # the server's dashboard, before connecting: no extension there, and how to connect
    srv = ctx.new_page(); srv.on('pageerror', lambda e: errors.append(str(e)))
    srv.set_viewport_size({'width': 1300, 'height': 800})
    srv.goto(SERVER + '/')
    ext = sw.url.rsplit('/', 1)[0]
    # (the copy loaded here has the id of one installed by hand: see the key in the manifest)
    check(ext.endswith('hfokoomgbkgbhioifhmcdgnkblnaidhl'), f'(the copy here: the id of one installed by hand, {ext})')
    # tabcat installed: connecting to this server is all that's asked (nothing of installing), a click opening
    # tabcat's connect window about it, one click from connected; finding others below
    check(until(lambda: srv.is_visible('#no-ext-server')) and srv.inner_text('#no-ext-title') == 'Use tabcat on this server?'
          and srv.inner_text('#no-ext-origin') == f'tabcat.localhost:{PORT}' and not srv.is_visible('#no-ext ol') and not srv.is_visible('.no-ext-manual'),
          f"before connecting, tabcat installed: use it on this server? and nothing of installing ({srv.inner_text('#no-ext-title')!r})")
    check(local.locator('#no-ext-title').inner_text() == 'tabcat extension not found.', "(the browser's own dashboard, its notice as ever)")
    check(srv.get_attribute('#no-ext-explore', 'href') == 'https://tabcat.ghyeok.com/explore', 'and below, find other servers (the explore page)')
    # (what accent it paints in, from the first: opened by the page, its address carries no look)
    ctx.add_init_script("if (location.protocol === 'chrome-extension:') { window.__accents = []; new MutationObserver(() => __accents.push(document.documentElement.dataset.accent || 'orange')).observe(document, { subtree: true, attributes: true, attributeFilter: ['data-accent'] }); document.addEventListener('DOMContentLoaded', () => { window.__first = document.documentElement.dataset.accent || 'orange'; }); }")
    with ctx.expect_page() as w: srv.click('#no-ext-connect')
    cw = w.value; cw.wait_for_load_state(); time.sleep(.5)
    first, last = cw.evaluate('window.__first'), cw.evaluate("document.documentElement.dataset.accent || 'orange'")
    check(first == last and first != 'orange', f'opened by the page: in its accent from the first paint, not orange first ({first} → {last})')
    check(until(lambda: cw.inner_text('.brand') == 'Connect to this tabcat server?') and cw.inner_text('#asked') == SERVER and not cw.is_visible('#address'),
          f"Connect: tabcat's window asks about this server ({cw.url}, {cw.inner_text('.brand')!r})")
    cw.close()
    # opened by a page with another address than its own: not taken (a page asks only about itself)
    with ctx.expect_page() as w: srv.evaluate("window.open('chrome-extension://hfokoomgbkgbhioifhmcdgnkblnaidhl/connect.html?address=' + encodeURIComponent('http://evil.localhost:1'), 'x', 'popup')")
    cw = w.value; cw.wait_for_load_state(); time.sleep(.5)
    check(cw.is_visible('#address') and cw.input_value('#address') == '' and not cw.is_visible('#asked'), f"another page's address, from a page: not filled in ({cw.input_value('#address')!r})")
    cw.close()
    # no tabcat (a browser without it): installing it is all that's said, nothing of connecting
    bare = p.chromium.launch(); b = bare.new_page(); b.goto(SERVER + '/')
    check(until(lambda: b.is_visible('#no-ext ol')) and b.inner_text('#no-ext-title') == 'tabcat extension not found.' and not b.is_visible('#no-ext-server')
          and 'connect' not in b.inner_text('#no-ext .no-ext-card').lower(), f"no tabcat: installing it, only ({b.inner_text('#no-ext .no-ext-card')[:120]!r})")
    bare.close()

    # the connect window
    c = ctx.new_page(); c.on('pageerror', lambda e: errors.append(str(e)))
    c.goto(f'{ext}/connect.html'); time.sleep(.5)
    check(c.is_visible('#address'), 'connect.html shows its form')
    check(c.is_visible('#explore') and not c.is_visible('#other'), 'and below it, finding servers nearby')
    # it shows in the look it's opened with from its first paint (not the default orange first)
    look = ctx.new_page()
    look.add_init_script("window.__accents = []; new MutationObserver(() => __accents.push(document.documentElement.dataset.accent || '')).observe(document, { subtree: true, attributes: true, attributeFilter: ['data-accent'] })")
    look.goto(f'{ext}/connect.html?theme=dark&accent=blue&hue=262'); time.sleep(.5)
    first = look.evaluate('__accents')
    check(first[:1] == ['blue'] and look.evaluate("document.documentElement.dataset.theme") == 'dark', f'connect.html takes the look it is opened with at once ({first})')
    look.close()
    # opened from a server's dashboard, its address is filled in (without the scheme: it needn't be typed)
    c2 = ctx.new_page(); c2.goto(f'{ext}/connect.html?address=' + SERVER); time.sleep(.4)
    check(c2.input_value('#address') == f'tabcat.localhost:{PORT}' and c2.inner_text('#asked') == SERVER and c2.inner_text('.brand') == 'Connect to this tabcat server?',
          f"opened with a server's address (the explore page's Connect, say): asked about it, one click to connect ({c2.inner_text('.brand')!r})")
    gap = lambda pg: pg.evaluate("document.querySelector('.actions').getBoundingClientRect().top - document.querySelector('#text').getBoundingClientRect().bottom")
    check(gap(c2) <= 16, f'asking about one: the question right above its buttons ({gap(c2)}px)')
    a2 = ctx.new_page(); a2.goto(f'{ext}/allow.html?origin=http%3A%2F%2Flocalhost%3A1'); time.sleep(.5)
    check(gap(a2) <= 16, f'(the allow window too: {gap(a2)}px)')
    a2.close()
    check(c2.is_visible('#explore'), '(not connected: Find servers nearby there)')
    c2.click('#other')
    check(until(lambda: c2.is_visible('#address') and c2.evaluate("getComputedStyle(document.querySelector('#address')).opacity") == '1'), 'Enter another address: the field rises into place')
    check(c2.is_visible('#address') and not c2.is_visible('#asked') and c2.inner_text('.brand') == 'Connect to a server', 'another address can still be entered')
    c2.close()
    # what connect.html asks for is what the manifest lets it ask for: the browser puts the question to the
    # user (asked for anything else, it refuses outright, and the window would say tabcat wasn't allowed)
    ask = "(o) => Promise.race([chrome.permissions.request({ origins: o }).then(() => 'answered', (e) => 'refused: ' + e.message), new Promise((r) => setTimeout(() => r('asking'), 1500))])"
    q = ctx.new_page(); q.goto(f'{ext}/connect.html'); time.sleep(.3)
    ours = q.evaluate(ask, ['https://some.server/*', 'http://some.server/*'])
    q.close()
    check(ours == 'asking', f"what connect.html asks for, the browser asks the user ({ours!r})")
    check("['https', 'http'].map((p) => `${p}://" in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'connect.js')).read(), '(connect.js asks in that form)')
    c.fill('#address', 'not a url ://'); c.click('#go'); time.sleep(.3)
    check('error' in c.get_attribute('#msg', 'class'), f"a bad address is refused ({c.inner_text('#msg')!r})")
    # the extension's own refusals, which connect.html words as its own messages
    nope = c.evaluate("chrome.runtime.sendMessage({ cmd: 'connectServer', args: { origin: 'http://nope.localhost:9' } })")
    bad = c.evaluate("chrome.runtime.sendMessage({ cmd: 'connectServer', args: { origin: 'http://tabcat.localhost:8765/x' } })")
    check(nope.get('error') == 'not-allowed' and bad.get('error') == 'bad-origin', f"the extension's refusals: not allowed there, not an address ({nope}, {bad})")
    check(all(k in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'connect.js')).read() for k in ("'not-allowed'", "'bad-origin'", "'connectFailed'")), '(connect.js words each)')
    # connect (as the form does once allowed): the open server dashboard loads again and links up
    r = c.evaluate(f"chrome.runtime.sendMessage({{ cmd: 'connectServer', args: {{ origin: '{SERVER}' }} }})")
    check(r and r.get('result') is True, f'connected ({r})')
    srv.wait_for_selector('.ws-item', timeout=15000); time.sleep(1)
    check(srv.evaluate("document.querySelector('#no-ext').hidden"), 'the open server dashboard loads again, linked up')
    made = sw.evaluate('__made')
    check(made[-2:] == ['server-menu', False], f'connected: Find servers greyed ({made[-2:]})')
    check(len([pg for pg in ctx.pages if pg.url.startswith(SERVER)]) == 1, 'and no second one is opened')
    s = sw.evaluate("chrome.storage.local.get('tabcat:settings').then(r=>r['tabcat:settings'])")
    check(s['server'] == SERVER and s['dashboardUrl'].startswith(SERVER), f"the shortcut opens it ({s['dashboardUrl']})")
    # the address kept lost (as after a crash) or left from before: still the server's opened, not tabcat.ghyeok.com
    sw.evaluate("chrome.storage.local.get('tabcat:settings').then(r => chrome.storage.local.set({ 'tabcat:settings': { ...r['tabcat:settings'], dashboardUrl: 'https://tabcat.ghyeok.com/' } }))")
    c.evaluate("chrome.runtime.sendMessage({ cmd: 'openDashboard' })"); time.sleep(1)
    urls = [pg.url for pg in ctx.pages]
    check(not any('ghyeok' in u for u in urls) and len([u for u in urls if u.startswith(SERVER)]) == 1, f"the toolbar's Open tabcat: the server's dashboard, whatever address was kept ({urls})")
    names = srv.evaluate("[...document.querySelectorAll('.ws-item')].map(e=>e.querySelector('.name').textContent)")
    check('Mine' not in names and sw.evaluate(WS) != [], f"the server has data of its own, not the browser's ({names})")
    # the browser's own dashboard: loaded again, it says tabcat is on the server
    time.sleep(1)
    check(local.is_visible('#elsewhere') and SERVER in local.get_attribute('#elsewhere-open', 'href'), "the browser's dashboard says tabcat is on the server, and links to it")
    check(local.locator('#toast .toast-item').count() == 0, f"with no error toasts ({local.locator('#toast').inner_text()!r})")
    # icons: handed over by the extension (data: URLs), not loaded from it
    srcs = srv.evaluate("[...document.querySelectorAll('img.fav')].map(i=>i.src.slice(0, 22))")
    check(srcs and all(not x.startswith('chrome-extension') for x in srcs) and any(x.startswith('data:image') for x in srcs), f'icons come as images from the extension ({srcs[:4]})')
    # the bridge can't connect a server: only the extension's own pages can
    r2 = srv.evaluate("new Promise(res => { const id = 'x' + Math.random(); addEventListener('message', (e) => { if (e.data?.reply === id) res(e.data); }); postMessage({ source: 'tabcat-page', id, cmd: 'connectServer', args: { origin: 'http://evil.test' } }, location.origin); })")
    check(r2.get('error'), f"a dashboard can't connect a server itself ({r2})")
    # a tabcat dashboard on another server in front (it says it isn't connected): the button's server item says it
    # switches there (rather than disconnecting from this one, its only way before); on the one connected, disconnect
    sw.evaluate("globalThis.__titles = []; const up = chrome.contextMenus.update.bind(chrome.contextMenus); chrome.contextMenus.update = (...a) => { if (a[0] === 'server' && a[1]?.title) __titles.push(a[1].title); return up(...a); }; 0")  # (the 0: an expression ending in a function, Playwright calls it)
    other = ctx.new_page(); other.goto(f'http://other.localhost:{PORT}/'); time.sleep(1.5)
    other.bring_to_front(); time.sleep(.6)
    said = sw.evaluate('__titles')
    check(other.is_visible('#no-ext') and said and said[-1] == f'Switch to other.localhost:{PORT}…', f"another server's dashboard in front: the server item switches to it ({said[-1:]})")
    srv.bring_to_front(); time.sleep(.6)
    said = sw.evaluate('__titles')
    check(said[-1] == f'Disconnect from tabcat.localhost:{PORT}', f"the connected one's in front: disconnect ({said[-1:]})")
    other.close()
    # something made on the server stays on the server
    sw.evaluate("chrome.storage.local.get('tabcat').then(r=>{const s=r.tabcat; s.workspaces.push({id:'srv',type:'workspace',name:'OnServer',symbol:'',description:'',categories:[{id:'srvc',type:'category',name:'C',groups:[]}]}); return chrome.storage.local.set({tabcat:s})})")
    time.sleep(.5)
    # disconnect: back to the browser's own data; the server's dashboard loads again, unlinked
    r = c.evaluate("chrome.runtime.sendMessage({ cmd: 'disconnectServer' })")
    s = sw.evaluate("chrome.storage.local.get('tabcat:settings').then(r=>r['tabcat:settings'])")
    reg = sw.evaluate("chrome.scripting.getRegisteredContentScripts().then(r=>r.map(x=>x.id))")
    check(s['server'] is None and s['dashboardUrl'] == 'https://tabcat.ghyeok.com/' and reg == [], f'disconnected: back to tabcat.ghyeok.com ({s["dashboardUrl"]}, {reg})')
    check(sw.evaluate('__made')[-1] is True, 'disconnected: Find servers again')
    check('Mine' in sw.evaluate(WS) and 'OnServer' not in sw.evaluate(WS), f"the browser's own data is back ({sw.evaluate(WS)})")
    time.sleep(2)
    check(srv.is_visible('#no-ext'), "the server's dashboard loads again: no longer linked")
    check(until(lambda: srv.is_visible('#no-ext-server')) and srv.inner_text('#no-ext-title') == 'Use tabcat on this server?',
          f"disconnected: as anyone first coming to it, use tabcat on this server? ({srv.inner_text('#no-ext-title')!r})")
    check(not srv.evaluate("document.documentElement.classList.contains('reloaded')"), 'loaded again onto something else (the board, now the notice): it opens, rising in, as coming to it')
    srv.reload(); until(lambda: srv.is_visible('#no-ext-server')); time.sleep(.3)
    check(not srv.evaluate("document.documentElement.classList.contains('reloaded')") and srv.evaluate("getComputedStyle(document.querySelector('#no-ext')).animationName") == 'open-rise',
          '(reloaded onto it again: a notice rises in all the same)')
    local.wait_for_selector('.ws-item', timeout=15000)
    check(not local.is_visible('#elsewhere') and 'Mine' in local.evaluate("[...document.querySelectorAll('.ws-item')].map(e=>e.querySelector('.name').textContent)"), "the browser's dashboard loads again with its data")
    # connecting again: the server's data is still there
    c.evaluate(f"chrome.runtime.sendMessage({{ cmd: 'connectServer', args: {{ origin: '{SERVER}' }} }})")
    check('OnServer' in sw.evaluate(WS) and 'Mine' not in sw.evaluate(WS), f"connected again, the server's data is back ({sw.evaluate(WS)})")
    check(not errors, f'no page errors {errors}')
    ctx.close()
done()
