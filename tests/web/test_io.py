"""Export and import (D8, Settings > Data): a 1.x export (its exact shape: app, kind, exportedAt, version, workspaces as 1.x kept them)
imported: the workspaces picked added with fresh ids, as one undo step; exported again, picked in the tree, and read back: the same
counts; a settings file out and in (a 1.x one too: what 2.0 hasn't left out); a wrong file refused. (1.x's exportData / readJson)"""
import json, os, tempfile
from common import *

WS = [W('Home', [C('General', [G('Inbox', [L('h1')])])])]
# a 1.x export, as 1.x's exportData wrote it (web/js/app.js): links with icon and createdAt, groups with their column, note, collapsed
OLD = {'app': 'tabcat', 'kind': 'data', 'exportedAt': '2026-11-30T09:12:44.120Z', 'version': 1, 'workspaces': [
    {'id': 'mw1a2b3c', 'type': 'workspace', 'name': 'Research', 'symbol': '📚', 'description': 'papers and tools', 'categories': [
        {'id': 'mc1', 'type': 'category', 'name': 'Vision', 'groups': [
            {'id': 'mg1', 'type': 'group', 'name': 'Papers', 'symbol': '📄', 'color': 'purple', 'note': '**Due** Friday\n[ ] read', 'collapsed': False, 'column': 0, 'items': [
                {'id': 'ml1', 'type': 'link', 'url': 'https://arxiv.org/abs/1', 'name': 'Paper 1', 'icon': 'https://arxiv.org/favicon.ico', 'description': '', 'createdAt': 1764000000000},
                {'id': 'mf1', 'type': 'folder', 'name': 'Later', 'symbol': '', 'collapsed': True, 'items': [
                    {'id': 'ml2', 'type': 'link', 'url': 'https://arxiv.org/abs/2', 'name': 'Paper 2', 'icon': '', 'description': 'skim', 'createdAt': 1764000000001}]}]},
            {'id': 'mg2', 'type': 'group', 'name': 'Tools', 'symbol': 'T', 'color': 'teal', 'note': '', 'collapsed': False, 'column': 1, 'items': [
                {'id': 'ml3', 'type': 'link', 'url': 'https://colab.research.google.com/', 'name': 'Colab', 'icon': '', 'description': '', 'createdAt': 1764000000002}]}]},
        {'id': 'mc2', 'type': 'category', 'name': 'NLP', 'groups': [
            {'id': 'mg3', 'type': 'group', 'name': 'Reading', 'symbol': '', 'color': '', 'note': '', 'collapsed': False, 'column': 0, 'items': [
                {'id': 'ml4', 'type': 'link', 'url': 'https://example.com/', 'name': 'Example', 'icon': '', 'description': '', 'createdAt': 1764000000003}]}]}]},
    {'id': 'mw2', 'type': 'workspace', 'name': 'Trip', 'symbol': '✈️', 'description': '', 'categories': [
        {'id': 'mc3', 'type': 'category', 'name': 'Plans', 'groups': [
            {'id': 'mg4', 'type': 'group', 'name': 'Stay', 'symbol': '🏠', 'color': 'orange', 'note': '', 'collapsed': False, 'column': 0, 'items': [
                {'id': 'ml5', 'type': 'link', 'url': 'https://www.airbnb.com/', 'name': 'Airbnb', 'icon': '', 'description': '', 'createdAt': 1764000000004}]}]}]}]}
OLD_SETTINGS = {'app': 'tabcat', 'kind': 'settings', 'exportedAt': '2026-11-30T09:13:00.000Z', 'settings': {
    'language': 'ko', 'closeOnSave': False, 'groupTabs': True, 'checkUpdates': True, 'autoSuspendMinutes': 15, 'theme': 'dark', 'accent': 'green', 'columns': 4}}


def counts(ws):
    c = {'workspace': 0, 'category': 0, 'group': 0, 'folder': 0, 'link': 0}
    def rec(n):
        c[n['type']] += 1
        for k in ('categories', 'groups', 'items'):
            for x in n.get(k, []): rec(x)
    for w in ws: rec(w)
    return c


tmp = tempfile.mkdtemp()
def write(name, data):
    path = os.path.join(tmp, name); open(path, 'w').write(json.dumps(data)); return path


def settings(d):
    """Settings opened, once no dialog is closing: a click while one still is can be swallowed (corecat's swallowNextClick); tried again if so"""
    until(lambda: d.locator('[role=dialog]').count() == 0, 4)
    for _ in range(3):
        d.click('#side-settings')
        if until(lambda: d.locator('#btn-export').is_visible(), 3): return

serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS)
    settings(d)

    # a 1.x export in: the tree, all ticked; the workspaces added, fresh ids, one undo step
    d.set_input_files('#import-file', write('old.json', OLD))
    check(until(lambda: d.locator('#picker').is_visible()), 'Import data: the tree to pick from')
    check(d.inner_text('#picker-count') == '4 of 4 selected', f'all ticked to begin with ({d.inner_text("#picker-count")})')
    d.click('#picker-ok')
    got = until(lambda: (lambda ws: ws if len(ws) == 3 else None)(doc(d)['workspaces']))
    check(got and [w['name'] for w in got] == ['Home', 'Research', 'Trip'], f'added after what was there ({got and [w["name"] for w in got]})')
    check(counts(got[1:]) == counts(OLD['workspaces']), f'every node in ({counts(got[1:])})')
    ids = json.dumps(got[1:])
    check(not any(f'"{i}"' in ids for i in ('mw1a2b3c', 'mg1', 'ml1', 'mf1')), 'with fresh ids')
    r = got[1]['categories'][0]['groups'][0]
    check(r['note'].startswith('**Due**') and r['color'] == 'purple' and r['items'][1]['collapsed'] is True and r['items'][0]['icon'] == 'https://arxiv.org/favicon.ico', "each node's fields as they were")
    check(got[1]['categories'][0]['groups'][1]['color'] == 'cyan', "1.x's old colour names read as 1.x read them (teal: cyan)")
    check(until(lambda: not d.locator('#settings').is_visible()) and d.inner_text('#ws-head h1') == 'Research', 'Settings makes way; the first one shown')
    check(until(lambda: d.locator('[data-sonner-toast]:has-text("Imported 2 workspaces")').count() == 1), 'a toast says so')
    d.click('#board'); d.keyboard.press('Control+z')
    check(until(lambda: [w['name'] for w in doc(d)['workspaces']] == ['Home']), 'one Ctrl+Z takes them all away')
    d.keyboard.press('Control+Shift+z')
    check(until(lambda: len(doc(d)['workspaces']) == 3), 'and Ctrl+Shift+Z brings them back')

    # part of it: a category unticked
    settings(d)
    d.set_input_files('#import-file', write('old.json', OLD))
    until(lambda: d.locator('#picker').is_visible())
    d.locator('#picker-tree .pick-row', has_text='Trip').locator('[role=checkbox]').click()
    d.locator('#picker-tree .pick-row', has_text='Research').locator('.twisty').click()  # (folded)
    d.locator('#picker-tree .pick-row', has_text='Research').locator('.twisty').click()  # (open again)
    d.locator('#picker-tree .pick-row', has_text='NLP').locator('[role=checkbox]').click()
    check(d.inner_text('#picker-count') == '2 of 4 selected' and d.locator('#picker-tree .pick-row', has_text='Research').locator('[role=checkbox]').get_attribute('data-state') == 'indeterminate',
          'a category unticked: its workspace partly ticked')
    d.click('#picker-ok')
    got = until(lambda: (lambda ws: ws if len(ws) == 4 else None)(doc(d)['workspaces']))
    check(got and [c['name'] for c in got[3]['categories']] == ['Vision'], 'only what was ticked')

    # export: the tree (everything ticked), the file as 1.x wrote it, read back the same
    settings(d)
    d.click('#btn-export')
    until(lambda: d.locator('#picker').is_visible())
    d.locator('#picker-tree .pick-row', has_text='Home').locator('[role=checkbox]').click()
    with d.expect_download() as dl:
        d.click('#picker-ok')
    out = json.loads(open(dl.value.path()).read())
    check(out['app'] == 'tabcat' and out['kind'] == 'data' and out['version'] == 1 and 'exportedAt' in out and dl.value.suggested_filename.startswith('tabcat-'), f'a data file as 1.x wrote it ({dl.value.suggested_filename})')
    now = doc(d)['workspaces']
    check(counts(out['workspaces']) == counts(now[1:]) and [w['name'] for w in out['workspaces']] == ['Research', 'Trip', 'Research'], f'what was ticked, all of it ({counts(out["workspaces"])})')
    d.set_input_files('#import-file', write('round.json', out))
    until(lambda: d.locator('#picker').is_visible()); d.click('#picker-ok')
    got = until(lambda: (lambda ws: ws if len(ws) == 7 else None)(doc(d)['workspaces']))
    check(got and counts(got[4:]) == counts(out['workspaces']), 'exported and imported again: the same counts')

    # settings: out, and a 1.x file in
    settings(d)
    with d.expect_download() as dl:
        d.click('#btn-export-settings')
    s = json.loads(open(dl.value.path()).read())
    check(s['kind'] == 'settings' and set(s['settings']) == {'language', 'closeOnSave', 'groupTabs', 'theme', 'columns', 'fontScale'}, f'a settings file ({s["settings"]})')
    d.set_input_files('#import-settings-file', write('old-settings.json', OLD_SETTINGS))
    lk = until(lambda: (lambda l: l if l['theme'] == 'dark' else None)(doc(d)['look']))
    check(lk and lk['language'] == 'ko' and lk['columns'] == 4 and lk['closeOnSave'] is False, f"a 1.x settings file: what 2.0 has taken {lk}")
    check(until(lambda: d.evaluate('document.documentElement.dataset.theme') == 'dark' and d.inner_text('#btn-help') == '도움말'), 'and shown')
    d.set_input_files('#import-settings-file', write('s2.json', s))
    check(until(lambda: doc(d)['look']['theme'] == s['settings']['theme'] and doc(d)['look']['language'] == s['settings']['language']), 'its own file back in')

    # the wrong file
    d.set_input_files('#import-file', write('s3.json', s))
    check(until(lambda: d.locator('[data-sonner-toast]:has-text("settings file")').count() >= 1), 'a settings file as data: refused, saying why')
    bad = os.path.join(tmp, 'bad.json'); open(bad, 'w').write('{nope')
    d.set_input_files('#import-settings-file', bad)
    check(until(lambda: d.locator('[data-sonner-toast]:has-text("not a JSON file")').count() >= 1), 'not JSON: refused')
    check(not d.errors, f'no page errors {d.errors}')
done()
