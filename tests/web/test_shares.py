"""Shared workspaces and the Mailbox (1.x's test_shares, test_mailbox), with two accounts on the test server, each in a browser of its own.
boss shares a workspace with ann (Share… in its menu, by username, as an editor); the invite is in ann's Mailbox (the badge counts it);
she accepts, and the workspace comes into her sidebar, apart, with its content. Edits go both ways, live. The server keeps only a stub
for it in boss's own data. Made a viewer, ann's board has no editing tools and her changes are refused. She leaves (boss is told by mail);
an invite declined (boss told); the owner removes everyone (ann told); the owner deletes one for everyone (into his Recently deleted)."""
from server import *

WS_A = [W('Home', [C('General', [G('Inbox', [L('h1'), L('h2')], 0), G('Reading', [L('r1')], 1)])]), W('Spare', [C('S', [G('Sg', [L('s1')])])])]
WS_B = [W('Own', [C('Mine', [G('Mg', [L('m1')])])])]  # (ann's browser opened without the extension: the starter doc, hers)
SHOTS = pathlib.Path('/tmp/claude-1000/s/365343611059/scratchpad/share')
SHOTS.mkdir(parents=True, exist_ok=True)

srv = Server().start()
boss = srv.user('boss')
ann = srv.user('ann')
ann_id = ann.get('/api/core/me').json()['id']
serve(site='web')
serve_hub()
wsnames = lambda d: [w['name'] for w in doc(d)['workspaces'] if not w.get('stub')]
side = lambda d: [x.strip() for x in d.locator('#ws-list :is(.ws-item:not(.ws-trash), .ws-split)').all_inner_texts()]
mail_rows = lambda d: d.locator('#mail-list .mail-row:not([data-leaving])').all_inner_texts()
badge = lambda d: (d.get_attribute('#btn-mail .mail-badge', 'data-n') or '' if d.locator('#btn-mail .mail-badge').count() else '')
people = lambda d: d.evaluate("(() => { const b = document.querySelector('#ws-head .ws-share'); return b ? b.innerText.trim().split('\\n')[0] : '' })()")


def ws_of(d, name):
    return next((w for w in doc(d)['workspaces'] if w['name'] == name and not w.get('stub')), None)


def menu(d, name, item):
    d.click(f'#ws-list .ws-item:has-text("{name}")', button='right')
    d.get_by_role('menuitem', name=item).click()


def share_with(d, ws, username):
    menu(d, ws, 'Share…')
    check(until(lambda: d.locator('#share').is_visible(), 5), f'the Share dialog for {ws}')
    # (the dialog's height, frame by frame, while the search list comes and goes and the row comes in: it glides, never jumps)
    d.evaluate("""() => { const box = document.querySelector('#share'); window.heights = []; const t0 = performance.now()
      const look = () => { window.heights.push(box.getBoundingClientRect().height); if (performance.now() - t0 < 4000) requestAnimationFrame(look) }; look() }""")
    d.fill('#share-user', username)
    d.keyboard.press('Escape') if d.locator('#share-found').is_visible() else None
    d.click('#share-go')
    check(until(lambda: d.locator('#share-list .share-row.pending').count() == 1, 10), f'{username} invited: a pending row')
    d.wait_for_timeout(600)
    hs = d.evaluate('window.heights')
    jump = max((abs(b - a) for a, b in zip(hs, hs[1:])), default=0)
    check(jump < 24 and max(hs) - min(hs) > 20, f'the dialog changes size smoothly (largest step {jump:.1f}px of {max(hs) - min(hs):.0f}px: {[round(h) for i, h in enumerate(hs) if i == 0 or abs(h - hs[i - 1]) >= 1]})')


def close_dialog(d):
    d.keyboard.press('Escape')
    until(lambda: d.locator('[role=dialog]').count() == 0, 3)


try:
    with sync_playwright() as p:
        ctx_a, sw_a, _ = launch(p, dashboard=False, bars=True)  # (the browser's own scrollbars drawn: none should show)
        use_hub(ctx_a)
        A = dashboard(ctx_a, sw_a, WS_A)
        connect(A, sw_a, 'boss')
        check(until(lambda: sync_status(A) == 'synced', 20), 'boss: synced')
        ctx_b, sw_b, _ = launch(p, dashboard=False, bars=True)
        use_hub(ctx_b)
        B = dashboard(ctx_b, None, WS_B)
        connect(B, sw_b, 'ann')
        check(until(lambda: sync_status(B) == 'synced', 20), 'ann: synced')
        check(until(lambda: A.locator('#btn-mail').is_visible() and B.locator('#btn-mail').is_visible(), 10), 'connected: the Mailbox button')
        check(A.evaluate("document.querySelector('#btn-mail').nextElementSibling.id") == 'btn-account', "in every app's foot, right above Account")
        check(badge(B) == '', 'nothing to answer: no badge')

        # ---------- boss shares Home with ann ----------
        share_with(A, 'Home', 'ann')
        A.wait_for_timeout(400)
        A.screenshot(path=str(SHOTS / 'share-dialog.png'))
        # on a phone: the role menus narrower, the name field keeping the room, no label cut off
        size = A.viewport_size
        A.set_viewport_size({'width': 390, 'height': 844}); A.wait_for_timeout(400)
        pick = A.locator('#share-role .share-select')
        cut = "el => [...el.querySelectorAll('span')].some(s => s.scrollWidth > s.clientWidth + 1)"
        check(pick.bounding_box()['width'] <= 90 and A.locator('#share-user').bounding_box()['width'] >= 120,
              f"phone: the role menu narrow ({pick.bounding_box()['width']:.0f}px), the name field {A.locator('#share-user').bounding_box()['width']:.0f}px")
        check(not pick.evaluate(cut), 'phone: the role name whole')
        A.screenshot(path=str(SHOTS / 'share-dialog-phone.png'))
        A.set_viewport_size(size)
        # tabcat's own scrolling: the dialog scrolls with give and no bar, its lists with the slim bar; never the browser's
        check(A.locator('#share .dlg-scroll [data-scroll-thumb]').count() >= 1 and A.locator('#share .share-list-scroll > [data-scroll-thumb]').count() == 1,
              "the Share dialog and its list: tabcat's scrolling (corecat's ScrollArea)")
        check(native_bars(A, '#share') == [], f"no browser scrollbar in it ({native_bars(A, '#share')})")
        # closing it: no scrollbar shows for a moment anywhere (as 1.x's dialogs: they scroll with no bar)
        watch_bars(A)
        close_dialog(A)
        A.wait_for_timeout(1000)
        check(not bars_seen(A), f'closing the Share dialog: no scrollbar for a moment ({bars_seen(A)})')
        check(native_bars(A) == [], f'nor anywhere on the page ({native_bars(A)})')
        home = ws_of(A, 'Home')
        check(bool(home and home.get('share')), f"Home is a shared workspace now ({home and home.get('share')})")
        sid = home['share']
        stub = until(lambda: next((w for w in server_doc(boss)['workspaces'] if w['id'] == home['id'] and w.get('share') == sid and not w.get('categories')), None), 10)
        check(bool(stub), "the server keeps only a stub for it in boss's own data")
        check(until(lambda: A.locator('#ws-head .ws-share').is_visible() and people(A) == '2'
                    if A.locator('#ws-head h1').inner_text() == 'Home' else (A.click('#ws-list .ws-item:has-text("Home")') or False), 10),
              'the heading: the people button, 2 (boss and the invite)')

        # ---------- ann's Mailbox: the invite; accepted ----------
        check(until(lambda: badge(B) == '1', 10), f'ann: the badge counts the invite ({badge(B)!r})')
        B.click('#btn-mail')
        check(until(lambda: len(mail_rows(B)) == 1, 10), 'the Mailbox: one row')
        check('boss shared the workspace' in mail_rows(B)[0] and 'Home' in mail_rows(B)[0], f'"boss shared the workspace Home" ({mail_rows(B)})')
        B.screenshot(path=str(SHOTS / 'mailbox.png'))
        B.locator('#mail-list .mail-row').get_by_role('button', name='Accept').click()
        check(until(lambda: B.locator('#mail-list .mail-answer').count() == 1 and 'Accepted' in B.inner_text('#mail-list .mail-answer'), 10), 'accepted: said in its place')
        check(B.locator('#mail .mail-scroll > [data-scroll-thumb]').count() == 1 and native_bars(B, '#mail') == [],
              f"the Mailbox's list: tabcat's scrolling, no browser scrollbar ({native_bars(B, '#mail')})")
        watch_bars(B)
        close_dialog(B)
        B.wait_for_timeout(1000)
        check(not bars_seen(B), f'closing the Mailbox: no scrollbar for a moment ({bars_seen(B)})')
        check(until(lambda: 'Home' in wsnames(B), 20), f"Home comes into ann's data ({wsnames(B)})")
        check(until(lambda: B.locator('#ws-list .ws-split').count() == 1, 10), 'the sidebar: shared with her, apart below a line')
        check(until(lambda: side(B)[-1].startswith('Home'), 5), f'Home after the line ({side(B)})')
        h = ws_of(B, 'Home')
        check(h and [g['name'] for g in h['categories'][0]['groups']] == ['Inbox', 'Reading'], 'with its content')
        B.click('#ws-list .ws-item:has-text("Home")')
        check(until(lambda: B.locator('#board .group').count() == 2, 10), 'its board')
        check(until(lambda: B.locator('#ws-head .ws-readonly').count() == 1 and 'Editor' in B.inner_text('#ws-head .ws-readonly'), 10), 'the chip: Editor')
        B.screenshot(path=str(SHOTS / 'shared-editor.png'))
        check(until(lambda: badge(A) == '1', 10), f"boss's badge: ann's answer ({badge(A)!r})")

        # ---------- edits both ways, live ----------
        t0 = time.time()
        B.click('#cat-bar .cat-add')
        check(until(lambda: len(ws_of(A, 'Home')['categories']) == 2, 10), "ann adds a category: in boss's Home")
        check(time.time() - t0 < 8, f'at once ({time.time() - t0:.1f}s)')
        A.click('#ws-list .ws-item:has-text("Home")')
        A.click('#board .group:has-text("Reading") .group-head', button='right')
        A.get_by_role('menuitem', name='Delete').click()
        if until(lambda: A.locator('#confirm-ok').is_visible(), 2):
            A.click('#confirm-ok')
        check(until(lambda: [g['name'] for g in ws_of(B, 'Home')['categories'][0]['groups']] == ['Inbox'], 10), "boss deletes a group: gone from ann's Home")
        check(until(lambda: any((e.get('node') or {}).get('name') == 'Reading' for e in doc(A)['trash']), 5), "into boss's Recently deleted")
        check(not any((e.get('node') or {}).get('name') == 'Reading' for e in doc(B)['trash']), "not into ann's")
        check(wsnames(B)[0] != 'Home' and wsnames(B)[0] not in wsnames(A), f"ann's own workspace stays hers ({wsnames(B)} / {wsnames(A)})")

        # ---------- a viewer: no editing ----------
        boss.put(f'/api/tabcat/shares/{sid}/members/{ann_id}', json={'role': 'viewer'}).raise_for_status()
        check(until(lambda: 'View only' in (B.inner_text('#ws-head .ws-readonly') if B.locator('#ws-head .ws-readonly').count() else ''), 10), 'made a viewer: "View only"')
        check(until(lambda: 'viewing' in (B.get_attribute('#app', 'class') or ''), 5) and not B.locator('#cat-bar .cat-add').is_visible(), "her board: no editing tools")
        B.click('.cat-tab:has-text("General")')
        B.click('#board .group:has-text("Inbox") .group-head', button='right')
        items = B.get_by_role('menuitem').all_inner_texts()
        check(not any('Delete' in x or 'Edit' in x for x in items), f'a card\'s menu: nothing that changes it ({items})')
        B.keyboard.press('Escape')
        B.wait_for_timeout(800)
        B.click('#ws-list .ws-item:has-text("Home")', button='right')
        items = B.get_by_role('menuitem').all_inner_texts()
        check(any('Leave' in x for x in items) and not any(x.startswith('Edit') for x in items), f'the workspace\'s menu: Leave, no Edit ({items})')
        B.keyboard.press('Escape')
        B.wait_for_timeout(800)  # (a menu closed: corecat's swallow takes the next press a moment)
        B.screenshot(path=str(SHOTS / 'shared-viewer.png'))

        # ---------- ann leaves; boss is told ----------
        B.click('#ws-list .ws-item:has-text("Home")', button='right')
        B.get_by_role('menuitem', name='Leave').click()
        ok = until(lambda: B.locator('#confirm-ok').is_visible() and 'invited again' in B.inner_text('#confirm'), 5)
        check(ok, f"asked first ({B.inner_text('#confirm') if B.locator('#confirm').count() else ''!r})")
        B.click('#confirm-ok')
        check(until(lambda: 'Home' not in wsnames(B), 10) and B.locator('#ws-list .ws-split').count() == 0, f'left: gone from her board ({wsnames(B)})')
        check(until(lambda: people(A) in ('1', ''), 10), "boss's heading: only him now")
        A.click('#btn-mail')
        check(until(lambda: any('ann left' in r for r in mail_rows(A)), 10), f"boss's Mailbox: ann left ({mail_rows(A)})")
        check(any('ann accepted your invite to' in r for r in mail_rows(A)), 'and her accepting')
        watch_bars(A)
        close_dialog(A)
        A.wait_for_timeout(1000)
        check(not bars_seen(A), f"closing boss's Mailbox (two rows): no scrollbar for a moment ({bars_seen(A)})")

        # ---------- an invite declined ----------
        share_with(A, 'Spare', 'ann')
        # closed by its button while the people found are shown (the field's blur shuts that list as it goes): no scrollbar either
        A.fill('#share-user', 'a')
        check(until(lambda: A.locator('#share-found').is_visible(), 5), 'the people found, under the field')
        check(A.locator('#share .share-found-scroll > [data-scroll-thumb]').count() == 1 and native_bars(A, '#share') == [],
              f"that list: tabcat's scrolling, no browser scrollbar ({native_bars(A, '#share')})")
        watch_bars(A)
        A.click('#share-close')
        until(lambda: A.locator('[role=dialog]').count() == 0, 3)
        A.wait_for_timeout(1000)
        check(not bars_seen(A), f'closing it with the people found shown: no scrollbar for a moment ({bars_seen(A)})')
        B.click('#btn-mail')
        check(until(lambda: len(B.locator('#mail-list .mail-row').get_by_role('button', name='Decline').all()) == 1, 10), "ann's Mailbox: the new invite")
        B.locator('#mail-list .mail-row').get_by_role('button', name='Decline').click()
        check(until(lambda: any('Declined' in r for r in mail_rows(B)), 10), 'declined: said in its place')
        close_dialog(B)
        B.wait_for_timeout(1500)
        check('Spare' not in wsnames(B), 'not in her data')
        A.click('#btn-mail')
        check(until(lambda: any('ann declined your invite to' in r and 'Spare' in r for r in mail_rows(A)), 10), 'boss told')
        close_dialog(A)

        # ---------- a browser with a shared workspace in twice (put in again before its mark came, before the fix): once again ----------
        shared = next(w for w in doc(A)['workspaces'] if w.get('share'))
        A.evaluate("""([id]) => new Promise((ok, no) => { const r = indexedDB.open('tabcat'); r.onerror = () => no(r.error); r.onsuccess = () => {
          const t = r.result.transaction('kv', 'readwrite'), kv = t.objectStore('kv'), q = kv.get('doc')
          q.onsuccess = () => { const d = q.result; const w = d.workspaces.find((x) => x.id === id); d.workspaces.push(structuredClone(w)); kv.put(d, 'doc') }
          t.oncomplete = () => { r.result.close(); ok() } } })""", [shared['id']])
        A.reload()
        ids = lambda: [w['id'] for w in doc(A)['workspaces']]
        check(until(lambda: ids().count(shared['id']) == 1, 15), f"loaded with it twice: kept once ({wsnames(A)})")
        check(until(lambda: A.locator('#ws-list .ws-item', has_text=shared['name']).count() == 1, 5), 'once in the list')
        A.wait_for_timeout(1500); A.reload()
        check(until(lambda: ids().count(shared['id']) == 1 and (ws_of(A, shared['name']) or {}).get('share') == shared['share'], 15),
              "and so after loading again: the repair wasn't sent as a deletion, the share still there")

        # ---------- the owner removes everyone (ann told), then deletes it for everyone ----------
        sid2 = ws_of(A, 'Spare')['share']
        boss.post(f'/api/tabcat/shares/{sid2}/invites', json={'username': 'ann', 'role': 'editor'}).raise_for_status()
        mid = next(m['id'] for m in ann.get('/api/tabcat/mail').json()['mail'] if m['kind'] == 'invite' and m['answer'] is None)
        ann.post(f'/api/tabcat/mail/{mid}/answer', json={'accept': True}).raise_for_status()
        check(until(lambda: 'Spare' in wsnames(B), 20), 'accepted elsewhere: Spare comes into ann\'s board')
        A.click('#ws-list .ws-item:has-text("Spare")')
        check(until(lambda: A.locator('#ws-head .ws-share').is_visible(), 10), 'the people button')
        A.click('#ws-head .ws-share')
        check(until(lambda: A.locator('#share-end').is_visible() and 'Remove everyone' in A.inner_text('#share-end'), 10), '"Remove everyone"')
        A.click('#share-end')
        check(until(lambda: A.locator('#confirm-ok').is_visible(), 5), 'removing everyone: asked first')
        A.click('#confirm-ok')
        check(until(lambda: 'Spare' not in wsnames(B), 15), f'ann let go: gone from her board ({wsnames(B)})')
        close_dialog(A)
        check(until(lambda: any(m['kind'] == 'removed' for m in ann.get('/api/tabcat/mail').json()['mail']), 5), 'and told by mail')
        check('Spare' in wsnames(A), "still boss's")
        menu(A, 'Spare', 'Delete')
        check(until(lambda: A.locator('#confirm-ok').is_visible(), 5), 'deleting it: asked')
        A.click('#confirm-ok')
        check(until(lambda: 'Spare' not in wsnames(A), 10), 'gone')
        e = next((e for e in doc(A)['trash'] if (e.get('node') or {}).get('name') == 'Spare'), None)
        check(bool(e) and not e['node'].get('share'), 'in Recently deleted, a workspace of his own')
        check(until(lambda: boss.get('/api/tabcat/sync/shares').json()['shares'] == [] or all(s['id'] != sid2 for s in boss.get('/api/tabcat/sync/shares').json()['shares']), 10), 'the share gone on the server')

        check(not A.errors and not B.errors, f'no page errors ({A.errors + B.errors})')
        ctx_a.close(); ctx_b.close()
finally:
    srv.stop()
done()
