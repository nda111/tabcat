"""The site is 2.0 before the store's 2.0 extension reaches everyone: a browser still with the 1.x extension. The 2.0 dashboard takes
1.x's data from it, through the bridge 1.x puts in the dashboard's pages (getState, getSettings, getTrash): every workspace, category,
group, folder and link, Recently deleted and the settings, once; and a dialog in the middle says the extension is being updated (not
the "get it" card): once a day, until "Don't show this again".
A 1.x extension connected to a 1.x server gives nothing (its data is the server's): the starter board. (The real 1.x extension, from
1.x's last commit, dfac348, as installed by hand.)"""
import subprocess, tempfile, time
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'extension'))
from harness import *  # noqa: E402
import harness as H  # noqa: E402

DOC = """new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const q = r.result.transaction('kv').objectStore('kv').get('doc'); q.onsuccess = () => ok(q.result ?? null) } })"""
ROOT = pathlib.Path(__file__).resolve().parents[2]


def link(i): return {'id': f'l{i}', 'type': 'link', 'url': f'https://example.com/{i}', 'name': f'Link {i}', 'icon': '', 'description': '', 'createdAt': 1}
def folder(i, items): return {'id': f'f{i}', 'type': 'folder', 'name': f'Folder {i}', 'symbol': '', 'collapsed': False, 'items': items}
def group(i, items): return {'id': f'g{i}', 'type': 'group', 'name': f'Group {i}', 'symbol': '📚', 'color': 'teal', 'note': 'a note', 'collapsed': False, 'column': i % 3, 'items': items}


OLD = {'version': 1, 'workspaces': [
    {'id': 'w1', 'type': 'workspace', 'name': 'Home', 'symbol': '🏠', 'description': '', 'categories': [
        {'id': 'c1', 'type': 'category', 'name': 'Work', 'groups': [group(1, [link(1), link(2), folder(1, [link(3), folder(2, [link(4)])])]), group(2, [])]},
        {'id': 'c2', 'type': 'category', 'name': 'Reading', 'groups': [group(3, [link(5)])]}]},
    {'id': 'w2', 'type': 'workspace', 'name': 'Side', 'symbol': '', 'description': 'd', 'categories': [
        {'id': 'c3', 'type': 'category', 'name': 'Misc', 'groups': [group(4, [link(6), link(7), link(8)])]}]}]}
WANT = {'workspace': 2, 'category': 3, 'group': 4, 'folder': 2, 'link': 8}
TRASH = [{'id': 't1', 'node': link(99), 'parentId': 'g1', 'index': 0, 'trail': [], 'deletedAt': int(time.time() * 1000) - 86400000}]
SETTINGS = {'theme': 'dark', 'language': 'ko', 'columns': 4, 'closeOnSave': False}


def count(doc):
    c = {k: 0 for k in WANT}
    def rec(n):
        c[n['type']] += 1
        for k in ('categories', 'groups', 'items'):
            for x in n.get(k, []): rec(x)
    for w in doc['workspaces']: rec(w)
    return c


# 1.x's extension, as it was at its last commit
OLD_EXT = pathlib.Path(tempfile.mkdtemp())
subprocess.run(f'git -C {ROOT} archive dfac348 | tar -x -C {OLD_EXT}', shell=True, check=True)


def browser_with_1x(p, settings):
    ctx = p.chromium.launch_persistent_context(tempfile.mkdtemp(), headless=False, env=H._ENV, executable_path=str(H.CHROMES[-1]) if H.CHROMES else None,
        args=['--headless=new', f'--disable-extensions-except={OLD_EXT}', f'--load-extension={OLD_EXT}'])
    sw = ctx.service_workers[0] if ctx.service_workers else ctx.wait_for_event('serviceworker')
    check(sw.evaluate('chrome.runtime.getManifest().version').startswith('1.'), '1.x\'s extension, loaded')
    # (its data; and this page on this computer allowed, as the user would in 1.x's window: tabcat.ghyeok.com needs nothing)
    sw.evaluate('(o) => chrome.storage.local.set(o)', {'tabcat': OLD, 'tabcat:trash': TRASH, 'tabcat:settings': settings, 'tabcat:allowedOrigins': [URL.rstrip('/')]})
    for pg in ctx.pages: pg.close() if pg.url != 'about:blank' else None  # (1.x's welcome page, opened as it's installed)
    return ctx, sw


serve(site='web')
with sync_playwright() as p:
    ctx, sw = browser_with_1x(p, SETTINGS)
    d = ctx.new_page(); d.goto(URL); d.wait_for_selector('[data-ready]', timeout=15000)
    doc = until(lambda: d.evaluate(DOC))
    check(count(doc) == WANT, f'from 1.x\'s extension: every workspace, category, group, folder and link ({count(doc)})')
    check([e['id'] for e in doc['trash']] == ['t1'], 'Recently deleted')
    check(doc['look']['theme'] == 'dark' and doc['look']['language'] == 'ko' and doc['look']['columns'] == 4, f"the settings ({doc['look']})")
    check(until(lambda: d.locator('#ws-list').inner_text().count('Home') == 1), 'on the board')
    note = d.locator('#ext-updating')
    check(until(lambda: note.is_visible(), 6), 'a dialog: the extension is being updated')
    box = note.bounding_box(); vw = d.viewport_size
    check(abs(box['x'] + box['width'] / 2 - vw['width'] / 2) < 4 and abs(box['y'] + box['height'] / 2 - vw['height'] / 2) < 40, f'in the middle ({box})')
    check(d.locator('#no-ext').count() == 0 and d.locator('[role=dialog] a[href*="chromewebstore"]').count() == 0, 'not the "get it" card, no store button')
    check(d.evaluate("document.activeElement?.id") == 'ext-updating-ok', 'OK focused as it opens')
    d.keyboard.press('Enter')
    check(until(lambda: note.count() == 0, 3), 'Enter (OK): closed')
    d.reload(); d.wait_for_selector('[data-ready]', timeout=15000); d.wait_for_timeout(2500)
    check(note.count() == 0, 'not again the same day (reloaded)')
    d.close()  # (1.x's extension sends a second dashboard tab back to the first: one at a time)
    d = ctx.new_page(); d.goto(URL); d.wait_for_selector('[data-ready]', timeout=15000); d.wait_for_timeout(2500)
    check(d.locator('#ext-updating').count() == 0, 'nor in another tab the same day')
    # a day on (its last showing put back 25 hours)
    d.evaluate("localStorage.setItem('tabcat:updatingShown', String(Date.now() - 25 * 3600 * 1000))")
    d.reload(); d.wait_for_selector('[data-ready]', timeout=15000)
    note = d.locator('#ext-updating')
    check(until(lambda: note.is_visible(), 6), 'a day later: shown again')
    d.click('#ext-updating-never'); d.click('#ext-updating-ok')
    d.evaluate("localStorage.setItem('tabcat:updatingShown', String(Date.now() - 25 * 3600 * 1000))")
    d.reload(); d.wait_for_selector('[data-ready]', timeout=15000); d.wait_for_timeout(2500)
    check(note.count() == 0, "Don't show this again: not even a day later")
    # taken once: a change here stays, 1.x's not taken again
    d.evaluate("new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const s = r.result.transaction('kv').objectStore('kv'); const q = s.get('doc'); q.onsuccess = () => { const doc = q.result; doc.workspaces = doc.workspaces.slice(0, 1); s.transaction.db.transaction('kv', 'readwrite').objectStore('kv').put(doc, 'doc').onsuccess = ok } } })")
    d.reload(); d.wait_for_selector('[data-ready]', timeout=15000)
    check(until(lambda: len(d.evaluate(DOC)['workspaces']) == 1, 5), 'taken once: opened again, not taken over again')
    check(sw.evaluate("chrome.storage.local.get('tabcat').then((r) => r.tabcat.workspaces.length)") == 2, "1.x's copy left as it was")
    ctx.close()

    # connected to a 1.x server: 1.x's extension has nothing to give here (the server has it): the starter board
    ctx, sw = browser_with_1x(p, {**SETTINGS, 'server': 'https://old.example'})
    d = ctx.new_page(); d.goto(URL); d.wait_for_selector('[data-ready]', timeout=15000)
    d.wait_for_timeout(1500)
    doc = d.evaluate(DOC)
    check(len(doc['workspaces']) == 1 and 'Home' not in d.locator('#ws-list').inner_text(), f"connected to a 1.x server: nothing taken, the starter board ({[w['name'] for w in doc['workspaces']]})")
    ctx.close()
done()
