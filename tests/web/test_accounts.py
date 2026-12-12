"""Each account's own data in this browser, as 1.x kept it (a space each): connected as one account, then (disconnected) as another,
the first one's data is put away and the other's comes, never mixed: the second account's server data doesn't get the first's; back to
the first account, its data is here again. (1.x's test_accounts_switch.py)"""
from server import *

BOSS = [W('BossHome', [C('General', [G('Inbox', [L('b1')], 0)])])]
ANN = [W('AnnHome', [C('General', [G('Inbox', [L('a1')], 0)])])]

srv = Server().start()
boss = srv.user('boss')
ann = srv.user('ann')
seed(boss, BOSS)
seed(ann, ANN)
serve(site='web')
serve_hub()
wsnames = lambda d: [w['name'] for w in doc(d)['workspaces']]
server_names = lambda c: [w['name'] for w in server_doc(c)['workspaces']]


def disconnect(d):
    d.click('#btn-account')
    until(lambda: d.locator('#account-disconnect').is_visible(), 10)
    d.click('#account-disconnect')
    until(lambda: d.locator('#confirm-ok').is_visible(), 5)
    d.click('#confirm-ok')
    check(until(lambda: d.get_attribute('#btn-account', 'data-connected') is None, 15), 'disconnected')
    d.keyboard.press('Escape')
    until(lambda: d.locator('[role=dialog]').count() == 0, 3)


def connect_another(d, username):
    """Connecting with the server already signed in (as boss): its connect page asks as whom; another account, added there"""
    d.click('#btn-account')
    d.click('#account-connect')
    d.wait_for_url(lambda u: u.startswith(f'{HUB}/connect/'))
    d.wait_for_load_state('load')
    d.fill('#server', SRV)
    d.click('button')
    d.wait_for_url(lambda u: u.startswith(f'{SRV}/connect?'))
    d.wait_for_selector('#go, .pick-add', state='visible')
    if d.locator('.as-other').is_visible():
        d.click('.as-other')
    d.click('.pick-add')
    d.wait_for_url(lambda u: u.startswith(f'{SRV}/login'))
    d.wait_for_selector('#username', state='visible')
    d.fill('#username', username); d.fill('#password', PASSWORD); d.keyboard.press('Enter')
    d.wait_for_url(lambda u: u.startswith(f'{SRV}/connect?'))
    d.wait_for_selector('#go', state='visible')
    check(username in d.inner_text('#as'), f'the connect page: as {username}')
    d.click('#go')
    d.wait_for_url(lambda u: u.startswith(URL), timeout=15000)
    d.wait_for_selector('[data-ready]', timeout=30000)


try:
    with sync_playwright() as p:
        ctx, sw, _ = launch(p, dashboard=False)
        use_hub(ctx)
        # (from each page's start: whether a workspace of boss's was ever drawn)
        ctx.add_init_script("""window.__drawn = new Set(); new MutationObserver(() => { for (const e of document.querySelectorAll('#ws-list .ws-item .name, #ws-head h1')) window.__drawn.add(e.textContent) })
          .observe(document, { childList: true, subtree: true, characterData: true })""")
        drawn = lambda: d.evaluate('[...window.__drawn]')
        d = dashboard(ctx, sw, [])
        check(until(lambda: d.locator('#btn-account').count() == 1, 15), 'the hub there')

        connect(d, sw, 'boss')
        check(until(lambda: wsnames(d) == ['BossHome'], 20), f"boss's data here ({wsnames(d)})")
        boss_here = wsnames(d)

        disconnect(d)
        connect_another(d, 'ann')
        check(until(lambda: wsnames(d) == ['AnnHome'], 20), f"connected as ann: ann's data, none of boss's ({wsnames(d)})")
        check('BossHome' not in drawn(), f"and boss's never shown on the way, not for a moment ({drawn()})")
        check(d.locator('#first-connect').count() == 0, 'not asked: what was here was boss\'s, put away as his')
        d.wait_for_timeout(1500)
        check(server_names(ann) == ['AnnHome'], f"and ann's server data has none of boss's ({server_names(ann)})")
        check(not d.evaluate('document.querySelector("#btn-undo")?.disabled === false'), 'undo starts over')

        disconnect(d)
        connect_another(d, 'boss')
        check(until(lambda: wsnames(d) == boss_here, 20), f"back to boss: his data here again ({wsnames(d)})")
        check('AnnHome' not in drawn(), f"and ann's never shown on the way ({drawn()})")
        check(server_names(boss) == boss_here, f"and on the server as it was ({server_names(boss)})")
        check(not d.errors, f'no page errors ({d.errors})')
        ctx.close()
finally:
    srv.stop()
done()
