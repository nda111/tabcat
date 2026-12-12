"""The same workspace shared twice (2026-12-12: a copy of boss's data in ann's account, its ids the same; each shared it, boss took
ann's invite): boss's board keeps his own share where it is, once, and says why the other isn't shown; ann's is hers as before."""
from server import *

WS = [W('Home', [C('General', [G('Inbox', [L('h1'), L('h2')], 0)])]), W('Spare', [C('S', [G('Sg', [L('s1')])])])]
srv = Server().start()
boss = srv.user('boss')
ann = srv.user('ann')
seed(ann, WS)  # (ann's data: a copy of boss's, the same ids)
serve(site='web')
serve_hub()
names = lambda d: [w['name'] for w in doc(d)['workspaces'] if not w.get('stub')]


def share(d, ws, username):
    d.click(f'#ws-list .ws-item:has-text("{ws}")', button='right')
    d.get_by_role('menuitem', name='Share…').click()
    until(lambda: d.locator('#share').is_visible(), 5)
    d.fill('#share-user', username)
    d.keyboard.press('Escape') if d.locator('#share-found').is_visible() else None
    d.click('#share-go')
    check(until(lambda: d.locator('#share-list .share-row.pending').count() == 1, 10), f'{ws} shared with {username}')
    d.keyboard.press('Escape'); until(lambda: d.locator('[role=dialog]').count() == 0, 3)


try:
    with sync_playwright() as p:
        ctx_a, sw_a, _ = launch(p, dashboard=False); use_hub(ctx_a)
        A = dashboard(ctx_a, sw_a, WS)
        connect(A, sw_a, 'boss')
        check(until(lambda: sync_status(A) == 'synced', 20), 'boss: synced')
        ctx_b, sw_b, _ = launch(p, dashboard=False); use_hub(ctx_b)
        B = dashboard(ctx_b, None, [])
        connect(B, sw_b, 'ann')
        check(until(lambda: names(B) == ['Home', 'Spare'], 20), "ann: her data (a copy of boss's)")

        share(A, 'Home', 'ann')  # boss's share of Home (ann invited, not answering)
        mine = until(lambda: next((w['share'] for w in doc(A)['workspaces'] if w['name'] == 'Home' and w.get('share')), None), 10)
        check(bool(mine), "boss's Home: his share")
        share(B, 'Home', 'boss')  # ann's share of her copy, boss invited
        mid = until(lambda: next((m['id'] for m in boss.get('/api/tabcat/mail').json()['mail'] if m['kind'] == 'invite' and m['answer'] is None and m.get('share') != mine), None), 10)
        boss.post(f'/api/tabcat/mail/{mid}/answer', json={'accept': True}).raise_for_status()

        check(until(lambda: A.locator('[data-sonner-toast]', has_text='isn’t shown').count() == 1, 20), "boss told why ann's isn't shown")
        A.reload(); A.wait_for_timeout(4000)
        homes = [w for w in doc(A)['workspaces'] if w['name'] == 'Home']
        check(len(homes) == 1 and homes[0].get('share') == mine, f"boss: Home once, still his own share ({[(w.get('share'), w.get('stub')) for w in homes]})")
        check(sum(len(g['items']) for c in homes[0].get('categories', []) for g in c['groups']) == 2, 'with its links')
        check(A.locator('[data-sonner-toast]', has_text='isn’t shown').count() == 0, 'told once, not at each load')
        check(names(B) == ['Home', 'Spare'], f"ann's board as it was ({names(B)})")
        check(not A.errors and not B.errors, f'no page errors ({A.errors + B.errors})')
finally:
    srv.stop()
done()
