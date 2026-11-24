# The explore page (explore.html): the tabcat servers it finds, looked for as it opens (here: ?hosts=, the addresses
# to ask, as the tests can't have a local network of their own), each a card with its name, version and where it
# is; searched by name or address; Connect opens the extension's connect window with the address in; an address
# checked by hand. (Needs fastapi and uvicorn: pip install fastapi uvicorn)
import os, socket, sys, tempfile, threading
from harness import *
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'server'))
import uvicorn
from tabcat_server import config as C, __version__
from tabcat_server.app import create_app

SPORT = 8774
srv = uvicorn.Server(uvicorn.Config(create_app(C.load(tempfile.mkdtemp())), host='127.0.0.1', port=SPORT, log_level='warning'))
threading.Thread(target=srv.run, daemon=True).start()
while not srv.started: time.sleep(.05)

serve()
errors = []
with sync_playwright() as p:
    ctx, sw = launch(p)
    d = ctx.new_page(); d.on('pageerror', lambda e: errors.append(str(e)))
    d.goto(f'{URL}explore.html?hosts=127.0.0.1:{SPORT},127.0.0.1:9&lang=en')
    d.wait_for_selector('#ex-list .way', timeout=15000)
    until(lambda: not d.evaluate("document.querySelector('#ex-status').classList.contains('busy')"), 15)
    card = d.locator('#ex-list .way').first
    check(d.locator('#ex-list .way').count() == 1 and socket.gethostname()[:60] in card.inner_text() and f'v{__version__}' in card.inner_text(),
          f"a server found: its computer's name and version ({card.inner_text()!r})")
    check(f'http://127.0.0.1:{SPORT}' in card.inner_text() and 'This computer' in card.inner_text(), 'where it is, and how it was found')
    check(d.inner_text('#ex-status-text') == '1 server found', f"said: how many ({d.inner_text('#ex-status-text')!r})")
    gap = d.evaluate("document.querySelector('#ex-add').getBoundingClientRect().top - document.querySelector('#ex-nets').getBoundingClientRect().bottom")
    check(gap <= 16, f"the networks and the address to check: close one after the other ({gap}px)")
    shown = lambda i: d.evaluate(f"getComputedStyle(document.querySelector('#{i}')).visibility")
    hidden_first = shown('ex-nets-about')
    d.hover('#ex-nets .info-dot'); time.sleep(.3)
    check(hidden_first == 'hidden' and shown('ex-nets-about') == 'visible' and '163.180.12.0/24' in d.inner_text('#ex-nets-about'),
          "each says what it's for behind a round (i): under the pointer, the networks' (163.180.12.0/24 explained)")
    d.mouse.move(5, 5); d.click('#ex-add .info-dot'); time.sleep(.3)
    check(shown('ex-add-about') == 'visible' and 'http://' in d.inner_text('#ex-add-about'), "a click opens it too (the address's)")
    d.keyboard.press('Escape'); d.mouse.move(5, 5); time.sleep(.3)
    check(shown('ex-add-about') == 'hidden', 'Esc shuts it')
    look = d.evaluate("""(() => { const l = document.querySelector('#ex-nets-label'), dot = document.querySelector('#ex-nets .info-dot'), svg = dot.querySelector('svg');
      const a = l.getBoundingClientRect(), b = svg.getBoundingClientRect(), fs = parseFloat(getComputedStyle(l).fontSize);
      return [getComputedStyle(dot).color === getComputedStyle(l).color, Math.abs(b.height - fs) <= fs * .3, Math.abs((a.top + a.height / 2) - (b.top + b.height / 2)) <= 1.5,
              getComputedStyle(document.querySelector('#ex-nets-about')).whiteSpace]; })()""")
    check(look == [True, True, True, 'pre-line'], f"the (i): the label's colour and size, in the middle of its line; what it says, a line each thing ({look})")
    check(not d.locator('#ex-progress').count() and '{n}' not in d.evaluate("document.documentElement.innerHTML"), 'no progress shown while looking (a bar, a count): only that it looks, as a Bluetooth search does')
    check(card.locator('a.btn').get_attribute('href') == f'http://127.0.0.1:{SPORT}/', 'Open: its dashboard')
    check(card.locator('.btn.primary').inner_text() == 'Connect' and not d.is_visible('#ex-install'), 'with tabcat installed, Connect is the one to click (and nothing said of installing)')
    d.fill('#ex-search', 'nothing-like-it'); settle(d)
    check(not d.is_visible('#ex-list .way') and 'nothing-like-it' in d.inner_text('#ex-list'), 'searched for what none has: none shown, said so')
    d.fill('#ex-search', '127.0.0'); settle(d)
    check(d.is_visible('#ex-list .way'), 'by its address: shown')
    d.fill('#ex-search', '')
    # Connect: the extension's connect window, the address in
    until(lambda: d.locator('.ex-connect').count(), 5)
    sw.evaluate("(() => { const mk = chrome.windows.create.bind(chrome.windows); chrome.windows.create = (o, ...a) => { if (o?.type === 'popup') globalThis.__made_at = { left: o.left, top: o.top, width: o.width, height: o.height }; return mk(o, ...a); }; })(); 0")
    with ctx.expect_page(timeout=10000) as info:
        d.click('.ex-connect')
    w = info.value
    check('connect.html' in w.url and f'127.0.0.1%3A{SPORT}' in w.url, f"Connect: the extension's connect window, the address in ({w.url})")
    # (centred on the window it's asked from: what the extension asks for (headless Chrome sizes windows its own way))
    asked = sw.evaluate("globalThis.__made_at || null")
    main = sw.evaluate("chrome.windows.getLastFocused({ windowTypes: ['normal'] }).then(w => [w.left, w.top, w.width, w.height])")
    check(asked and abs(asked['left'] + asked['width'] / 2 - (main[0] + main[2] / 2)) <= 1 and abs(asked['top'] + asked['height'] / 2 - (main[1] + main[3] / 2)) <= 1,
          f'opened in the middle of the window it was asked from ({asked}, {main})')
    w.close()
    # on this computer, the page not allowed (only the dashboard is asked about): Connect still opens the window
    sw.evaluate("chrome.storage.local.set({ 'tabcat:allowedOrigins': [] })")
    d.reload(); until(lambda: d.locator('.ex-connect').count(), 15)
    with ctx.expect_page(timeout=10000) as info:
        d.click('.ex-connect')
    w = info.value
    check('connect.html' in w.url, f"not allowed (an explore page on this computer): Connect opens the connect window all the same ({w.url})")
    w.close()
    # tabcat not opening it (one still running code from before): said on the card, not left at nothing
    d.evaluate("(() => { const pm = window.postMessage.bind(window); window.postMessage = (m, ...a) => m?.cmd === 'openConnect' ? undefined : pm(m, ...a); })()")
    d.click('.ex-connect')
    check(until(lambda: d.is_visible('.ex-card-msg.bad') and 'Reload or update' in d.inner_text('.ex-card-msg'), 8), "tabcat didn't open it: the card says to reload or update tabcat")
    sw.evaluate(f"chrome.storage.local.set({{ 'tabcat:allowedOrigins': ['{URL.rstrip('/')}'] }})")
    d.reload(); until(lambda: not d.evaluate("document.querySelector('#ex-status').classList.contains('busy')"), 15)
    # an address checked by hand
    d.fill('#ex-address', 'not an address :://'); d.click('#ex-add-go')
    check(until(lambda: 'Not an address' in d.inner_text('#ex-add-msg'), 3), 'a bad address: said so')
    d.fill('#ex-address', '127.0.0.1:9'); d.click('#ex-add-go')
    check(until(lambda: 'No tabcat server' in d.inner_text('#ex-add-msg'), 8), 'nothing there: said so')
    d.fill('#ex-address', f'localhost:{SPORT}'); d.click('#ex-add-go')
    check(until(lambda: d.inner_text('#ex-add-msg') == 'Found.', 8) and d.locator('#ex-list .way').count() == 1 and f'http://localhost:{SPORT}' in d.inner_text('#ex-list'),
          'one found: the same server, its address added to its card')
    where = d.evaluate("[...document.querySelectorAll('#ex-list .way .ex-where a')].map(a => [a.textContent, a.getAttribute('href'), a.target])")
    check(len(where) == 2 and all(h == f'{t}/' and tg == '_blank' for t, h, tg in where), f'each address a link, opening it in a tab of its own ({where})')
    check(where[0][0] == f'http://127.0.0.1:{SPORT}', f"nearest first: this computer's address before one added by hand ({[w[0] for w in where]})")
    # networks added on the page (a campus's, say): kept, looked in as it opens
    d.goto(f'{URL}explore.html?hosts=127.0.0.1:9&lang=en'); until(lambda: not d.evaluate("document.querySelector('#ex-status').classList.contains('busy')"), 15)
    d.fill('#ex-net', '10.0.0.0/16'); d.click('#ex-net-go')
    check(until(lambda: 'Too big' in d.inner_text('#ex-nets-msg'), 3), 'a network too big (/16): said so, not added')
    d.fill('#ex-net', 'not a network!'); d.click('#ex-net-go')
    check(until(lambda: 'Not a network' in d.inner_text('#ex-nets-msg'), 3), 'not a network: said so')
    d.fill('#ex-net', f'127.0.0.1:{SPORT}'); d.click('#ex-net-go')
    check(until(lambda: 'Your network' in d.inner_text('#ex-list') and d.locator('#ex-net-list li').count() == 1, 15), f"an address added: looked in, found as from your network ({d.inner_text('#ex-list')!r})")
    d.reload(); d.wait_for_selector('#ex-net-list li', timeout=10000)
    check(d.inner_text('#ex-net-list') == f'127.0.0.1:{SPORT}', 'kept for next time, in this browser')
    d.click('#ex-net-list li button'); until(lambda: d.locator('#ex-net-list li').count() == 0, 3)
    check(d.locator('#ex-net-list li').count() == 0, 'and removed')
    # the extension asks for the page where it can't (http beyond the local network, from an https page)
    got = d.evaluate(f"new Promise(res => {{ const id = 'x' + Math.random(); addEventListener('message', (e) => {{ if (e.data?.reply === id) res(e.data.result); }}); postMessage({{ source: 'tabcat-page', id, cmd: 'probeServers', args: {{ bases: ['http://127.0.0.1:{SPORT}', 'http://127.0.0.1:9', 'javascript:alert(1)'] }} }}, location.origin); }})")
    check(len(got) == 1 and got[0]['base'] == f'http://127.0.0.1:{SPORT}' and got[0]['version'] == __version__, f'the extension asked: what answered as tabcat ({got})')
    d.select_option('#doc-lang', 'ko'); settle(d)
    check('서버' in d.inner_text('#ex-status-text') and d.inner_text('#ex-again') == '다시 찾기', f"in another language ({d.inner_text('#ex-status-text')!r})")
    # connected to a server: another is connected to once it's disconnected (said, Connect greyed)
    sw.evaluate("chrome.storage.local.get('tabcat:settings').then(r => chrome.storage.local.set({ 'tabcat:settings': { ...(r['tabcat:settings'] || {}), server: 'http://some.server:8090' } }))")
    d.goto(f'{URL}explore.html?hosts=127.0.0.1:{SPORT}&lang=en'); d.wait_for_selector('#ex-list .way', timeout=15000)
    check(until(lambda: d.is_visible('#ex-install') and 'some.server:8090' in d.inner_text('#ex-install') and 'disconnect' in d.inner_text('#ex-install')),
          f"connected: disconnect first, it says ({d.inner_text('#ex-install')!r})")
    check(d.locator('.ex-connect').first.is_disabled(), 'and Connect is greyed')
    sw.evaluate("chrome.storage.local.get('tabcat:settings').then(r => chrome.storage.local.set({ 'tabcat:settings': { ...r['tabcat:settings'], server: null } }))")
    # without tabcat: installing it is said, and each server opens (no Connect)
    bare = p.chromium.launch(); b = bare.new_page()
    b.goto(f'{URL}explore.html?hosts=127.0.0.1:{SPORT}&lang=en'); b.wait_for_selector('#ex-list .way', timeout=15000)
    check(until(lambda: b.is_visible('#ex-install')) and 'chromewebstore.google.com' in b.get_attribute('#ex-install a', 'href')
          and b.locator('.ex-connect').count() == 0 and b.locator('#ex-list a.btn.primary').count() == 1, f"no tabcat: install it to connect from here ({b.inner_text('#ex-install')!r})")
    bare.close()
    check(not errors, f'no page errors {errors}')
    ctx.close()
srv.should_exit = True
done()
