"""The server, through the hub (D9): two browsers of one account kept the same. The first, with data of its own, connects to an account
with none: no question, its data goes up. The second, never used (the starter doc), connects: it takes the account's. A change in one
reaches the other (told on the bus); a change made while the server is down waits, kept, and goes once it's back. The account dialog
(who, which server, synced), and on a phone. (1.x's test_sync, test_sync_ui)"""
import json
import time
from server import *

WS = [W('Home', [C('General', [G('Inbox', [L('h1'), L('h2')], 0), G('Reading', [L('r1')], 1)])]), W('Spare', [C('S', [G('Sg', [L('s1')])])])]
SHOTS = pathlib.Path('/tmp/claude-1000/s/365343611059/scratchpad/d9')
SHOTS.mkdir(parents=True, exist_ok=True)

srv = Server().start()
boss = srv.user('boss')
serve(site='web')
serve_hub()
wsnames = lambda d: [w['name'] for w in doc(d)['workspaces']]
kept = lambda d: d.evaluate("""new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const q = r.result.transaction('kv').objectStore('kv').get('sync:kept'); q.onsuccess = () => ok(q.result ?? null) } })""")
try:
    with sync_playwright() as p:
        ctx_a, sw_a, _ = launch(p, dashboard=False)
        use_hub(ctx_a)
        A = dashboard(ctx_a, sw_a, WS)
        check(until(lambda: A.locator('#btn-account').count() == 1, 15), 'the hub there: the account button in the sidebar')
        check(A.get_attribute('#btn-account', 'data-connected') is None and A.inner_text('#btn-account').strip() == 'Account', 'not connected: "Account"')
        A.click('#btn-account')
        check(until(lambda: A.locator('#account-connect').is_visible()), 'its dialog offers to connect to a server')
        A.screenshot(path=str(SHOTS / 'account-not-connected.png'))
        # (38_pages_automatic_correction.md: corecat's, by itself) Connect goes to the hub's /connect: the loading circle over the whole page as it goes, on
        # the page being left; back again, gone
        A.evaluate("addEventListener('pagehide', () => localStorage.leftWith = JSON.stringify((l => l && [l.getBoundingClientRect().width, +getComputedStyle(l).zIndex])(document.querySelector('.corecat-loading-leaving'))))")
        A.route('**/connect/?*', lambda route: (time.sleep(.6), route.fulfill(status=200, content_type='text/html', body='<p>hub</p>')))  # (the next page a moment coming)
        A.click('#account-connect')
        A.wait_for_url('**/connect/?*', timeout=10000)
        A.unroute('**/connect/?*')
        A.go_back()
        check(until(lambda: A.locator('#btn-account').count() == 1, 15), 'back from the hub: the dashboard')
        left = A.evaluate("JSON.parse(localStorage.leftWith || 'null')")
        check(bool(left) and left[0] > 600 and left[1] > 1000, f'connect: the circle over the page as it went ({left})')
        check(until(lambda: A.locator('.corecat-loading-leaving').count() == 0, 3), 'and gone, back')
        if A.locator('#account-connect').is_visible(): A.keyboard.press('Escape')

        connect(A, sw_a, 'boss')
        check(until(lambda: sync_status(A) == 'synced', 20), f'connected: synced ({sync_status(A)})')
        check(A.locator('#first-connect').count() == 0, 'an account with nothing yet: no question')
        there = until(lambda: (lambda d: names(d) == ['Home', 'Spare'] and d)(server_doc(boss)), 10)
        check(bool(there) and counts(there).get('link') == 4, f"this browser's data went up, a whole copy ({there and counts(there)})")
        check(until(lambda: 'boss' in A.inner_text('#btn-account')), 'the account button says who')
        A.click('#btn-account')
        check(until(lambda: A.inner_text('#account-server') == f'127.0.0.1:{SERVER}'), 'the dialog: the server')
        check(until(lambda: A.get_attribute('#sync-status', 'data-status') == 'synced'), 'and synced')
        A.screenshot(path=str(SHOTS / 'account-connected.png'))
        # The server's account page opens in a new tab, and this dialog is gone at once as it goes (no close played on coming back)
        with ctx_a.expect_page() as theirs: A.click('.account-links a[href$="/account"]')
        gone = A.evaluate("[document.querySelectorAll('[role=dialog]').length, document.querySelectorAll('[data-slot=dialog-overlay]').length]")
        check(gone == [0, 0], f'your account opened: the dialog and its shade gone at once ({gone})')
        theirs.value.close()
        A.bring_to_front()

        # ---------- a second browser, never used: it takes the account's ----------
        ctx_b, sw_b, _ = launch(p, dashboard=False)
        use_hub(ctx_b)
        B = dashboard(ctx_b, None, WS)
        connect(B, sw_b, 'boss')
        check(until(lambda: wsnames(B) == ['Home', 'Spare'], 20), f"the other browser (the starter doc, untouched): the account's data in its place ({wsnames(B)})")
        check(B.locator('#first-connect').count() == 0, 'nothing to ask')
        check(until(lambda: sync_status(B) == 'synced', 10), 'synced')

        # ---------- a change in one, in the other at once; and back ----------
        t0 = time.time()
        A.click('.ws-add')
        check(until(lambda: len(wsnames(B)) == 3, 10), f'a workspace added in one browser: in the other ({wsnames(B)})')
        check(time.time() - t0 < 6, f'at once, told on the bus ({time.time() - t0:.1f}s)')
        B.click('.ws-item:has-text("Spare")', button='right')
        B.get_by_role('menuitem', name='Delete').click()
        if B.locator('#confirm-ok').count() or until(lambda: B.locator('#confirm-ok').is_visible(), 2):
            B.click('#confirm-ok')
        check(until(lambda: 'Spare' not in wsnames(A), 10), f'and back: a workspace deleted in the other ({wsnames(A)})')
        check(until(lambda: any((e.get('node') or {}).get('name') == 'Spare' for e in doc(A)['trash']), 5), 'into Recently deleted there too')

        # ---------- the server down: a change waits, kept; it goes once the server's back ----------
        srv.stop()
        A.click('.ws-add')
        check(until(lambda: sync_status(A) == 'offline', 20), f'the server down: offline ({sync_status(A)})')
        k = kept(A)
        check(k and len(k['pending']) >= 1 and k['account'], f"the change kept here, waiting ({k and len(k['pending'])})")
        A.click('#btn-account')
        check(until(lambda: A.get_attribute('#sync-status', 'data-status') == 'offline'), 'the dialog says so')
        A.screenshot(path=str(SHOTS / 'account-offline.png'))
        A.keyboard.press('Escape')
        srv.start()
        check(until(lambda: sync_status(A) == 'synced', 45), f'the server back: sent, synced ({sync_status(A)})')
        check(until(lambda: len(wsnames(B)) == 3 and wsnames(B) == wsnames(A), 20), f'and the other browser has it ({wsnames(B)} / {wsnames(A)})')
        check(len(kept(A)['pending']) == 0, 'nothing left waiting')

        # ---------- a phone: the account in the drawer ----------
        B.set_viewport_size({'width': 390, 'height': 844})
        B.click('[aria-label="Menu"]')
        B.click('#btn-account')
        check(until(lambda: B.locator('#account').is_visible() and B.get_attribute('#sync-status', 'data-status') == 'synced'), 'on a phone: the account dialog, synced')
        B.wait_for_timeout(500)
        B.screenshot(path=str(SHOTS / 'account-phone.png'))

        # ---------- the account: its picture corecat's (the account's colour, soft); disconnecting here, asked first ----------
        A.click('#btn-account')
        until(lambda: A.locator('#account').is_visible())
        pic = A.locator('#account .account-card .corecat-avatar')
        check(pic.count() == 1 and pic.get_attribute('data-color') is not None, f"the account's picture: corecat's, in its colour ({pic.get_attribute('data-color') if pic.count() else None})")
        check(A.locator('#account-switch').is_visible() and A.locator('#account-disconnect').is_visible(), 'Switch account and Disconnect, here')
        A.click('#account-disconnect')
        check(until(lambda: A.locator('#confirm-ok').is_visible() and 'Disconnect' in A.inner_text('#confirm'), 5), 'asked first')
        A.click('#confirm-ok')
        check(until(lambda: A.get_attribute('#btn-account', 'data-connected') is None, 15), 'disconnected here')
        A.reload()
        check(until(lambda: A.locator('#btn-account').count() == 1, 15) and A.get_attribute('#btn-account', 'data-connected') is None, 'and so when loaded again (the hub let go, for every app)')
        check(not A.errors and not B.errors, f'no page errors ({A.errors + B.errors})')
        ctx_a.close(); ctx_b.close()
finally:
    srv.stop()
done()
