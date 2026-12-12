"""A shared workspace whose share was replaced on the server while this browser wasn't looking (2026-12-12: the same workspace's
other share kept, the first deleted, the account's mark moved to it): loaded again, the workspace is shown, once, with its content,
from the share now listed; no "refused" notice."""
import json, secrets
from server import *

WS = [W('Home', [C('General', [G('Inbox', [L('h1'), L('h2')], 0)])]), W('Spare', [C('S', [G('Sg', [L('s1')])])])]
srv = Server().start()
boss = srv.user('boss')
ann = srv.user('ann')
serve(site='web')
serve_hub()
links = lambda d, name: [sum(len(g['items']) for c in w.get('categories', []) for g in c['groups']) for w in doc(d)['workspaces'] if w['name'] == name]

try:
    with sync_playwright() as p:
        ctx, sw, _ = launch(p, dashboard=False); use_hub(ctx)
        d = dashboard(ctx, sw, WS)
        connect(d, sw, 'boss')
        check(until(lambda: sync_status(d) == 'synced', 20), 'boss: synced')
        d.click('#ws-list .ws-item:has-text("Home")', button='right')
        d.get_by_role('menuitem', name='Share…').click()
        until(lambda: d.locator('#share').is_visible(), 5)
        d.fill('#share-user', 'ann'); d.keyboard.press('Escape') if d.locator('#share-found').is_visible() else None
        d.click('#share-go')
        until(lambda: d.locator('#share-list .share-row.pending').count() == 1, 10)
        d.keyboard.press('Escape')
        home = until(lambda: next((w for w in doc(d)['workspaces'] if w['name'] == 'Home' and w.get('share')), None), 10)
        first = home['share']
        d.wait_for_timeout(2000)
        url = d.url

        # another share of the same workspace made (as on 2026-12-12, from a copy in another account): this browser hears of it
        data = json.loads(json.dumps(home)); data.pop('share', None)
        second = ann.post('/api/tabcat/sync/shares', json={'root': home['id'], 'body': {'workspaces': [data], 'trash': [], 'look': {}}}).json()['id']
        check(second != first, f'the other share made, by ann ({first} → {second})')
        ann.post(f'/api/tabcat/shares/{second}/invites', json={'username': 'boss', 'role': 'editor'}).raise_for_status()
        mid = until(lambda: next((m['id'] for m in boss.get('/api/tabcat/mail').json()['mail'] if m['kind'] == 'invite' and m['answer'] is None and m.get('share') == second), None), 10)
        boss.post(f'/api/tabcat/mail/{mid}/answer', json={'accept': True}).raise_for_status()
        known = lambda: [r['id'] for r in (d.evaluate("""new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const q = r.result.transaction('kv').objectStore('kv').get('shares:list'); q.onsuccess = () => ok(q.result ?? null) } })""") or {}).get('refs', [])]
        d.reload()
        check(until(lambda: second in known(), 20), f'this browser knows both shares ({known()})')
        d.goto('about:blank')  # (this browser not looking)

        # on the server: the first deleted, the account's mark moved to the other
        boss.delete(f'/api/tabcat/sync/shares/{first}').raise_for_status()
        boss.post('/api/tabcat/sync/ops', json={'device': 'server-fix', 'ops': [{'id': 'fix-' + secrets.token_hex(4), 'body': {'v': 1, 'ops': [{'o': 'set', 'id': home['id'], 'f': {'share': second}}]}}]}).raise_for_status()

        d.goto(url)
        check(until(lambda: links(d, 'Home') == [2], 20), f'loaded again: Home, once, with its links ({links(d, "Home")})')
        check(until(lambda: next((w.get('share') for w in doc(d)['workspaces'] if w['name'] == 'Home'), None) == second, 10), 'from the share now listed')
        d.click('#ws-list .ws-item:has-text("Home")')
        check(until(lambda: d.locator('#board .link-row').count() == 2, 10), 'on its board')
        check(d.locator('[data-sonner-toast]', has_text='refused').count() == 0, 'no "refused" notice')
        check(not d.errors, f'no page errors {d.errors}')
finally:
    srv.stop()
done()
