"""tabcat 2.0's extension in Chromium, with a stand-in for the dashboard (stub/index.html, at http://localhost:<PORT>/: the address a test
build takes as the dashboard's) talking to it as the real one does (chrome.runtime.connect: see apps/extension/lib/bridge.ts).
Each test: from harness import *; serve(); with sync_playwright() as p: ctx, sw, dash = launch(p) ... ; done()"""
import fcntl, functools, http.server, json, os, pathlib, shutil, subprocess, sys, tempfile, threading, time
from playwright.sync_api import sync_playwright  # noqa: F401  (for the tests)

ROOT = pathlib.Path(__file__).resolve().parents[2]
EXT_DIR = ROOT / 'apps' / 'extension'
BUILT = EXT_DIR / '.output' / 'chrome-mv3-test'
PORT = int(os.environ.get('TABCAT_TEST_PORT', 8866))
OUT = EXT_DIR / '.output' / f'test-{PORT}'  # (each port its own copy: tests on other ports may run at the same time)
URL = f'http://localhost:{PORT}/'
EXT_ID = 'hfokoomgbkgbhioifhmcdgnkblnaidhl'  # (the test build's key: apps/extension/dev-key.pub)
STUB = pathlib.Path(__file__).with_name('stub')
WEB = ROOT / 'apps' / 'web'
SITE = STUB  # (what's served as the dashboard: the stand-in, or the real one built (serve(site='web')))
# (the pictures tests take, to look at: a folder of their own in the temporary one, or TABCAT_SHOTS)
SHOTS = pathlib.Path(os.environ.get('TABCAT_SHOTS') or pathlib.Path(tempfile.gettempdir()) / 'tabcat-shots')
SHOTS.mkdir(parents=True, exist_ok=True)
failed = []


def check(cond, msg):
    print(('PASS ' if cond else 'FAIL ') + msg, flush=True)
    if not cond:
        failed.append(msg)


def until(fn, wait=8.0, every=.15):
    end = time.time() + wait
    while time.time() < end:
        try:
            got = fn()
            if got:
                return got
        except Exception:
            pass
        time.sleep(every)
    try:
        return fn()
    except Exception:
        return None


class _Lock:
    """One build at a time (tests on other ports may run at the same time, and build the same sources)"""
    def __enter__(self):
        self.f = open(ROOT / '.test-build.lock', 'w')
        fcntl.flock(self.f, fcntl.LOCK_EX)

    def __exit__(self, *a):
        fcntl.flock(self.f, fcntl.LOCK_UN)
        self.f.close()


def _newest(paths):
    return max(f.stat().st_mtime for p in paths for f in ([p] if p.is_file() else p.rglob('*')) if f.is_file())


def _corecat(*parts):
    """The sources of corecat's packages this is built with, if they're a folder linked here (while a version is made), not a release"""
    at = [ROOT / 'node_modules' / '@corecat' / x for x in parts]
    return [a.resolve() / 'src' for a in at if a.is_symlink()]


WEB_OUT = WEB / '.test' / str(PORT)  # (served from a copy of its own, for the same reason)


def build_web():
    """The dashboard, built (again when its sources are newer), and copied for this port"""
    dist = WEB / 'dist'
    # (corecat's too, while it's the folder beside this one; as installed files, the lock says when it changed)
    newest = _newest([ROOT / 'package-lock.json', WEB / 'src', WEB / 'public', WEB / 'vite.config.ts', *WEB.glob('*.html'), *_corecat('ui', 'client')])
    with _Lock():
        if not ((dist / 'index.html').exists() and (dist / 'index.html').stat().st_mtime > newest):
            env = {**os.environ, 'PATH': f"{ROOT / '.venv' / 'bin'}:{os.environ['PATH']}"}
            subprocess.run(['npx', 'vite', 'build'], cwd=WEB, env=env, check=True, stdout=subprocess.DEVNULL)
            (dist / 'index.html').touch()
        shutil.rmtree(WEB_OUT, ignore_errors=True)
        shutil.copytree(dist, WEB_OUT)


def build():
    """The test build, for this port (made again when the sources are newer, or it's another port's), and copied for this port"""
    newest = max(_newest([ROOT / 'package-lock.json'] + [EXT_DIR / d for d in ('lib', 'entrypoints', 'public')] + _corecat('ui', 'client', 'extension')), (EXT_DIR / 'wxt.config.ts').stat().st_mtime)
    mark = OUT / '.port'
    if mark.exists() and mark.stat().st_mtime > newest:
        return
    with _Lock():
        built = BUILT / '.port'
        if not (built.exists() and built.read_text() == str(PORT) and built.stat().st_mtime > newest):
            env = {**os.environ, 'WXT_DASHBOARD_URL': URL, 'PATH': f"{ROOT / '.venv' / 'bin'}:{os.environ['PATH']}"}
            subprocess.run(['npx', 'wxt', 'build', '--mode', 'test'], cwd=EXT_DIR, env=env, check=True, stdout=subprocess.DEVNULL)
            built.write_text(str(PORT))
        shutil.rmtree(OUT, ignore_errors=True)
        shutil.copytree(BUILT, OUT)
        mark.write_text(str(PORT))


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(SITE), **kw)

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.startswith('/page'):  # (a web page to open, save and close: /page?<name>)
            name = self.path.partition('?')[2] or 'page'
            body = f'<!doctype html><title>{name}</title><p>{name}'.encode()
            self.send_response(200); self.send_header('Content-Type', 'text/html'); self.send_header('Content-Length', str(len(body))); self.end_headers()
            self.wfile.write(body)
            return
        if SITE == STUB and self.path.split('?')[0] in ('/', '/index.html'):
            body = (STUB / 'index.html').read_text().replace('__EXT__', EXT_ID).encode()
            self.send_response(200); self.send_header('Content-Type', 'text/html'); self.send_header('Content-Length', str(len(body))); self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()


def serve(site='stub'):
    global SITE
    build()
    if site == 'web':
        build_web()
        SITE = WEB_OUT
    srv = http.server.ThreadingHTTPServer(('localhost', PORT), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    # (127.0.0.1 too: a page somewhere else, which may not talk to the extension)
    other = http.server.ThreadingHTTPServer(('127.0.0.1', PORT + 1), Handler)
    threading.Thread(target=other.serve_forever, daemon=True).start()


def page_url(name, other=False):
    return f'http://{"127.0.0.1" if other else "localhost"}:{PORT + 1 if other else PORT}/page?{name}'


# (the Chromium Playwright installed: the newest there, whichever Playwright this is; corecat's tests do the same)
CHROMES = sorted((pathlib.Path.home() / '.cache' / 'ms-playwright').glob('chromium-*/chrome-linux64/chrome'))


# (no X display: a stale forwarded one (DISPLAY) leaves Chromium drawing no frames, and every click waits for ever)
_ENV = {k: v for k, v in os.environ.items() if k != 'DISPLAY'}


def launch(p, dashboard=True, extension=True, mouse=False, bars=False):
    """The browser with the extension; its service worker (to use the browser's API in the tests); the stand-in dashboard, connected.
    `mouse`: the browser says it has a mouse ((hover: hover), (pointer: fine)), which headless Chromium doesn't, for hover styles.
    `bars`: the browser's own scrollbars drawn (Playwright hides them: --hide-scrollbars), for checks that none shows"""
    hover = ['--blink-settings=primaryHoverType=2,availableHoverTypes=2,primaryPointerType=4,availablePointerTypes=4'] if mouse else []
    ctx = p.chromium.launch_persistent_context(tempfile.mkdtemp(), headless=False, env=_ENV, executable_path=str(CHROMES[-1]) if CHROMES else None,
        ignore_default_args=['--hide-scrollbars'] if bars else None, args=[
        '--headless=new', *hover, *([f'--disable-extensions-except={OUT}', f'--load-extension={OUT}'] if extension else [])])
    sw = (ctx.service_workers[0] if ctx.service_workers else ctx.wait_for_event('serviceworker')) if extension else None
    dash = None
    if dashboard:
        dash = ctx.pages[0] if ctx.pages else ctx.new_page()
        dash.goto(URL)
        until(lambda: dash.evaluate('window.connected === true') if SITE == STUB else dash.locator('[data-ready]').count())
    return ctx, sw, dash


def ext(page, cmd, args=None):
    """The dashboard asking the extension"""
    return page.evaluate('([c, a]) => window.ext(c, a)', [cmd, args or {}])


def tabs(sw):
    return sw.evaluate("chrome.tabs.query({}).then(ts => ts.map(t => ({ id: t.id, url: t.url || t.pendingUrl, windowId: t.windowId, index: t.index, pinned: t.pinned, active: t.active, groupId: t.groupId })))")


def done():
    print('all passed' if not failed else f'{len(failed)} failed', flush=True)
    sys.exit(1 if failed else 0)
