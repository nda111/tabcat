# An address another app used before (a server's port that was bibcat's, say) may still have that app's service worker,
# handing the page the other app's files from its cache, cache first (bibcat's icon in tabcat's tab, and tabcat's own
# files kept as they were). tabcat has none: the dashboard (js/no-workers.js, a file of its own that no worker kept)
# takes it out, with what it kept, and loads once more from the server; its icon is tabcat's then.
import functools, http.server, os, tempfile, threading
from harness import *
from harness import WEB

other = tempfile.mkdtemp(); os.makedirs(other + '/icons')
open(other + '/index.html', 'w').write('<title>other</title><script src="reg.js"></script>')
open(other + '/reg.js', 'w').write("navigator.serviceWorker.register('./offline.js')")
# (as bibcat's: pages from the network, everything else from its cache first, and kept as it's fetched)
open(other + '/offline.js', 'w').write("""
self.addEventListener('install', (e) => { self.skipWaiting(); e.waitUntil(caches.open('other-1').then((c) => c.addAll(['icons/logo.svg']))); });
self.addEventListener('activate', (e) => e.waitUntil(clients.claim()));
self.addEventListener('fetch', (e) => {
  if (e.request.mode === 'navigate') return;
  e.respondWith(caches.match(e.request).then((r) => r || fetch(e.request).then((a) => { const k = a.clone(); caches.open('other-1').then((c) => c.put(e.request, k)); return a; })));
});""")
open(other + '/icons/logo.svg', 'w').write('<svg xmlns="http://www.w3.org/2000/svg" id="OTHER"/>')

where = {'dir': other}
class Server(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=where['dir'], **k)
    def log_message(self, *a): pass
    def send_header(self, k, v):
        if k != 'Last-Modified': super().send_header(k, v)  # (as tabcat's server: asked again each time, no 304 across the two apps)
    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache'); super().end_headers()
srv = http.server.ThreadingHTTPServer(('localhost', PORT), Server)
threading.Thread(target=srv.serve_forever, daemon=True).start()

errors = []
with sync_playwright() as p:
    ctx, sw = launch(p)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(URL)
    check(until(lambda: pg.evaluate("navigator.serviceWorker.getRegistrations().then((r) => r.length)") == 1), "the other app's worker, there")
    pg.reload()
    check(until(lambda: 'OTHER' in pg.evaluate("fetch('icons/logo.svg').then((r) => r.text())")), 'handing out its own icon at that address')
    where['dir'] = WEB  # tabcat at the same address now
    pg.goto(URL)
    check(until(lambda: pg.evaluate("navigator.serviceWorker.getRegistrations().then((r) => r.length)") == 0), 'tabcat there: the worker taken out')
    check(until(lambda: pg.evaluate("caches.keys()") == []), 'with what it kept')
    pg.wait_for_selector('.ws-item', timeout=15000)
    check('OTHER' not in pg.evaluate("fetch('icons/logo.svg').then((r) => r.text())"), "tabcat's own icon, from the server")
    check(not errors, f'no page errors {errors}')
    ctx.close()
srv.shutdown()
done()
