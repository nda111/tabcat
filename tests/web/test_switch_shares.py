"""Switching account with a shared workspace: boss to ann and back to boss, the dashboard staying open here as another tab switches, this
tab switching by itself (its page loaded again), and one way each. Back as boss, his shared workspace is here whole, in its own place in
the list; a change to it that couldn't be sent before the switch is sent once, as his; and the server isn't asked on and on meanwhile.
ann is in the same share too (her own place for it), so what each keeps for it here must not go into the other's."""
import secrets
from server import *

BOSS = [W('First', [C('F', [G('Fg', [L('f1')])])]), W('Team', [C('T', [G('Tg', [L('t1'), L('t2')])])]), W('Last', [C('La', [G('Lg', [L('l1')])])])]
ANN = [W('AnnHome', [C('General', [G('Inbox', [L('a1')])])])]
srv = Server().start()
boss = srv.user('boss'); seed(boss, BOSS)
ann = srv.user('ann'); seed(ann, ANN)
cat = srv.user('cat'); seed(cat, [W('CatHome', [C('General', [G('Inbox', [L('c1')])])])])
serve(site='web'); serve_hub()
names = lambda d: [w['name'] for w in doc(d)['workspaces'] if not w.get('stub')]
team = lambda d: next((w for w in doc(d)['workspaces'] if w['name'] == 'Team' and not w.get('stub')), None)
links = lambda w: [i['name'] for c in (w or {}).get('categories', []) for g in c['groups'] for i in g['items']]


def switch(e, username):
    """Switch account in tab `e`, then this one on the server's page (signed in there first, if it isn't)"""
    e.click('#btn-account'); e.wait_for_selector('#account-switch', state='visible'); e.wait_for_timeout(400)
    e.click('#account-switch')
    e.wait_for_url(lambda u: u.startswith(SRV), timeout=15000)
    e.wait_for_selector('#choose:not([hidden]), #pick', timeout=15000); e.wait_for_timeout(500)
    here = e.locator('button:visible, a:visible').filter(has_text=username)
    if here.count():
        here.first.click()
    else:
        e.click('.pick-add')
        e.wait_for_url(lambda u: u.startswith(f'{SRV}/login')); e.wait_for_selector('#username', state='visible')
        e.fill('#username', username); e.fill('#password', PASSWORD); e.keyboard.press('Enter')
        e.wait_for_url(lambda u: u.startswith(f'{SRV}/connect?'))
    until(lambda: e.url.startswith(URL) or e.locator('#go').is_visible(), 10)
    if not e.url.startswith(URL):
        e.click('#go')
    e.wait_for_url(lambda u: u.startswith(URL), timeout=15000); e.wait_for_selector('[data-ready]', timeout=30000)


def rename(d, gid, name):
    d.bring_to_front()  # (behind another tab it's drawn about once a second)
    d.click('#ws-list .ws-item:has-text("Team")')
    d.wait_for_selector(f'.tc-group[data-id="{gid}"]')
    d.click(f'.tc-group[data-id="{gid}"] .group-head', button='right'); d.get_by_role('menuitem', name='Edit…').click()
    d.wait_for_selector('#editor'); d.fill('#editor input[name=name]', name); d.keyboard.press('Enter')
    until(lambda: d.locator('#editor').count() == 0)


try:
    with sync_playwright() as p:
        ctx, _, _ = launch(p, dashboard=False, extension=False)
        use_hub(ctx)
        d = dashboard(ctx, None, [])
        until(lambda: d.locator('#btn-account').count() == 1, 15)
        connect(d, None, 'boss')
        check(until(lambda: sync_status(d) == 'synced' and names(d) == ['First', 'Team', 'Last'], 20), f'boss here ({names(d)})')
        # boss shares Team, the one in the middle; ann is in it
        data = team(d)
        share = boss.post('/api/tabcat/sync/shares', json={'root': 'Team', 'body': {'workspaces': [data], 'trash': [], 'look': {}}}).json()['id']
        boss.post('/api/tabcat/sync/ops', json={'device': 'test', 'ops': [{'id': 'mark-' + secrets.token_hex(4), 'body': {'v': 1, 'ops': [{'o': 'set', 'id': 'Team', 'f': {'share': share}}]}}]}).raise_for_status()
        for who, c in (('ann', ann), ('cat', cat)):
            boss.post(f'/api/tabcat/shares/{share}/invites', json={'username': who, 'role': 'editor'}).raise_for_status()
            mid = until(lambda: next((m['id'] for m in c.get('/api/tabcat/mail').json()['mail'] if m['kind'] == 'invite' and m['answer'] is None), None), 10)
            c.post(f'/api/tabcat/mail/{mid}/answer', json={'accept': True}).raise_for_status()
        there = lambda: boss.get(f'/api/tabcat/sync/shares/{share}/state').json()
        sent = lambda name: [o for o in there()['ops'] if any((x.get('f') or {}).get('name') == name for x in o['body']['ops'])]
        check(until(lambda: (team(d) or {}).get('share') == share, 20), f'Team shared, in its place here ({names(d)})')
        e = ctx.new_page(); e.goto(URL); e.wait_for_selector('[data-ready]'); until(lambda: e.locator('#btn-account[data-connected]').count() == 1, 15)

        asked = []
        ctx.on('request', lambda r: asked.append(r.url) if '/api/tabcat/sync/shares' in r.url and r.method != 'OPTIONS' else None)
        stopped = []
        POSTS = '**/api/tabcat/sync/shares/*/ops*'
        def no(route):
            if route.request.method != 'POST': return route.fallback()
            stopped.append(1); route.fulfill(status=503, json={'detail': 'not now'}, headers={'Access-Control-Allow-Origin': HUB})
        how = {'here': ('switched in another tab', e), 'own': ('switched in this tab', d)}
        for n, (out, back, who) in enumerate((('here', 'here', 'ann'), ('own', 'own', 'ann'), ('here', 'own', 'ann'), ('own', 'here', 'ann'), ('here', 'here', 'cat'))):
            # (to cat, new to this browser: the server not answering the first time the data is asked for, the account's and the share's, each way)
            fail, home, other = who == 'cat', 'CatHome' if who == 'cat' else 'AnnHome', cat if who == 'cat' else ann
            tag = f' [away: {how[out][0]}; back: {how[back][0]}' + ('; the first answers lost]' if fail else ']')
            mine = f'Unsent{n}'
            if n: d.wait_for_timeout(35_000)  # (the server's limit, 240 questions a minute: so many switches at once would reach it)
            ctx.route(POSTS, no); stopped.clear()
            rename(d, 'Tg', mine)
            check(until(lambda: team(d)['categories'][0]['groups'][0]['name'] == mine and stopped, 10) and not sent(mine), f"a change of boss's to Team that can't be sent{tag}")
            asked.clear(); t0 = time.time()
            lost = []
            def lose(route):
                u = route.request.url.split('?')[0]
                if route.request.method != 'GET' or u in lost: return route.fallback()
                lost.append(u); route.abort()
            if fail: ctx.route('**/api/tabcat/sync/**', lose)
            switch(how[out][1], who)
            check(until(lambda: names(d) == [home, 'Team'] and links(team(d)) == ['t1', 't2'], 60 if fail else 20, every=.5), f"{who}'s here, Team with them ({names(d)}){tag}")
            ctx.unroute(POSTS, no)  # (sending works again, as ann)
            d.wait_for_timeout(4000)
            check(not sent(mine), f"boss's change not sent as {who}{tag}")
            check(team(d)['categories'][0]['groups'][0]['name'] != mine, f'nor shown to her{tag}')
            if fail: check(len(lost) >= 2, f'answers lost: {[u.split("/sync")[1] for u in lost]}'); lost.clear()
            switch(how[back][1], 'boss')
            check(until(lambda: names(d) == ['First', 'Team', 'Last'], 60 if fail else 20, every=.5), f"boss's back, Team in its place ({names(d)}){tag}")
            ok = until(lambda: links(team(d)) == ['t1', 't2'] and team(d)['categories'][0]['groups'][0]['name'] == mine and not d.wait_for_timeout(700) and len(sent(mine)) == 1, 40 if fail else 20)
            # (the page asked first each time: while only the server is, Playwright lets nothing of the page's through)
            check(ok, f'Team whole, the change here and sent ({links(team(d))}, {len(sent(mine))} sent){tag}')
            d.wait_for_timeout(2500)
            check(len(sent(mine)) == 1 and names(d) == ['First', 'Team', 'Last'], f'once, and still so after a while ({len(sent(mine))}){tag}')
            if fail: ctx.unroute('**/api/tabcat/sync/**', lose)
            check(len(asked) < 60, f"the shares' part of the server asked {len(asked)} times in {time.time() - t0:.0f} s{tag}")
            check([w['id'] for w in server_doc(boss)['workspaces']] == ['First', 'Team', 'Last'], f"boss's list on the server as it was{tag}")
            check([w['id'] for w in server_doc(other)['workspaces']] == [home, 'Team'], f"{who}'s too{tag}")
        d.wait_for_timeout(35_000)
        # sending fails as if the server weren't reached, reading works: tried again a while on, not on and on
        tried = []
        ctx.route(POSTS, lambda r: (tried.append(1), r.abort()) if r.request.method == 'POST' else r.fallback())
        rename(d, 'Tg', 'Cut off'); until(lambda: doc(d) and tried, 5); asked.clear(); tried.clear()
        d.wait_for_timeout(5000)
        check(len(asked) < 10, f'a change that cannot reach the server: {len(tried)} more tries, {len(asked)} questions in 5 s')
        check(not d.errors, f'no page errors ({d.errors})')
        ctx.close()
finally:
    srv.stop()
done()
