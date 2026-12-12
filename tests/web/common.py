"""What the dashboard's tests share: the harness (tests/extension/harness.py), 1.x-shaped data to start from, and reading the doc"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'extension'))
from harness import *  # noqa: E402,F401,F403

DOC = """new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const q = r.result.transaction('kv').objectStore('kv').get('doc'); q.onsuccess = () => ok(q.result ?? null) } })"""


def L(i, url=None, name=None): return {'id': i, 'type': 'link', 'url': url or f'http://localhost:{PORT}/page?{i}', 'name': name or i, 'icon': '', 'description': '', 'createdAt': 1}
def F(i, items, **kw): return {'id': i, 'type': 'folder', 'name': i, 'symbol': '', 'collapsed': False, 'items': items, **kw}
def G(i, items, column=0, **kw): return {'id': i, 'type': 'group', 'name': i, 'symbol': '', 'color': '', 'note': '', 'collapsed': False, 'column': column, 'items': items, **kw}
def C(i, groups): return {'id': i, 'type': 'category', 'name': i, 'groups': groups}
def W(i, cats, **kw): return {'id': i, 'type': 'workspace', 'name': i, 'symbol': '', 'description': '', 'categories': cats, **kw}


def dashboard(ctx, sw, workspaces, size=(1300, 800), look=None):
    """The dashboard, with these workspaces (as 1.x's data, taken the first time it opens)"""
    if sw is not None:
        sw.evaluate('(o) => chrome.storage.local.set(o)', {'tabcat': {'version': 1, 'workspaces': workspaces}, **({'tabcat:settings': look} if look else {})})
    d = ctx.new_page()
    d.set_viewport_size({'width': size[0], 'height': size[1]})
    errors = []
    d.on('pageerror', lambda e: errors.append(str(e)))
    d.errors = errors
    d.goto(URL)
    d.wait_for_selector('[data-ready]', timeout=15000)
    return d


def doc(d):
    return d.evaluate(DOC)


def find(d, id):
    def rec(list_):
        for n in list_:
            if n['id'] == id: return n
            for k in ('categories', 'groups', 'items'):
                r = rec(n.get(k, []))
                if r: return r
    return rec(doc(d)['workspaces'])


# The browser's own scrollbars (drawn in a browser launched with bars=True; Playwright's are hidden otherwise): where one shows, up and
# down or sideways. tabcat draws its own everywhere (ui/scrolls.tsx), so none should.
_BARS = """(e) => { const s = getComputedStyle(e), out = []
  if (e.offsetWidth - e.clientWidth - parseFloat(s.borderLeftWidth) - parseFloat(s.borderRightWidth) > 0.5 && /auto|scroll/.test(s.overflowY)) out.push('y')
  if (e.offsetHeight - e.clientHeight - parseFloat(s.borderTopWidth) - parseFloat(s.borderBottomWidth) > 0.5 && /auto|scroll/.test(s.overflowX)) out.push('x')
  return out.map((a) => `${e.id ? '#' + e.id : (e.className && e.className.baseVal === undefined ? '.' + e.className.split(' ')[0] : e.tagName)}:${a}`) }"""


def native_bars(d, within='body'):
    """The browser's scrollbars showing now, in `within` (and on the page itself)"""
    return d.evaluate(f"""(within) => {{ const bars = {_BARS}, out = []
      if (innerWidth > document.documentElement.clientWidth || innerHeight > document.documentElement.clientHeight) out.push('the page')
      for (const e of document.querySelectorAll(`${{within}}, ${{within}} *`)) out.push(...bars(e))
      return [...new Set(out)] }}""", within)


def watch_bars(d, ms=900):
    """Starts noting, every frame for `ms`, any of the browser's scrollbars that shows anywhere (bars_seen: what was)"""
    d.evaluate(f"""(ms) => {{ const bars = {_BARS}; window.__bars = new Set(); const t0 = performance.now()
      const look = () => {{ if (innerWidth > document.documentElement.clientWidth) __bars.add('the page')
        for (const e of document.querySelectorAll('*')) for (const b of bars(e)) __bars.add(b)
        if (performance.now() - t0 < ms) requestAnimationFrame(look) }}; requestAnimationFrame(look) }}""", ms)


def bars_seen(d):
    return d.evaluate('[...(window.__bars || [])]')
