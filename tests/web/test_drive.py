"""dbcat, for exports and imports (Settings > Data; corecat's one drive): connected to a server with dbcat, each has it beside this computer:
the workspaces picked saved in the person's files (from AppData/tabcat), again under the same name as a new version or both kept, and
imported from there; the settings too. Called off: nothing saved. Not connected, or a server without dbcat: the buttons aren't there."""
import json
from server import *

WS = [W('Home', [C('General', [G('Inbox', [L('h1'), L('h2')])])])]
HERE = ['#btn-export', '#btn-import', '#btn-export-settings', '#btn-import-settings']
DRIVE = ['#btn-export-drive', '#btn-import-drive', '#btn-export-settings-drive', '#btn-import-settings-drive']


def settings(d):
    if not d.locator('#settings').count():
        d.click('#side-settings')
    d.wait_for_selector('#btn-export')
    return d


def closed(d):
    while d.locator('[role=dialog]').count():
        d.keyboard.press('Escape'); d.wait_for_timeout(400)


def folder(c, path):
    """What's in a folder of My files, as dbcat sees it ({name: node}); None: not there"""
    at = next(s['root'] for s in c.get('/api/dbcat/store/spaces').json()['spaces'] if s['space'] == 'files')['id']
    for name in [*path, None]:
        nodes = {n['name']: n for n in c.get('/api/dbcat/store', params={'folder': at}).json()['nodes']}
        if name is None:
            return nodes
        if name not in nodes:
            return None
        at = nodes[name]['id']


def content(c, node):
    return json.loads(c.get(f"/api/dbcat/store/{node['id']}/content", follow_redirects=True).content)


def pick_all(d):
    """The tree of what to export or import: all of it, as it comes"""
    d.wait_for_selector('#picker-ok'); d.click('#picker-ok')


def save(d):
    d.wait_for_selector('#drive-pick-name')
    check(until(lambda: d.locator('#drive-pick-ok').is_enabled(), 8), 'the folder there: it can be saved')
    d.click('#drive-pick-ok')


srv = Server(dbcat=True).start()
boss = srv.user('boss')
serve(site='web')
serve_hub()
try:
    with sync_playwright() as p:
        ctx, sw, _ = launch(p, dashboard=False)
        use_hub(ctx)
        d = dashboard(ctx, sw, WS)
        settings(d)
        check(all(d.locator(x).count() == 1 for x in HERE) and not any(d.locator(x).count() for x in DRIVE), 'not connected: this computer only')
        closed(d)
        connect(d, sw, 'boss')
        until(lambda: sync_status(d) == 'synced', 20)
        settings(d)
        check(until(lambda: all(d.locator(x).is_visible() for x in DRIVE), 8) and all(d.locator(x).is_visible() for x in HERE), 'connected, dbcat there: beside this computer, both ways')
        d.screenshot(path='/tmp/claude-1000/s/365343611059/scratchpad/drive-settings.png')

        # called off: nothing there
        d.click('#btn-export-drive'); pick_all(d)
        d.wait_for_selector('#drive-pick-name')
        name = d.input_value('#drive-pick-name')
        check(name.startswith('tabcat-') and name.endswith('.json'), f'asked where, its name given ({name})')
        d.wait_for_timeout(700); d.screenshot(path='/tmp/claude-1000/s/365343611059/scratchpad/drive-save.png')
        d.click('#drive-pick-cancel')
        check(until(lambda: d.locator('#drive-pick').count() == 0) and folder(boss, ['AppData', 'tabcat']) is None and d.locator('#settings').is_visible(), 'called off: nothing saved, Settings still there')

        # saved: in AppData/tabcat, the file a download would be
        d.click('#btn-export-drive'); pick_all(d); save(d)
        check(until(lambda: name in (folder(boss, ['AppData', 'tabcat']) or {}), 8), f"saved in AppData/tabcat ({list(folder(boss, ['AppData', 'tabcat']) or {})})")
        check(until(lambda: name in ' '.join(d.locator('[data-sonner-toast]').all_inner_texts())), 'and said so, by its name')
        node = folder(boss, ['AppData', 'tabcat'])[name]
        got = content(boss, node)
        check(got['app'] == 'tabcat' and got['kind'] == 'data' and 'Home' in [w['name'] for w in got['workspaces']] and node['type'] == 'application/json', 'a data file, JSON')

        # the same name again: a new version, or both
        d.click('#btn-export-drive'); pick_all(d); save(d)
        d.wait_for_selector('#drive-pick-clash'); d.click('#drive-pick-version')
        check(until(lambda: folder(boss, ['AppData', 'tabcat'])[name].get('versions') == 1, 8) and len(folder(boss, ['AppData', 'tabcat'])) == 1, 'a new version of it: one file, the one before kept as its version')
        d.click('#btn-export-drive'); pick_all(d); save(d)
        d.wait_for_selector('#drive-pick-clash'); d.click('#drive-pick-both')
        check(until(lambda: len(folder(boss, ['AppData', 'tabcat'])) == 2, 8), f"or both kept ({list(folder(boss, ['AppData', 'tabcat']))})")

        # the settings, out and in
        d.click('#btn-export-settings-drive'); save(d)
        sname = lambda: next((n for n in folder(boss, ['AppData', 'tabcat']) if n.startswith('tabcat-settings')), None)
        check(until(lambda: sname(), 8) and content(boss, folder(boss, ['AppData', 'tabcat'])[sname()])['kind'] == 'settings', f'the settings saved ({sname()})')
        d.click('#btn-import-settings-drive')
        d.wait_for_selector(f'#drive-pick :text("{sname()}")')
        d.click(f'#drive-pick :text("{sname()}")'); until(lambda: d.locator('#drive-pick-ok').is_enabled()); d.click('#drive-pick-ok')
        check(until(lambda: 'Settings imported' in ' '.join(d.locator('[data-sonner-toast]').all_inner_texts()), 8), 'the settings imported from there')

        # a settings file picked as data: refused, with why
        d.click('#btn-import-drive')
        d.wait_for_selector(f'#drive-pick :text("{sname()}")')
        d.screenshot(path='/tmp/claude-1000/s/365343611059/scratchpad/drive-open.png')
        d.click(f'#drive-pick :text("{sname()}")'); until(lambda: d.locator('#drive-pick-ok').is_enabled()); d.click('#drive-pick-ok')
        check(until(lambda: 'use Import settings' in ' '.join(d.locator('[data-sonner-toast]').all_inner_texts()), 8), 'a settings file as data: refused')
        # the data, back in: beside what's there
        n = len(doc(d)['workspaces'])
        d.click('#btn-import-drive')
        d.wait_for_selector(f'#drive-pick :text-is("{name}")')
        d.click(f'#drive-pick :text-is("{name}")'); until(lambda: d.locator('#drive-pick-ok').is_enabled()); d.click('#drive-pick-ok')
        pick_all(d)
        check(until(lambda: len(doc(d)['workspaces']) > n, 8), 'imported from there: its workspaces beside what was here')
        check(not d.errors, f'no page errors {d.errors}')
        closed(d)

        # the server without dbcat (or turned off): this computer only
        srv.stop(); srv.dbcat = False; srv.start()
        d.reload(); d.wait_for_selector('[data-ready]', timeout=30000)
        until(lambda: sync_status(d) == 'synced', 20)
        settings(d); d.wait_for_timeout(1500)
        check(all(d.locator(x).is_visible() for x in HERE) and not any(d.locator(x).count() for x in DRIVE), 'a server without dbcat: this computer only')
        ctx.close()
finally:
    srv.stop()
done()
