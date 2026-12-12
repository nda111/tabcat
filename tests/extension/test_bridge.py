"""The dashboard and the extension: only the dashboard's page may talk to it; what's open, told and changed; tabs opened in a tab group
that follows its group's look, moved in and out of tab groups, closed and opened again where they were; the board's outline left for the
popup; what was saved, taken; 1.x's data given once asked."""
from harness import *

serve()
with sync_playwright() as p:
    ctx, sw, dash = launch(p)
    h = dash.evaluate('window.hello')
    check(h['app'] == 'tabcat' and {'tabs', 'openUrls', 'outbox', 'legacy'} <= set(h['caps']), f'hello: its caps ({h})')

    # family protocol 1 (another app's page asking, no server, no tab of tabcat): hello
    fam = dash.evaluate(f"chrome.runtime.sendMessage('{EXT_ID}', {{ type: 'hello' }})")
    check(fam.get('app') == 'tabcat' and fam.get('protocol') == 1, f'family hello: answered ({fam})')

    # a page elsewhere (127.0.0.1) can't reach it
    other = ctx.new_page(); other.goto(page_url('elsewhere', other=True))
    reached = other.evaluate(f"""new Promise((r) => {{ try {{ const p = chrome.runtime.connect('{EXT_ID}'); p.onMessage.addListener(() => r(true)); p.onDisconnect.addListener(() => r(false)); p.postMessage({{ id: 1, cmd: 'hello' }}) }} catch {{ r(false) }} setTimeout(() => r(false), 1500) }})""")
    check(reached is False, 'a page that is not the dashboard gets nothing')
    other.close()

    # what's open: not the dashboard itself; told as it changes
    a = ctx.new_page(); a.goto(page_url('a'))
    got = ext(dash, 'getTabs')
    urls = [t['url'] for w in got['windows'] for t in w['tabs']]
    check(page_url('a') in urls and not any(u.startswith(URL) and '/page' not in u for u in urls), f'getTabs: the pages open, not the dashboard ({urls})')
    dash.evaluate('window.events = []')
    b = ctx.new_page(); b.goto(page_url('b'))
    check(until(lambda: any(e['event'] == 'tabs' for e in dash.evaluate('window.events'))), "a tab opened: 'tabs' told")

    # opened as a group, in a tab group of its own, that follows the group's look
    r = ext(dash, 'openUrls', {'sets': [{'urls': [page_url('g1'), page_url('g2')], 'id': 'grp1', 'title': '📚 Reading', 'color': 'teal'}]})
    check(r['opened'] == 2 and 'grp1' in r['groups'], f'openUrls: 2 opened, in a tab group ({r})')
    gid = r['groups']['grp1']
    look = lambda: sw.evaluate(f'chrome.tabGroups.get({gid}).then(g => [g.title, g.color])')
    check(look() == ['📚 Reading', 'cyan'], f"the tab group: the group's name and colour (teal: cyan) ({look()})")
    ext(dash, 'tabGroupLooks', {'looks': {'grp1': {'title': '📚 Papers', 'color': 'red'}}, 'saved': False})
    check(until(lambda: look() == ['📚 Papers', 'red']), f'an edit, not saved yet: shown on its tab group ({look()})')
    ext(dash, 'tabGroupLooks', {'looks': {'grp1': {'title': '📚 Reading', 'color': 'teal'}}})
    check(until(lambda: look() == ['📚 Reading', 'cyan']), f'saved: as it is ({look()})')

    # moved between two tabs of the tab group: joins it; out of it: leaves it
    ts = tabs(sw)
    g = sorted([t for t in ts if t['groupId'] == gid], key=lambda t: t['index'])
    bt = next(t for t in ts if t['url'] == page_url('b'))
    ext(dash, 'moveTabs', {'tabIds': [bt['id']], 'windowId': g[1]['windowId'], 'index': g[1]['index']})
    check(until(lambda: next(t for t in tabs(sw) if t['id'] == bt['id'])['groupId'] == gid), 'moved between two of its tabs: in the tab group')
    ext(dash, 'moveTabs', {'tabIds': [bt['id']], 'windowId': g[1]['windowId'], 'index': -1})
    check(until(lambda: next(t for t in tabs(sw) if t['id'] == bt['id'])['groupId'] == -1), 'moved to the end: out of it')

    # closed, given back as they were; opened again in their tab group
    ids = [t['id'] for t in tabs(sw) if t['groupId'] == gid]
    closed = ext(dash, 'closeTabs', {'tabIds': ids})
    check(len(closed) == 2 and all(c['group']['title'] == '📚 Reading' for c in closed), f'closeTabs: given back, with their tab group ({len(closed)})')
    check(until(lambda: not [t for t in tabs(sw) if t['id'] in ids]), 'and closed')
    back = ext(dash, 'reopen', {'tabs': closed})
    titles = sw.evaluate(f"Promise.all({json.dumps([b['groupId'] for b in back])}.map(g => chrome.tabGroups.get(g).then(x => x.title)))")
    check(len(back) == 2 and set(titles) == {'📚 Reading'} and len({b['groupId'] for b in back}) == 1, f'reopen: both back, in one tab group like it ({titles})')

    # the board's outline, for the popup; the outbox, taken
    view = {'workspaces': [{'id': 'w1', 'type': 'workspace', 'name': 'Home', 'kids': [{'id': 'c1', 'type': 'category', 'name': 'Work', 'kids': [{'id': 'g1', 'type': 'group', 'name': 'Inbox'}]}]}],
            'settings': {'closeOnSave': True, 'pinnedDashboard': True, 'language': 'en', 'theme': 'system', 'defaultGroupId': 'g1'}}
    ext(dash, 'setView', view)
    kept = sw.evaluate("chrome.storage.local.get('tabcat:view').then(r => r['tabcat:view'])")
    check(kept['workspaces'] == view['workspaces'] and kept['settings']['defaultGroupId'] == 'g1', 'setView: kept for the popup')
    sw.evaluate("chrome.storage.local.set({'tabcat:outbox': [{id: 'o1', at: 1, kind: 'save', to: null, tabs: [{url: 'https://example.com/', title: 'Example', icon: ''}]}]})")
    check(until(lambda: any(e['event'] == 'outbox' for e in dash.evaluate('window.events'))), "something saved: 'outbox' told")
    check([o['id'] for o in ext(dash, 'outbox')] == ['o1'], 'outbox: what is waiting')
    ext(dash, 'taken', {'ids': ['o1']})
    check(ext(dash, 'outbox') == [], 'taken: gone from it')

    # 1.x's data, as it is (and still there after)
    check(ext(dash, 'legacy') is None, 'legacy: none (a new install)')
    sw.evaluate("chrome.storage.local.set({tabcat: {workspaces: [{id: 'x'}]}, 'tabcat:settings': {theme: 'dark'}})")
    old = ext(dash, 'legacy')
    check(old['tabcat']['workspaces'][0]['id'] == 'x' and old['tabcat:settings']['theme'] == 'dark', "legacy: 1.x's data and settings")
    check(sw.evaluate("chrome.storage.local.get('tabcat').then(r => !!r.tabcat)"), 'and left where it was')

    # what the store warns of: less than 1.3.0 (its manifest, as published: no tabcat.ghyeok.com any more), nothing new
    new = json.loads((OUT.parent / 'chrome-mv3' / 'manifest.json').read_text()) if (OUT.parent / 'chrome-mv3' / 'manifest.json').exists() else None
    if new:
        warn = lambda m: sw.evaluate('(m) => chrome.management.getPermissionWarningsByManifest(JSON.stringify(m))', m)
        old = json.loads(subprocess.run(['git', 'show', 'extension-v1.3.0:manifest.json'], cwd=ROOT, capture_output=True, text=True).stdout or 'null') \
            or json.loads(subprocess.run(['git', 'show', 'dfac348:manifest.json'], cwd=ROOT, capture_output=True, text=True).stdout)
        for k in ('key', 'externally_connectable'): old.pop(k, None)
        old['host_permissions'] = [h for h in old.get('host_permissions', []) if 'localhost' not in h and '127.0.0.1' not in h]
        w_new, w_old = warn(new), warn(old)
        check(set(w_new) < set(w_old), f'store warnings: fewer than 1.3.0, none new ({w_new} < {w_old})')

    check(set(ext(dash, 'getShortcuts')) >= {'open-dashboard', 'save-tab', 'save-window'}, 'getShortcuts: its commands')
    ctx.close()
done()
