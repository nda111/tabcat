# A tabcat server on this computer, at http://localhost:<port> (as the user runs theirs): connected to it, its
# dashboard is a server's like any other, with the sidebar's Account button (localhost serves the dashboard alone
# too, without a server: there, none).
import os, sys, tempfile, threading
from harness import *
import harness
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'server'))
import uvicorn
from tabcat_server import config as C
from tabcat_server.app import create_app

PORT = 8774
SERVER = f'http://localhost:{PORT}'
WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'web')
srv = uvicorn.Server(uvicorn.Config(create_app(C.load(tempfile.mkdtemp(), dashboard=WEB)), host='127.0.0.1', port=PORT, log_level='warning'))
threading.Thread(target=srv.run, daemon=True).start()
while not srv.started: time.sleep(.05)
serve()

errors = []
with sync_playwright() as p:
    ctx, sw = launch(p, manifest={'host_permissions': ['*://localhost/*']})
    ext = sw.url.rsplit('/', 1)[0]
    c = ctx.new_page(); c.goto(f'{ext}/connect.html'); time.sleep(.3)
    r = c.evaluate(f"chrome.runtime.sendMessage({{ cmd: 'connectServer', args: {{ origin: '{SERVER}' }} }})")
    check(r and r.get('result') is True, f'connected to the server at localhost ({r})')
    d = ctx.new_page(); d.on('pageerror', lambda e: errors.append(str(e)))
    d.goto(SERVER + '/setup'); d.wait_for_selector('#username', timeout=15000)
    d.fill('#username', 'boss'); d.fill('#password', 'correct horse'); d.fill('#again', 'correct horse'); d.click('#go')
    d.wait_for_url('**/admin', timeout=15000)
    with ctx.expect_page(lambda pg: pg.url.startswith(SERVER + '/'), timeout=15000) as opened:
        d.goto(SERVER + '/')
    dash = opened.value; dash.on('pageerror', lambda e: errors.append(str(e)))
    dash.wait_for_selector('.ws-item', timeout=15000)
    check(until(lambda: dash.is_visible('#btn-account') and dash.get_attribute('#btn-account', 'title') == 'boss'),
          f"its dashboard: the sidebar's Account button, saying who ({dash.get_attribute('#btn-account', 'title')!r})")
    # the dashboard alone on localhost (another port, no server there): no Account button
    plain = ctx.new_page(); plain.goto(f'http://localhost:{harness.PORT}/'); time.sleep(2)
    check(not plain.is_visible('#btn-account'), "(the dashboard alone on localhost, no server: none)")
    check(not errors, f'no page errors {errors}')
    ctx.close()
srv.should_exit = True
done()
