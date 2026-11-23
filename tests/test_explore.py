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
    check(card.locator('a.btn.primary').get_attribute('href') == f'http://127.0.0.1:{SPORT}/', 'Open: its dashboard')
    d.fill('#ex-search', 'nothing-like-it'); settle(d)
    check(not d.is_visible('#ex-list .way') and 'nothing-like-it' in d.inner_text('#ex-list'), 'searched for what none has: none shown, said so')
    d.fill('#ex-search', '127.0.0'); settle(d)
    check(d.is_visible('#ex-list .way'), 'by its address: shown')
    d.fill('#ex-search', '')
    # Connect: the extension's connect window, the address in
    until(lambda: d.locator('.ex-connect').count(), 5)
    with ctx.expect_page(timeout=10000) as info:
        d.click('.ex-connect')
    w = info.value
    check('connect.html' in w.url and f'127.0.0.1%3A{SPORT}' in w.url, f"Connect: the extension's connect window, the address in ({w.url})")
    w.close()
    # an address checked by hand
    d.fill('#ex-address', 'not an address :://'); d.click('#ex-add-go')
    check(until(lambda: 'Not an address' in d.inner_text('#ex-add-msg'), 3), 'a bad address: said so')
    d.fill('#ex-address', '127.0.0.1:9'); d.click('#ex-add-go')
    check(until(lambda: 'No tabcat server' in d.inner_text('#ex-add-msg'), 8), 'nothing there: said so')
    d.fill('#ex-address', f'localhost:{SPORT}'); d.click('#ex-add-go')
    check(until(lambda: d.inner_text('#ex-add-msg') == 'Found.', 8) and d.locator('#ex-list .way').count() == 1 and f'http://localhost:{SPORT}' in d.inner_text('#ex-list'),
          'one found: the same server, its address added to its card')
    d.select_option('#doc-lang', 'ko'); settle(d)
    check('서버' in d.inner_text('#ex-status-text') and d.inner_text('#ex-again') == '다시 찾기', f"in another language ({d.inner_text('#ex-status-text')!r})")
    check(not errors, f'no page errors {errors}')
    ctx.close()
srv.should_exit = True
done()
