"""The owner's own browsers and a shared workspace: the one that shared it, after loading again; another of the owner's browsers,
connected before it was shared (a phone, say); and one connected after. Each shows its content, from the share's data."""
from server import *

WS = [W('Home', [C('General', [G('Inbox', [L('h1'), L('h2')], 0), G('Reading', [L('r1')], 1)])], symbol='🧑\u200d💻'), W('Spare', [C('S', [G('Sg', [L('s1')])])], symbol='🏫')]
srv = Server().start()
boss = srv.user('boss')
ann = srv.user('ann')
serve(site='web')
serve_hub()
links = lambda d, name: sum(len(g['items']) for w in doc(d)['workspaces'] if w['name'] == name and not w.get('stub') for c in w.get('categories', []) for g in c['groups'])
shown = lambda d: d.locator('#board .link-row').count()

try:
    with sync_playwright() as p:
        ctx_a, sw_a, _ = launch(p, dashboard=False); use_hub(ctx_a)
        A = dashboard(ctx_a, sw_a, WS)
        connect(A, sw_a, 'boss')
        check(until(lambda: sync_status(A) == 'synced', 20), 'boss on A: synced')
        ctx_c, sw_c, _ = launch(p, dashboard=False); use_hub(ctx_c)
        C = dashboard(ctx_c, None, [])
        connect(C, sw_c, 'boss')
        check(until(lambda: links(C, 'Home') == 3, 20), f'boss on C (before sharing): Home with its links ({links(C, "Home")})')

        # A shares Home (inviting ann)
        A.click('#ws-list .ws-item:has-text("Home")', button='right')
        A.get_by_role('menuitem', name='Share…').click()
        until(lambda: A.locator('#share').is_visible(), 5)
        A.fill('#share-user', 'ann'); A.keyboard.press('Escape') if A.locator('#share-found').is_visible() else None
        A.click('#share-go')
        check(until(lambda: A.locator('#share-list .share-row.pending').count() == 1, 10), 'shared')
        A.keyboard.press('Escape')
        check(until(lambda: any(w.get('share') for w in doc(A)['workspaces']), 10), 'A: Home marked shared')
        check(until(lambda: links(A, 'Home') == 3, 10), f'A: its links still there ({links(A, "Home")})')

        check(until(lambda: any(w.get('share') for w in doc(C)['workspaces'] if w['name'] == 'Home'), 20), 'C: Home marked shared too')
        check(until(lambda: links(C, 'Home') == 3, 20), f"C (connected before): Home's links, from the share ({links(C, 'Home')})")
        C.click('#ws-list .ws-item:has-text("Home")')
        check(until(lambda: shown(C) == 3, 10), f'C: on its board ({shown(C)})')
        check([w['name'] for w in doc(C)['workspaces']].count('Home') == 1, 'C: once in the list')

        # the head the same height for a shared workspace as for one not shared: the board starting at the same place
        top = lambda d: [round(d.locator(sel).bounding_box()['y'] + d.locator(sel).bounding_box()['height'], 1) for sel in ('#ws-head h1', '#topbar', '#cat-bar')]
        C.click('#ws-list .ws-item:has-text("Spare")'); C.wait_for_timeout(600); spare = top(C)
        C.click('#ws-list .ws-item:has-text("Home")'); C.wait_for_timeout(600); home = top(C)
        check(spare == home, f'a shared workspace\'s head as tall as another\'s (Spare {spare}, Home {home})')
        C.set_viewport_size({'width': 390, 'height': 844}); C.wait_for_timeout(500)
        C.click('[aria-label="Menu"]'); C.click('[data-drawer] .ws-item:has-text("Spare")'); C.wait_for_timeout(700); spare = top(C)
        C.click('[aria-label="Menu"]'); C.click('[data-drawer] .ws-item:has-text("Home")'); C.wait_for_timeout(700); home = top(C)
        check(spare == home, f'and on a phone (Spare {spare}, Home {home})')
        C.set_viewport_size({'width': 1300, 'height': 800})
        A.reload()
        check(until(lambda: links(A, 'Home') == 3, 20), f'A, loaded again: Home with its links ({links(A, "Home")})')
        A.click('#ws-list .ws-item:has-text("Home")')
        check(until(lambda: shown(A) == 3, 10), f'A: on its board ({shown(A)})')

        ctx_d, sw_d, _ = launch(p, dashboard=False); use_hub(ctx_d)
        D = dashboard(ctx_d, None, [])
        connect(D, sw_d, 'boss')
        check(until(lambda: links(D, 'Home') == 3, 20), f'a new browser (after sharing): Home with its links ({links(D, "Home")})')
        check(not A.errors and not C.errors and not D.errors, f'no page errors ({A.errors + C.errors + D.errors})')
finally:
    srv.stop()
done()
