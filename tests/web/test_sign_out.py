"""Signed out, the account's data leaves this browser (36_sign_out_clears.md): disconnected through the hub, the doc is the starter
one and IndexedDB holds none of the account's workspaces (no space, no share data, undo gone). A change made offline before signing out
is kept for that account only: signed in as another, it isn't sent there; signed in again as the same, it is. A change made signed out
is this browser's own: the next sign-in asks about it. The hub not reached is not a sign-out: nothing cleared. A dashboard opened after
the hub let go (elsewhere) clears before it shows anything of the account's."""
import json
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
wsids = lambda d: [w['id'] for w in doc(d)['workspaces']]
server_ids = lambda c: [w['id'] for w in server_doc(c)['workspaces']]
ALL = """new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const s = r.result.transaction('kv').objectStore('kv'), out = {}
  const k = s.getAllKeys(), v = s.getAll(); v.onsuccess = () => { k.result.forEach((key, i) => { out[String(key)] = v.result[i] }); ok(out) } } })"""
idb_all = lambda d: d.evaluate(ALL)
starter = lambda d: len(doc(d)['workspaces']) == 1 and 'https://www.google.com/' in json.dumps(doc(d))


def disconnect(d):
    d.click('#btn-account')
    until(lambda: d.locator('#account-disconnect').is_visible(), 10)
    # (pressed by the page: with only the sending refused, the dialog's warning comes and goes, and the button with it never stands still)
    d.evaluate("document.querySelector('#account-disconnect').click()")
    until(lambda: d.locator('#confirm-ok').is_visible(), 5)
    d.click('#confirm-ok')
    check(until(lambda: d.get_attribute('#btn-account', 'data-connected') is None, 15), 'disconnected through the hub')
    d.keyboard.press('Escape')
    until(lambda: d.locator('[role=dialog]').count() == 0, 3)


def connect_as(d, username):
    """Connecting with the server already signed in: its connect page asks as whom; the account, signed in there"""
    d.click('#btn-account')
    d.click('#account-connect')
    d.wait_for_url(lambda u: u.startswith(f'{HUB}/connect/'))
    d.wait_for_load_state('load')
    d.fill('#server', SRV)
    d.click('button')
    d.wait_for_url(lambda u: u.startswith(f'{SRV}/connect?') or u.startswith(f'{SRV}/login'))
    if d.url.startswith(f'{SRV}/connect?'):
        d.wait_for_selector('#go, .pick-add', state='visible')
        if d.locator('.as-other').is_visible():
            d.click('.as-other')
        d.click('.pick-add')
        d.wait_for_url(lambda u: u.startswith(f'{SRV}/login'))
    d.wait_for_selector('#username', state='visible')
    d.fill('#username', username); d.fill('#password', PASSWORD); d.keyboard.press('Enter')
    d.wait_for_url(lambda u: u.startswith(f'{SRV}/connect?'))
    d.wait_for_selector('#go', state='visible')
    d.click('#go')
    d.wait_for_url(lambda u: u.startswith(URL), timeout=15000)
    d.wait_for_selector('[data-ready]', timeout=30000)


def no_sends(route):
    if route.request.method == 'POST': route.abort()
    else: route.continue_()


try:
    with sync_playwright() as p:
        ctx, sw, _ = launch(p, dashboard=False)
        use_hub(ctx)
        ctx.add_init_script("""new MutationObserver(() => { if (document.querySelector('#board a[href="https://www.google.com/"]')) window.__starterShown = true })
          .observe(document, { childList: true, subtree: true })""")
        ctx.add_init_script("""window.__drawn = new Set(); new MutationObserver(() => { for (const e of document.querySelectorAll('#ws-list .ws-item .name, #ws-head h1')) window.__drawn.add(e.textContent) })
          .observe(document, { childList: true, subtree: true, characterData: true })""")
        d = dashboard(ctx, sw, [])
        check(until(lambda: d.locator('#btn-account').count() == 1, 15), 'the hub there')
        connect(d, sw, 'boss')
        check(until(lambda: wsnames(d) == ['BossHome'] and sync_status(d) == 'synced', 20), f"boss's data here ({wsnames(d)})")

        # ---------- a change made offline (its sending refused), then signed out ----------
        ctx.route(f'{SRV}/api/tabcat/sync/ops*', no_sends)
        d.click('.ws-add')
        check(until(lambda: len(wsids(d)) == 2, 5), 'a workspace added')
        offline = next(i for i in wsids(d) if i != BOSS[0]['id'])
        check(until(lambda: len((idb_all(d).get('sync:kept') or {}).get('pending') or []) >= 1, 10), 'not sent: kept, waiting')
        boss_account = idb_all(d)['sync:kept']['account']
        disconnect(d)
        ctx.unroute(f'{SRV}/api/tabcat/sync/ops*', no_sends)
        check(until(lambda: starter(d), 10), f'signed out: the starter doc in its place ({wsnames(d)})')
        all_ = idb_all(d)
        text = json.dumps({k: v for k, v in all_.items() if k != 'sync:kept'})
        check('BossHome' not in text and offline not in text, f'IndexedDB holds none of the account\'s workspaces ({sorted(all_)})')
        check(not any(k.startswith('space:') or k.startswith('share:') or k == 'shares:list' for k in all_), f'no space, no share data ({sorted(all_)})')
        k = all_.get('sync:kept') or {}
        check(k.get('account') == '' and len((k.get('held') or {}).get(boss_account) or []) >= 1 and not k.get('pending'), f"the unsent change kept for boss only ({k.get('account')!r}, {list((k.get('held') or {}))})")
        check('page?b1' not in json.dumps(k), "and none of his data beside it (only the change, naming where it goes)")
        check(d.evaluate('localStorage.getItem("tabcat:docUser")') is None, 'the data here no account\'s')
        check(d.evaluate('document.querySelector("#btn-undo")?.disabled !== false'), 'undo starts over')

        # ---------- a change made signed out: asked about at the next sign-in; as another account, boss's change not sent there ----------
        d.click('.ws-add')
        check(until(lambda: len(wsids(d)) == 2, 5), 'a change made signed out')
        connect_as(d, 'ann')
        check(until(lambda: d.locator('#first-connect').is_visible(), 15), 'signed in as ann: asked about what was made signed out')
        d.click('#first-connect label:has(input[value="keep"])')
        d.click('#choice-ok')
        check(until(lambda: wsnames(d) == ['AnnHome'] and sync_status(d) == 'synced', 20), f"ann's data ({wsnames(d)})")
        d.wait_for_timeout(1500)
        check(offline not in server_ids(ann) and 'BossHome' not in [w['name'] for w in server_doc(ann)['workspaces']], f"boss's unsent change never went to ann ({server_ids(ann)})")
        check(offline not in server_ids(boss), 'nor to boss yet')
        k = idb_all(d).get('sync:kept') or {}
        check(len((k.get('held') or {}).get(boss_account) or []) >= 1, 'still kept for boss')

        disconnect(d)
        check(until(lambda: starter(d), 10), f"signed out again: ann's data gone too ({wsnames(d)})")

        # ---------- boss again: the change kept for him sent ----------
        connect_as(d, 'boss')
        check(d.locator('#first-connect').count() == 0, 'not asked: nothing made here since')
        check(until(lambda: offline in server_ids(boss), 20), f'signed in again as boss: the change made offline is on the server ({server_ids(boss)})')
        check(until(lambda: wsids(d) == server_ids(boss) and 'BossHome' in wsnames(d), 10), f'and here ({wsnames(d)})')
        check(d.evaluate('window.__starterShown') is None, "back from the hub: the starter (its google.com link) never shown before boss's data, not for a moment")
        check(until(lambda: not (idb_all(d).get('sync:kept') or {}).get('held'), 10), 'nothing held any more')

        # ---------- the hub not reached: not a sign-out, nothing cleared ----------
        ctx.route(f'{HUB}/**', lambda r: r.abort())
        d.reload()
        d.wait_for_selector('[data-ready]', timeout=30000)
        d.wait_for_timeout(4000)
        check('BossHome' in wsnames(d) and offline in wsids(d), f'the hub not reached: the data stays ({wsnames(d)})')
        check(d.evaluate('localStorage.getItem("tabcat:docUser")') is not None, 'still the account\'s')
        ctx.unroute(f'{HUB}/**')
        d.reload()
        check(until(lambda: d.get_attribute('#btn-account', 'data-connected') is not None and sync_status(d) == 'synced', 20), 'the hub back: connected, synced')

        # ---------- signed out elsewhere (the hub's own storage let go), the dashboard closed: opened again, cleared before shown ----------
        d.close()
        h = ctx.new_page()
        h.goto(f'{HUB}/')
        h.evaluate('localStorage.clear()')
        h.close()
        d = dashboard(ctx, None, [])
        check(until(lambda: starter(d), 10), f'opened signed out: the starter doc ({wsnames(d)})')
        drawn = d.evaluate('[...window.__drawn]')
        check('BossHome' not in drawn, f"boss's data never shown, not for a moment ({drawn})")
        check('BossHome' not in json.dumps(idb_all(d)), 'and gone from IndexedDB')
        check(not d.errors, f'no page errors ({d.errors})')
        ctx.close()
finally:
    srv.stop()
done()
