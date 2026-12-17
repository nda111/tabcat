"""The Trash (1.x's Recently deleted; D5's dialog; a row after the last workspace, as bibcat's): what's deleted from a menu is listed, newest first, with where it was and when; Restore puts it back
where it was (and is undone by Ctrl+Z, listed again); a link whose group is gone goes into the nearest of its ancestors still there;
each says how long it's kept still (30 days, 3, one, today; a phone: on the second line);
one deleted for good; all emptied (after asking); past 30 days, gone after a reload; on a phone. (1.x's test_trash.py)"""
from common import *

WS = [W('W', [C('C', [G('G1', [L('l1'), L('l2'), F('F', [L('f1')])], 0), G('G2', [L('l3')], 1)])])]
names = lambda d: d.locator('#trash-list .trash-row .trash-name').all_inner_texts()
items = lambda d, gid: [n['id'] for n in find(d, gid)['items']]


def delete(d, sel):
    d.locator(sel).first.click(button='right')
    d.get_by_role('menuitem', name='Move to trash').click()
    until(lambda: d.locator('[role=menu]').count() == 0)


serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS)
    rows = d.locator('#trash-list .trash-row')
    # (the Trash, as bibcat's and dbcat's: a row after the last workspace, how many in it)
    check(d.evaluate("document.querySelector('#btn-trash').previousElementSibling?.querySelector('.ws-item:last-child') != null || document.querySelector('#btn-trash').previousElementSibling?.matches('.ws-list, ul')") and d.inner_text('#btn-trash .name') == 'Trash', 'the Trash: right after the last workspace')
    check(d.inner_text('#btn-trash .count') == '', 'nothing in it: no count')
    d.click('#btn-trash')
    check(until(lambda: d.locator('#trash-none').is_visible()) and 'Nothing deleted in the last 30 days.' in d.inner_text('#trash'), 'nothing deleted: it says so')
    check(not d.locator('#trash-clear').is_visible(), 'and offers no Empty')
    d.keyboard.press('Escape'); until(lambda: not d.locator('#trash').is_visible())

    delete(d, '.link-row:has-text("l1")')
    delete(d, '.tc-group[data-id="G2"] .group-head')
    check(until(lambda: d.inner_text('#btn-trash .count') == '2'), f"two in it: its count ({d.inner_text('#btn-trash .count')!r})")
    d.click('#btn-trash')
    check(until(lambda: names(d) == ['G2', 'l1']), f'listed, newest first {names(d)}')
    where = rows.nth(1).locator('.trash-where').inner_text()
    check('W › C › G1' in where and 'just now' in where, f'with where it was and when ({where})')
    check('1 link' in rows.nth(0).locator('.trash-where').inner_text(), 'a group: how many links it had')

    rows.nth(1).get_by_role('button', name='Restore').click()
    check(until(lambda: items(d, 'G1') == ['l1', 'l2', 'F']), f'Restore: back where it was ({items(d, "G1")})')
    check(until(lambda: not d.locator('#trash').is_visible()), 'the dialog makes way to show it')
    check(until(lambda: d.locator('[data-sonner-toast]:has-text("Restored l1")').count() == 1), 'a toast says so')
    d.click('#board'); d.keyboard.press('Control+z')
    check(until(lambda: items(d, 'G1') == ['l2', 'F']), 'Ctrl+Z: the restore undone')
    d.click('#btn-trash')
    check(until(lambda: names(d) == ['G2', 'l1']), 'listed again')
    rows.nth(0).get_by_role('button', name='Restore').click()
    check(until(lambda: [g['id'] for g in doc(d)['workspaces'][0]['categories'][0]['groups']] == ['G1', 'G2']), 'a group restored, in its place')

    until(lambda: d.locator('#trash').count() == 0)

    # a link whose group is gone: into the nearest ancestor still there (the category's first group)
    delete(d, '.link-row:has-text("f1")')
    delete(d, '.tc-group[data-id="G1"] .group-head')
    d.click('#btn-trash')
    until(lambda: names(d)[:2] == ['G1', 'f1'])
    rows.filter(has_text='f1').get_by_role('button', name='Restore').click()
    st = until(lambda: (lambda w: w if any(any(i['id'] == 'f1' for i in g['items']) for g in w['categories'][0]['groups']) else None)(doc(d)['workspaces'][0]))
    gs = st and st['categories'][0]['groups']
    check(gs and [g['id'] for g in gs] == ['G2'] and gs[0]['items'][0]['id'] == 'f1', f'its folder and group gone: into the first group still in its category ({gs})')

    # deleted for good; emptied (restoring shuts the dialog: pressed again once it's gone, a press meanwhile is the closing dialog's)
    until(lambda: d.locator('#trash').count() == 0)
    d.click('#btn-trash')
    until(lambda: names(d) == ['G1', 'l1'])
    rows.first.locator('.trash-forget').click()
    check(until(lambda: rows.count() == 1), 'one deleted for good')
    check(until(lambda: [e['node']['id'] for e in doc(d)['trash'] if e['node']['id'] in ('G1', 'l1')] == ['l1']), f"gone from the data {[e['node']['id'] for e in doc(d)['trash']]}")
    d.click('#trash-clear')
    check(until(lambda: d.locator('#confirm').is_visible()) and 'deleted permanently' in d.inner_text('#confirm'), 'Empty: asked first')
    d.click('#confirm-ok')
    check(until(lambda: d.locator('#trash-none').is_visible() and rows.count() == 0), 'emptied')
    check(until(lambda: not d.locator('#trash-clear').is_visible()), 'Empty fades out')
    d.keyboard.press('Escape')

    # how long each is kept still, by the dates of the person's clock; its tooltip, the day it goes
    back = lambda n, h=0: d.evaluate("""([n, h]) => new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const s = r.result.transaction('kv', 'readwrite').objectStore('kv'); const q = s.get('doc');
      q.onsuccess = () => { const t = new Date(); const goes = new Date(t.getFullYear(), t.getMonth(), t.getDate() + n, ...(h ? [0, 0, 1] : [23, 59, 59])); for (const e of q.result.trash) e.deletedAt = goes.getTime() - 30 * 864e5; s.put(q.result, 'doc').onsuccess = ok } } })""", [n, h])
    left = lambda: d.evaluate("""[...document.querySelectorAll('#trash-list .trash-left')].filter((x) => x.checkVisibility()).map((x) => [x.textContent, x.classList.contains('soon'), x.title, !!x.closest('.trash-second'), x.scrollWidth <= x.clientWidth + 1 || getComputedStyle(x).display === 'inline'])""")
    day = lambda n, lang='en': d.evaluate("([n, l]) => { const t = new Date(); t.setDate(t.getDate() + n); return new Intl.DateTimeFormat(l, { dateStyle: 'long' }).format(t) }", [n, lang])
    def again():
        d.reload(); d.wait_for_selector('[data-ready]')
        if d.viewport_size['width'] < 768: d.click('[aria-label=Menu]'); until(lambda: d.locator('[data-drawer] #btn-trash').is_visible()); d.click('[data-drawer] #btn-trash')
        else: d.click('#btn-trash')
        until(lambda: rows.count() >= 1); return left()
    delete(d, '.link-row:has-text("f1")')
    d.click('#btn-trash'); until(lambda: rows.count() == 1)
    check(left() == [['30 days left', False, f'Deleted permanently on {day(30)}', False, True]], f'just deleted: 30 days left, at the right end ({left()})')
    check('for 30 days' in d.inner_text('.trash-note'), 'the note stays')
    for n, h, text, soon in ((4, 0, '4 days left', False), (3, 0, '3 days left', True), (1, 1, '1 day left', True), (0, 0, 'Goes today', True)):
        back(n, h); got = again()
        check(got and got[0][:3] == [text, soon, f'Deleted permanently on {day(n)}'], f'goes {"in %d" % n if n else "today"}{" (just past midnight)" if h else ""}: {text}{", in the colour of a warning" if soon else ""} ({got})')
    d.screenshot(path=str(SHOTS / 'trash-left.png'))
    d.set_viewport_size({'width': 390, 'height': 844}); back(3); got = again()
    check(got and got[0][0] == '3 days left' and got[0][3] and len(got) == 1, f'a phone: on the second line, once ({got})')
    inside = d.evaluate("(() => { const a = document.querySelector('.trash-second .trash-left').getBoundingClientRect(), b = document.querySelector('.trash-restore').getBoundingClientRect(); return a.right <= b.left + 1 })()")
    check(inside, 'and whole: not under the buttons')
    d.screenshot(path=str(SHOTS / 'trash-left-phone.png'))
    d.set_viewport_size({'width': 1280, 'height': 800}); again()
    d.locator('.trash-forget').first.click(); until(lambda: rows.count() == 0); d.keyboard.press('Escape'); until(lambda: d.locator('#trash').count() == 0)

    # past 30 days: gone after a reload
    delete(d, '.link-row:has-text("l3")')
    until(lambda: len(doc(d)['trash']) >= 1)
    d.evaluate("""new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const s = r.result.transaction('kv', 'readwrite').objectStore('kv'); const q = s.get('doc');
      q.onsuccess = () => { for (const e of q.result.trash) e.deletedAt -= 31 * 864e5; s.put(q.result, 'doc').onsuccess = ok } } })""")
    d.reload(); d.wait_for_selector('[data-ready]')
    d.click('#btn-trash')
    check(until(lambda: d.locator('#trash-none').is_visible()) and rows.count() == 0, 'past 30 days: not listed')
    check(until(lambda: doc(d)['trash'] == []), 'and gone from the data')
    d.keyboard.press('Escape')

    # a phone
    until(lambda: not d.locator('#trash').is_visible())
    d.set_viewport_size({'width': 390, 'height': 844})
    d.click('[aria-label=Menu]')
    until(lambda: d.locator('[data-drawer] #btn-trash').is_visible())
    d.click('[data-drawer] #btn-trash')
    box = until(lambda: d.locator('#trash').is_visible() and d.locator('#trash').bounding_box())
    check(box and box['x'] >= 0 and box['x'] + box['width'] <= 390, f'on a phone: it fits {box}')
    check(not d.errors, f'no page errors {d.errors}')
done()
