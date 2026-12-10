# Shared setup for the browser tests: the dashboard served on :8765, Chromium with the extension
# loaded (from a clean copy of the repo), a fresh profile each run, and PASS / FAIL reporting.
import atexit, functools, json, http.server, os, shutil, sys, tempfile, threading, time
from playwright.sync_api import sync_playwright
from playwright.sync_api import Frame, Page

# Room for a busy machine (tests run several at once, see run.py): waiting for something is given three times as long
# (TABCAT_TEST_WAIT; no slower when it's there in time: a wait ends as soon as it is), and the fixed pauses before a
# look at the page are stretched by TABCAT_TEST_SLOW (1 alone; run.py sets more beside others).
WAIT = float(os.environ.get('TABCAT_TEST_WAIT', '3'))
SLOW = float(os.environ.get('TABCAT_TEST_SLOW', '1'))
def _roomier(f):
    @functools.wraps(f)
    def wait(*a, **kw):
        if kw.get('timeout'): kw['timeout'] = kw['timeout'] * WAIT
        return f(*a, **kw)
    return wait
for _cls in (Page, Frame):
    for _name in ('wait_for_function', 'wait_for_selector', 'wait_for_url', 'wait_for_event'):
        if hasattr(_cls, _name): setattr(_cls, _name, _roomier(getattr(_cls, _name)))
_sleep = time.sleep  # (the real one, for until and settle: their own waits end when they may)
if SLOW != 1:
    time.sleep = lambda s: _sleep(s * SLOW)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.environ.get('TABCAT_WEB', os.path.join(ROOT, 'web'))  # the `pages` worktree
PORT = int(os.environ.get('TABCAT_TEST_PORT', 8765))  # (run.py gives each test running beside others its own)
URL = f'http://localhost:{PORT}/'

failures = []
os.environ.setdefault('TABCAT_NO_DIALOG', '1')  # (servers started by tests never show the OS's file dialog)
os.environ.setdefault('TABCAT_NO_UPDATES', '1')  # (nor look for updates on GitHub)
os.environ.setdefault('TABCAT_NO_TAILSCALE', '1')  # (nor touch this computer's Tailscale)
os.environ.setdefault('TABCAT_NO_MDNS', '1')  # (nor say itself on the network)
os.environ.setdefault('CSW_STUDIO_HOME', tempfile.mkdtemp(prefix='csw-studio-'))  # (nor write itself in among this computer's family apps)

def until(fn, timeout=10, step=.05):
    """Waits for fn() to come true, and returns it (or, after `timeout` seconds, what it last gave): in place of a
    fixed pause before a look, it goes on as soon as what it waits for is there."""
    end = time.time() + timeout
    while True:
        try: v = fn()
        except Exception: v = None
        if v or time.time() > end: return v
        _sleep(step)

def settle(page, at_most=3):
    """Waits for what moves on the page to stop (its animations ended, endless ones aside), at most `at_most` seconds:
    in place of a fixed pause for an animation to play out."""
    _sleep(.05)  # (one that's about to start: started)
    # (asked by evaluate, not wait_for_function: a page's Content-Security-Policy (a tabcat server's, in a page the
    # extension opened, where bypass_csp doesn't reach) keeps that from running, and the wait ended at once)
    until(lambda: page.evaluate("() => !document.getAnimations().some(a => a.playState === 'running' && a.effect?.getTiming().iterations !== Infinity)"), at_most, .03)

def check(cond, msg):
    print(('PASS ' if cond else 'FAIL ') + msg, flush=True)
    if not cond: failures.append(msg)
def done():
    print(f'{len(failures)} failed' if failures else 'all passed', flush=True)
    sys.exit(1 if failures else 0)

def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    handler = functools.partial(Quiet, directory=WEB)
    srv = http.server.ThreadingHTTPServer(('localhost', PORT), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    atexit.register(srv.shutdown)

def extension_copy(manifest=None):
    # the extension without the dashboard worktree, the tests or the logo's source files; `manifest`:
    # fields to change in its manifest
    dst = tempfile.mkdtemp(prefix='tabcat-ext-')
    shutil.copytree(ROOT, dst, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('web', 'tests', 'releases', 'tools', 'store', 'docs', '.git', 'icon.af*', 'icon.jpg'))
    if manifest:
        with open(dst + '/manifest.json') as f: m = json.load(f)
        with open(dst + '/manifest.json', 'w') as f: json.dump({**m, **manifest}, f)
    atexit.register(shutil.rmtree, dst, True)
    return dst

def profile():
    d = tempfile.mkdtemp(prefix='tabcat-prof-')
    atexit.register(shutil.rmtree, d, True)
    return d

def launch(p, developer_mode=False, fresh=False, manifest=None, extra_args=(), **kw):
    """Chromium with the extension; returns (context, service worker). developer_mode: as for anyone
    loading it unpacked (needed to reload it: without, Chrome turns a reloaded unpacked one off).
    Unless `fresh`, as if used before: the welcome page it opens on install is closed, and the page has
    offered its tour already. `manifest`: fields to change in the extension's manifest."""
    ext = extension_copy(manifest)
    prof = profile()
    if developer_mode:
        os.makedirs(prof + '/Default', exist_ok=True)
        with open(prof + '/Default/Preferences', 'w') as f: f.write('{"extensions":{"ui":{"developer_mode":true}}}')
    # (bypass_csp: the pages' Content-Security-Policy runs no script made from a string, which Playwright's own
    # checks (wait_for_function and the like) are; the pages themselves keep to it all the same)
    kw.setdefault('bypass_csp', True)
    ctx = p.chromium.launch_persistent_context(prof, channel='chromium', headless=True,
        args=[f'--disable-extensions-except={ext}', f'--load-extension={ext}', *extra_args], **kw)
    sw = ctx.service_workers[0] if ctx.service_workers else ctx.wait_for_event('serviceworker')
    # (the dashboard served here, on this computer: allowed already, as the user would once (see allow.html))
    sw.evaluate(f"chrome.storage.local.set({{ 'tabcat:allowedOrigins': ['http://localhost:{PORT}'] }})")
    if not fresh:
        ctx.add_init_script("try { localStorage.setItem('tabcat:tourOffered', '1'); } catch {}")
        for _ in range(30):  # (the welcome page it opens on install: gone)
            opened = sw.evaluate("chrome.tabs.query({}).then(ts=>ts.filter(t=>/^https:\\/\\/tabcat\\.ghyeok\\.com/.test(t.url||t.pendingUrl||'')).map(t=>t.id))")
            if opened:
                sw.evaluate(f"chrome.tabs.remove({opened})")
                break
            time.sleep(.1)
    return ctx, sw

def dashboard(ctx, errors, size=(1300, 800)):
    d = ctx.new_page()
    d.set_viewport_size({'width': size[0], 'height': size[1]})
    d.on('pageerror', lambda e: errors.append(str(e)))
    d.goto(URL)
    d.wait_for_selector('.ws-item', timeout=15000)
    return d

def second_dashboard(ctx, sw, errors):
    """Another dashboard beside the first, in a window of its own with no tab strip (as an installed app's is): the
    pinned dashboard, one only, is left to the browser windows (a visit to the address is brought to it, a second
    pinned one closes, see followFocus)."""
    with ctx.expect_page() as info:
        sw.evaluate(f"chrome.windows.create({{url: '{URL}', type: 'popup', width: 1300, height: 800}})")
    d = info.value
    d.set_viewport_size({'width': 1300, 'height': 800})
    d.on('pageerror', lambda e: errors.append(str(e)))
    d.wait_for_selector('.ws-item', timeout=15000)
    return d

def seed(sw, d, ws):
    """Replaces workspace `ws` (by id) in the stored data and opens it on the dashboard."""
    sw.evaluate("(w)=>chrome.storage.local.get('tabcat').then(r=>{const s=r.tabcat; s.workspaces=s.workspaces.filter(x=>x.id!==w.id); s.workspaces.push(w); return chrome.storage.local.set({tabcat:s})})", ws)
    time.sleep(.8)
    d.click(f'.ws-item:has(.name:text-is("{ws["name"]}"))')
    time.sleep(1.2)
    d.mouse.move(5, d.viewport_size['height'] - 10)

def settings(sw, **kv):
    sw.evaluate("(kv)=>chrome.storage.local.get('tabcat:settings').then(r=>chrome.storage.local.set({'tabcat:settings':{...(r['tabcat:settings']||{}),...kv}}))", kv)
    time.sleep(.8)

link = lambda i, url=None: {'id': i, 'type': 'link', 'url': url or f'about:blank#{i}', 'name': i, 'icon': '', 'description': '', 'createdAt': 1}
folder = lambda i, items, symbol='': {'id': i, 'type': 'folder', 'name': i, 'symbol': symbol, 'collapsed': False, 'items': items}
def group(i, items, column=0, **kw):
    return {'id': i, 'type': 'group', 'name': i, 'symbol': '', 'color': '', 'note': '', 'collapsed': False, 'column': column, 'items': items, **kw}
def workspace(i, groups):
    return {'id': i, 'type': 'workspace', 'name': i, 'symbol': '', 'description': '',
            'categories': [{'id': i + '-c', 'type': 'category', 'name': 'C', 'groups': groups}]}

__all__ = ['sync_playwright', 'check', 'done', 'serve', 'launch', 'dashboard', 'seed', 'settings',
           'second_dashboard', 'link', 'folder', 'group', 'workspace', 'URL', 'PORT', 'time', 'until', 'settle']
