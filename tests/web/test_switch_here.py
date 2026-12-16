"""The account switched from another tab while the dashboard stays open here (the page not loaded again): boss to ann, and back to boss.
Each time the other's data goes from here before the new one's comes, the two never mixed or sent to each other's server data, and nothing
else is shown on the way: not the starter board, not the other's. (On a page loaded again after a switch: test_accounts.)"""
from server import *

BOSS = [W('BossHome', [C('General', [G('Inbox', [L('b1')], 0)])])]
ANN = [W('AnnHome', [C('General', [G('Inbox', [L('a1')], 0)])])]
srv = Server().start()
boss = srv.user('boss'); seed(boss, BOSS)
ann = srv.user('ann'); seed(ann, ANN)
serve(site='web'); serve_hub()
names = lambda d: [w['name'] for w in doc(d)['workspaces']]
server_names = lambda c: [w['name'] for w in server_doc(c)['workspaces']]
WATCH = """() => { window.__seen = []
  const look = () => { const s = [...document.querySelectorAll('#ws-list .ws-item:not(.ws-trash) .name')].filter((e) => !e.closest('[data-leaving]')).map((e) => e.textContent).join(',') + '|' + (document.querySelector('#ws-head h1')?.textContent ?? '')
    if (window.__seen.at(-1) !== s) window.__seen.push(s); requestAnimationFrame(look) }; look() }"""


def switch(e, username):
    """In another tab: Switch account, then this one on the server's page (signed in there first, if it isn't)"""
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


try:
    with sync_playwright() as p:
        ctx, _, _ = launch(p, dashboard=False, extension=False)
        use_hub(ctx)
        d = dashboard(ctx, None, [])
        until(lambda: d.locator('#btn-account').count() == 1, 15)
        connect(d, None, 'boss')
        check(until(lambda: names(d) == ['BossHome'] and sync_status(d) == 'synced', 20), f'boss here ({names(d)})')
        e = ctx.new_page(); e.goto(URL); e.wait_for_selector('[data-ready]'); until(lambda: e.locator('#btn-account[data-connected]').count() == 1, 15)

        for who, mine, gone in (('ann', 'AnnHome', 'BossHome'), ('boss', 'BossHome', 'AnnHome'), ('ann', 'AnnHome', 'BossHome')):
            d.evaluate(WATCH)
            switch(e, who)
            check(until(lambda: names(d) == [mine] and d.inner_text('#ws-head h1') == mine, 20), f"{who}, switched elsewhere: {who}'s data here ({names(d)})")
            d.wait_for_timeout(1500)
            seen = d.evaluate('window.__seen')
            check(all(s in (f'{gone}|{gone}', f'{mine}|{mine}') for s in seen), f"nothing else shown on the way ({seen})")
            check(server_names(boss) == ['BossHome'] and server_names(ann) == ['AnnHome'], f"neither's server data has the other's ({server_names(boss)}, {server_names(ann)})")
            check(d.locator('#first-connect').count() == 0, 'and nothing asked')
        check(not d.errors, f'no page errors ({d.errors})')
        ctx.close()
finally:
    srv.stop()
done()
