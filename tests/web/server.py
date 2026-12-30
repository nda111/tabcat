"""A corecat server with tabcat's plugin (apps/plugin), and a hub, for the dashboard's tests of the server (sync, the first connect, the
other devices' tabs). As corecat's client tests do it (corecat/client/test/e2e.py): the hub is corecat's own code (@corecat/client's
src/hub, built from tests/web/hub/) served at http://hub.csw.localhost:<HUB>; the server, from this repo's .venv, at 127.0.0.1:<SERVER>,
its data in a folder of its own. The dashboard (http://localhost:<PORT>, the harness's: the extension's test build talks to it) is told
the hub's address in localStorage 'tabcat:hub' (data/hub.ts: only on localhost). The test hub takes http://localhost:<any port> for
tabcat (tests/web/hub/vite.config.mjs): the one way it differs from corecat's.

Ports: the harness's PORT and PORT + 1, the server PORT + 2, the hub PORT + 3.

Its own site (corecat's site.py; Server(own_site=True)): the server itself serves the hub (the same test build) and the dashboard (the
harness's build of apps/web, as the plugin's wheel carries it) at addresses of its own, told apart by the address asked: OWN_HUB and
OWN_TABCAT, subdomains of own.localhost at the server's port (one site, as *.ghyeok.com is). The dashboard there finds its hub from
/_corecat/site.json, not from 'tabcat:hub'.
    from server import *
    srv = Server(); srv.start(); srv.user('boss')
    hub = serve_hub()
    ctx, sw, _ = launch(p, dashboard=False); use_hub(ctx)
    d = dashboard(ctx, sw, WS); connect(d, 'boss')"""
import json, os, pathlib, subprocess, sys, tempfile, time, http.server, threading, functools, shutil
import httpx
from common import *  # noqa: F401,F403
from common import ROOT, PORT, URL, until
from harness import _Lock, _newest, build_web, WEB_OUT

SERVER = PORT + 2
HUB_PORT = PORT + 3
SRV = f'http://127.0.0.1:{SERVER}'
HUB = f'http://hub.csw.localhost:{HUB_PORT}'
HUB_SRC = ROOT / 'tests' / 'web' / 'hub'
HUB_OUT = ROOT / 'tests' / 'web' / '.test' / 'hub'
CORECAT_CLIENT = ROOT / 'node_modules' / '@corecat' / 'client' / 'src'  # (corecat's release, as installed: its hub's sources are in it)
PASSWORD = 'correct horse'
OWN_HUB = f'http://hub.own.localhost:{SERVER}'
OWN_TABCAT = f'http://tabcat.own.localhost:{SERVER}'

SERVE = """
from corecat import App, config as C
from corecat.server import create_app
import tabcat_server.plugin as tabcat
import uvicorn
site = {site!r}
if site:
    tabcat.app.web = site['web']
cfg = C.load({data!r}, port={port}, hub_origins={hub!r}, **({{'public_url': {srv!r}, 'site_hub': site['hub'], 'site_apps': (f"tabcat={{site['tabcat']}}",), 'hub_web': site['hub_web']}} if site else {{}}))
# (dbcat's place, as far as tabcat sees it: the files app, whose My files the others save in and pick from)
dbcat = [App(name='dbcat', version='1.0.0', drive=True)] if {dbcat!r} else []
# (the tests' own caller of tabcat's tools, as another app on the server calls them: POST /api/toolcall/<tool>, the account's)
caller = App(name='toolcall', version='1.0.0')
@caller.route.post('/{{name}}')
def _call(name: str, user, body, core):
    from corecat import ToolError
    try:
        with core.tools.call(user, 'tabcat', name, body or {{}}, by='test') as r:
            return {{'ok': True, **r.public()}}
    except ToolError as e:
        return {{'ok': False, 'code': e.code, 'message': e.message}}
# (a pretend askcat, for the dashboard's box (Server(ask=True)): answers at once, saying what it was asked about; what it was asked,
# at GET /api/toolcall/asked)
asked = []
SAY = {ask!r} if isinstance({ask!r}, dict) else {{}}  # (Server(ask={{prompt: {{'text': …, 'card'?: {{'tool': …, 'args': …}}}}}}): the answer to that prompt, a card's words tabcat's own)
class Pretend:
    def __init__(self, core): self.core = core
    def ready(self, user): return {{'ready': True, 'model': SAY.get('model', 'pretend')}}
    def start(self, a):
        asked.append({{'app': a.app, 'prompt': a.prompt, 'context': a.context, 'lang': a.lang}})
        a.lent.close()
        return {{'run': f'r{{len(asked)}}', 'chat': 'c1'}}
    def state(self, user, app, run, after, tafter):
        c = asked[-1]['context']
        if (say := SAY.get(asked[-1]['prompt'])):
            if run in allowed:  # (its card allowed: the change done, as one step to undo)
                return {{'at': 0, 'done': True, 'text': say['text'] + allowed[run]['text'], 'card': None, 'steps': allowed[run]['steps']}}
            k = say.get('card')
            card = k and {{'id': 'k1', 'app': 'tabcat', 'tool': k['tool'], 'name': k['tool'], 'args': k['args'], **self.core.tools.card_view(user, 'tabcat', k['tool'], k['args'], asked[-1]['lang'])}}
            return {{'at': 0, 'done': not card, 'text': say['text'], 'card': card}}
        return {{'at': 1, 'done': True, 'text': f"About {{sum(len(p.get('tabs', [])) for p in c)}} tabs: {{', '.join(p.get('label', '') for p in c)}}"}}
    def stop(self, user, app, run): pass
    def approve(self, user, app, run, card, say, words, answer=None):
        k = (SAY.get(asked[-1]['prompt']) or {{}}).get('card')
        if k and say == 'once':  # (a card of SAY's, allowed: its tool run for real, with the card's view and the ticks given)
            v = self.core.tools.card_view(user, 'tabcat', k['tool'], k['args'], asked[-1]['lang']).get('view')
            r = self.core.tools.call(user, 'tabcat', k['tool'], k['args'], by='askcat', lang=asked[-1]['lang'], view=v if answer is not None else None, answer=answer)
            u = r.public().get('undo')
            allowed[run] = {{'text': k.get('done', ''), 'steps': [u] if u else []}}
    def picture(self, user, app, data, type): return {{'file': 'p'}}
allowed = {{}}
askcat = []
if {ask!r}:
    askcat = [App(name='askcat', version='1.0.0', provides=['ask'])]
    askcat[0].provide('ask')(lambda core: Pretend(core))
@caller.route.get('/asked')
def _asked(user):
    return {{'asked': asked}}
uvicorn.run(create_app(cfg, apps=[tabcat.app, *dbcat, caller, *askcat]), host='127.0.0.1', port={port}, log_level='warning')
"""


class Server:
    """corecat's server with tabcat's plugin, its data in a folder of its own (kept across a restart: stop(), start())"""
    def __init__(self, own_site=False, dbcat=False, ask=False):
        self.data = tempfile.mkdtemp(prefix='tabcat-srv-')
        self.p = None
        self.admin = None
        self.own_site = own_site
        self.dbcat = dbcat
        self.ask = ask

    def start(self):
        env = {**os.environ, 'CORECAT_NO_UPDATES': '1', 'CORECAT_NO_MDNS': '1', 'CORECAT_NO_TAILSCALE': '1'}
        site = None
        if self.own_site:  # (the hub's build, and the dashboard's as the harness built it for this port)
            if not (WEB_OUT / 'index.html').exists():
                build_web()
            site = {'hub': OWN_HUB, 'tabcat': OWN_TABCAT, 'hub_web': str(build_hub()), 'web': str(WEB_OUT)}
        self.p = subprocess.Popen([str(ROOT / '.venv' / 'bin' / 'python'), '-c', SERVE.format(data=self.data, port=SERVER, hub=HUB, srv=SRV, site=site, dbcat=self.dbcat, ask=self.ask)], cwd=str(ROOT), env=env)
        if not until(lambda: httpx.get(f'{SRV}/api/core/hello').status_code == 200, 30):
            raise RuntimeError('the server did not start')
        return self

    def stop(self):
        if self.p:
            self.p.terminate()
            self.p.wait(10)
            self.p = None

    def user(self, name):
        """An account (the first: the server's admin), signed in here for the tests to look at its data"""
        c = httpx.Client(base_url=SRV)
        if self.admin is None:
            r = c.post('/api/core/setup', json={'username': name, 'password': PASSWORD})
            r.raise_for_status()
            self.admin = c
            if not c.get('/api/core/me').is_success:
                c.post('/api/core/login', json={'username': name, 'password': PASSWORD}).raise_for_status()
            return c
        self.admin.post('/api/core/admin/users', json={'username': name, 'password': PASSWORD}).raise_for_status()
        c.post('/api/core/login', json={'username': name, 'password': PASSWORD}).raise_for_status()
        return c


def state(c):
    """The account's tabcat data on the server: its copy and the changes after it"""
    return c.get('/api/tabcat/sync/state').json()


def server_doc(c):
    """The account's data as the server's changes make it (1.x's steps, done here as data/steps.ts does them, enough for the tests)"""
    s = state(c)
    doc = json.loads(json.dumps((s['snapshot'] or {}).get('body') or {'workspaces': [], 'trash': [], 'look': {}}))
    KIDS = ('categories', 'groups', 'items')

    def find(lst, i, parent=None):
        for n in lst:
            if n['id'] == i:
                return n, lst, parent
            for k in KIDS:
                r = find(n.get(k) or [], i, n)
                if r:
                    return r
        return None

    def list_of(p):
        if p is None:
            return doc['workspaces']
        r = find(doc['workspaces'], p)
        if not r:
            return None
        n = r[0]
        for k in KIDS:
            if k in n:
                return n[k]
        return None

    def at(lst, a):
        if a is None:
            return 0
        i = next((j for j, n in enumerate(lst) if n['id'] == a), -1)
        return len(lst) if i < 0 else i + 1

    for o in s['ops']:
        for op in (o['body'] or {}).get('ops', []):
            k, i = op['o'], op.get('id')
            if k == 'add':
                was = find(doc['workspaces'], i)
                if was:
                    was[1].remove(was[0])
                    lst = list_of(op['p'])
                    if lst is not None:
                        was[0].update(op['f']); lst.insert(at(lst, op['a']), was[0])
                    continue
                lst = list_of(op['p'])
                if lst is None:
                    continue
                n = {**op['f'], 'id': i}
                t = n.get('type')
                n.update({'workspace': {'categories': []}, 'category': {'groups': []}, 'group': {'items': []}, 'folder': {'items': []}}.get(t, {}))
                lst.insert(at(lst, op['a']), n)
            elif k == 'move':
                was = find(doc['workspaces'], i)
                lst = list_of(op['p'])
                if was and lst is not None:
                    was[1].remove(was[0]); lst.insert(at(lst, op['a']), was[0])
            elif k == 'set':
                was = find(doc['workspaces'], i)
                if was:
                    was[0].update({x: v for x, v in op['f'].items() if x not in KIDS and x not in ('id', 'type')})
            elif k == 'del':
                was = find(doc['workspaces'], i)
                if was:
                    was[1].remove(was[0])
    return doc


def tool(c, name, args=None):
    """One of tabcat's tools called for the account signed in at `c` (the tests' caller, toolcall): its result's data, or ToolError's"""
    r = c.post(f'/api/toolcall/{name}', json=args or {})
    r.raise_for_status()
    return r.json()


def seed(c, workspaces):
    """An account with data already (a whole copy, as a browser's first)"""
    c.put('/api/tabcat/sync/snapshot', json={'seq': 0, 'first': True, 'body': {'workspaces': workspaces, 'trash': [], 'look': {}}}).raise_for_status()


def counts(doc):
    out = {}
    def walk(ns):
        for n in ns:
            out[n['type']] = out.get(n['type'], 0) + 1
            for k in ('categories', 'groups', 'items'):
                walk(n.get(k) or [])
    walk(doc['workspaces'])
    return out


def names(doc):
    return [w['name'] for w in doc['workspaces']]


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def build_hub():
    """The hub, built (again when its sources are newer: corecat's client, or tests/web/hub): a copy of its own, its folder"""
    newest = _newest([HUB_SRC, CORECAT_CLIENT])
    with _Lock():
        mark = HUB_OUT / '.built'
        if not (mark.exists() and mark.stat().st_mtime > newest):
            env = {**os.environ, 'HUB_OUT': str(HUB_OUT), 'PATH': f"{ROOT / '.venv' / 'bin'}:{os.environ['PATH']}"}
            subprocess.run(['npx', 'vite', 'build', '--config', str(HUB_SRC / 'vite.config.mjs')], cwd=ROOT, env=env, check=True, stdout=subprocess.DEVNULL)
            mark.write_text('')
        own = pathlib.Path(tempfile.mkdtemp(prefix='tabcat-hub-'))  # (a copy of its own: another test may build it again meanwhile)
        shutil.copytree(HUB_OUT, own, dirs_exist_ok=True)
    return own


def serve_hub():
    """The hub, built and served at HUB"""
    own = build_hub()
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', HUB_PORT), functools.partial(_Quiet, directory=str(own)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def use_hub(ctx):
    """The dashboard told where the tests' hub is (before it opens)"""
    ctx.add_init_script(f"if (location.origin === {json.dumps(URL.rstrip('/'))}) localStorage.setItem('tabcat:hub', {json.dumps(HUB)})")


def connect(d, sw, username, password=PASSWORD, hub=None, back=None):
    """The real way: the account dialog's Connect → the hub's /connect → the server's sign-in → yes → back to the dashboard.
    (The dashboard's tab pinned first: the extension takes a tab coming back to the dashboard's address, unpinned, while there's
    another dashboard, for a visit, and sends it back where it came from: see the report)"""
    hub, back = hub or HUB, back or URL
    if sw is not None:
        sw.evaluate("(u) => chrome.tabs.query({}).then((ts) => Promise.all(ts.filter((t) => (t.url || '').startsWith(u)).map((t) => chrome.tabs.update(t.id, { pinned: true }))))", back)
    d.click('#btn-account')
    d.click('#account-connect')
    d.wait_for_url(lambda u: u.startswith(f'{hub}/connect/'))
    d.wait_for_load_state('load')
    d.fill('#server', SRV)
    d.click('button')
    d.wait_for_url(lambda u: u.startswith(f'{SRV}/login'))
    d.wait_for_selector('#username', state='visible')
    d.fill('#username', username)
    d.fill('#password', password)
    d.keyboard.press('Enter')
    d.wait_for_url(lambda u: u.startswith(f'{SRV}/connect?'))
    d.wait_for_selector('#go', state='visible')
    d.click('#go')
    d.wait_for_url(lambda u: u.startswith(back), timeout=15000)
    try:
        d.wait_for_selector('[data-ready]', timeout=30000)
    except Exception:
        print('  [not ready]', d.url, d.inner_text('body')[:200], flush=True)
        d.screenshot(path=str(SHOTS / 'not-ready.png'))
        raise


def sync_status(d):
    return d.get_attribute('#btn-account', 'data-sync')
