"""1.x's data, kept in the extension, taken by the 2.0 dashboard the first time it opens: every workspace, category, group, folder and
link, Recently deleted and the settings; the extension keeps its copy; taken once. Opened first without it (the starter board, untouched):
1.x's takes its place once the extension's there. What the popup saved meanwhile (the outbox) put on the board, and an undo of it; the
popup's outline sent. No extension at all (a phone): the starter board. (D1; 1.x's test_upgrade.py, test_compat.py)"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'extension'))
from harness import *  # noqa: E402

DOC = """new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const q = r.result.transaction('kv').objectStore('kv').get('doc'); q.onsuccess = () => ok(q.result ?? null) } })"""
GET = lambda key: f"""new Promise((ok) => {{ const r = indexedDB.open('tabcat'); r.onsuccess = () => {{ const q = r.result.transaction('kv').objectStore('kv').get('{key}'); q.onsuccess = () => ok(q.result ?? null) }} }})"""


def link(i, url=None): return {'id': f'l{i}', 'type': 'link', 'url': url or f'https://example.com/{i}', 'name': f'Link {i}', 'icon': '', 'description': '', 'createdAt': 1}
def folder(i, items): return {'id': f'f{i}', 'type': 'folder', 'name': f'Folder {i}', 'symbol': '', 'collapsed': False, 'items': items}
def group(i, items, **more): return {'id': f'g{i}', 'type': 'group', 'name': f'Group {i}', 'symbol': '📚', 'color': 'teal', 'note': 'a note', 'collapsed': False, 'column': i % 3, 'items': items, **more}


OLD = {'version': 1, 'workspaces': [
    {'id': 'w1', 'type': 'workspace', 'name': 'Home', 'symbol': '🏠', 'description': '', 'categories': [
        {'id': 'c1', 'type': 'category', 'name': 'Work', 'groups': [group(1, [link(1), link(2), folder(1, [link(3), folder(2, [link(4)])])]), group(2, [], future='kept')]},
        {'id': 'c2', 'type': 'category', 'name': 'Reading', 'groups': [group(3, [link(5)])]}]},
    {'id': 'w2', 'type': 'workspace', 'name': 'Side', 'symbol': ':tabcat:', 'description': 'd', 'categories': [
        {'id': 'c3', 'type': 'category', 'name': 'Misc', 'groups': [group(4, [link(6), link(7), link(8)])]}]}]}
WANT = {'workspace': 2, 'category': 3, 'group': 4, 'folder': 2, 'link': 8}
TRASH = [{'id': 't1', 'node': link(99), 'parentId': 'g1', 'index': 0, 'trail': [], 'deletedAt': int(time.time() * 1000) - 86400000}]
SETTINGS = {'theme': 'dark', 'accent': 'blue', 'language': 'ko', 'columns': 4, 'closeOnSave': False, 'defaultGroupId': 'g3', 'pinnedDashboard': False, 'server': 'https://old.example'}


def count(doc):
    c = {k: 0 for k in WANT}
    def rec(n):
        c[n['type']] += 1
        for k in ('categories', 'groups', 'items'):
            for x in n.get(k, []): rec(x)
    for w in doc['workspaces']: rec(w)
    return c


def put_legacy(sw):
    sw.evaluate('(o) => chrome.storage.local.set(o)', {'tabcat': OLD, 'tabcat:trash': TRASH, 'tabcat:settings': SETTINGS})


def open_dash(ctx):
    d = ctx.new_page(); d.goto(URL); d.wait_for_selector('[data-ready]', timeout=15000)
    return d


serve(site='web')
with sync_playwright() as p:
    # 1.x's there: taken, all of it
    ctx, sw, _ = launch(p, dashboard=False)
    put_legacy(sw)
    d = open_dash(ctx)
    doc = until(lambda: d.evaluate(DOC))
    check(count(doc) == WANT, f'every workspace, category, group, folder and link ({count(doc)})')
    g2 = next(g for w in doc['workspaces'] for c in w['categories'] for g in c['groups'] if g['id'] == 'g2')
    check(g2.get('future') == 'kept' and g2['color'] == 'cyan' and g2['note'] == 'a note', f"a group's fields as they were, one this version doesn't know kept (teal: cyan) ({g2})")
    check([e['id'] for e in doc['trash']] == ['t1'], 'Recently deleted')
    look = doc['look']
    check(look['theme'] == 'dark' and look['language'] == 'ko' and look['columns'] == 4 and look['closeOnSave'] is False and look['defaultGroupId'] == 'g3', f'the settings ({look})')
    check('server' not in look, "not 1.x's server (2.0 connects through the hub)")
    check(d.evaluate("JSON.parse(localStorage.getItem('tabcat:local')).pinnedDashboard") is False, "this browser's own: the dashboard not pinned")
    taken = d.evaluate(GET('legacy'))
    check(taken and taken['counts'] == WANT, f'what was taken, noted ({taken and taken["counts"]})')
    check(sw.evaluate("chrome.storage.local.get('tabcat').then(r => r.tabcat.workspaces.length)") == 2, 'the extension keeps its copy')

    # the popup's outline, sent
    view = until(lambda: sw.evaluate("chrome.storage.local.get('tabcat:view').then(r => r['tabcat:view'])"))
    names = [w['name'] for w in view['workspaces']] if view else []
    check(names == ['Home', 'Side'] and view['settings']['language'] == 'ko' and view['settings']['pinnedDashboard'] is False, f'the outline and settings, for the popup ({names})')
    check('url' not in json.dumps(view), 'no links in it')

    # taken once: changed here, opened again, not taken over again
    sw.evaluate("chrome.storage.local.get('tabcat').then(r => { r.tabcat.workspaces[0].name = 'Changed in 1.x'; return chrome.storage.local.set(r) })")
    d.reload(); d.wait_for_selector('[data-ready]')
    check(d.evaluate(DOC)['workspaces'][0]['name'] == 'Home', 'opened again: not taken over again')

    # what the popup saved meanwhile: on the board, the outbox emptied
    sw.evaluate("chrome.storage.local.set({'tabcat:outbox': [{id: 'o1', at: 1765400000000, kind: 'save', to: 'g4', tabs: [{url: 'https://saved.example/a', title: 'Saved A', icon: ''}]}, {id: 'o2', at: 1765400000000, kind: 'save', to: null, newGroup: true, tabs: [{url: 'https://saved.example/b', title: 'B', icon: ''}, {url: 'https://saved.example/c', title: 'C', icon: ''}]}]})")
    got = until(lambda: (lambda doc: count(doc)['link'] == 11 and doc)(d.evaluate(DOC)))
    g4 = next(g for w in got['workspaces'] for c in w['categories'] for g in c['groups'] if g['id'] == 'g4') if got else {'items': []}
    check(bool(got) and g4['items'][-1]['url'] == 'https://saved.example/a', 'saved from the popup: in the group it chose')
    new = [g for w in (got or {'workspaces': []})['workspaces'] for c in w['categories'] for g in c['groups'] if g['name'].endswith('저장')]
    check(len(new) == 1 and [l['name'] for l in new[0]['items']] == ['B', 'C'], f"a window saved: a new group, named for when (in Korean, the language) ({[g['name'] for g in new]})")
    check(until(lambda: sw.evaluate("chrome.storage.local.get('tabcat:outbox').then(r => r['tabcat:outbox'])") == []), 'the outbox, emptied')
    sw.evaluate("chrome.storage.local.set({'tabcat:outbox': [{id: 'o3', at: 2, kind: 'undo', of: 'o2'}]})")
    check(until(lambda: count(d.evaluate(DOC))['link'] == 9 and not any(g['name'].endswith('저장') for w in d.evaluate(DOC)['workspaces'] for c in w['categories'] for g in c['groups'])), 'an undo of one taken: what it added, out again')
    ctx.close()

    # opened first without 1.x's: the starter board; 1.x's there later (the board untouched): it takes its place
    ctx, sw, _ = launch(p, dashboard=False)
    d = open_dash(ctx)
    first = d.evaluate(DOC)
    check(count(first)['workspace'] == 1 and d.evaluate(GET('pristine')) is True, 'nothing to take: the starter board')
    put_legacy(sw)
    d.reload(); d.wait_for_selector('[data-ready]')
    check(until(lambda: count(d.evaluate(DOC)) == WANT), "the starter board untouched, 1.x's there now: it takes its place")
    ctx.close()

    # no extension (a phone, another browser): the starter board, working
    ctx, _, _ = launch(p, dashboard=False, extension=False)
    d = open_dash(ctx)
    check(count(d.evaluate(DOC))['workspace'] == 1, 'no extension: the starter board')
    ctx.close()
done()
