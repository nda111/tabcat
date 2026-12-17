"""Sample workspaces (D8, Help > Add sample workspaces): a work board, a study board and a trip, in the page's language, added after
what's there and shown; one Ctrl+Z takes them all away. (1.x's test_sample.py)"""
from common import *

WS = [W('Home', [C('General', [G('Inbox', [L('h1')])])])]
shape = lambda ws: [[w['name'], len(w['categories']), sum(len(c['groups']) for c in w['categories'])] for w in ws]

serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS)
    before = doc(d)['workspaces']
    d.click('#btn-help'); d.click('#help-sample')
    added = until(lambda: (lambda ws: ws[1:] if len(ws) == 4 else None)(doc(d)['workspaces']))
    check(added and shape(added) == [['Work', 3, 11], ['Study', 1, 3], ['Lisbon trip', 1, 5]], f'three sample workspaces {added and shape(added)}')
    check(doc(d)['workspaces'][:1] == before, 'what was there stays')
    check(until(lambda: d.inner_text('#ws-head h1') == 'Work') and d.locator('#board .tc-group').count() == 9, 'the first one is shown (Help made way)')
    check(until(lambda: d.locator('#help').count() == 0), 'Help closed')
    check(until(lambda: d.locator('[data-sonner-toast]:has-text("Sample workspaces added")').count() == 1), 'a toast says so, with Undo')
    link = added[0]['categories'][0]['groups'][0]['items'][0]
    check(link['icon'].startswith('data:image/svg+xml') and link['createdAt'] > 0, 'links with an emoji for an icon')
    d.click('#board'); d.keyboard.press('Control+z')
    check(until(lambda: doc(d)['workspaces'] == before), 'one Ctrl+Z takes them all away')

    # in Korean
    d.evaluate("""new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const s = r.result.transaction('kv', 'readwrite').objectStore('kv'); const q = s.get('doc'); q.onsuccess = () => { q.result.look.language = 'ko'; s.put(q.result, 'doc').onsuccess = ok } } })""")
    d.reload(); d.wait_for_selector('[data-ready]')
    d.click('#btn-help'); d.click('#help-sample')
    added = until(lambda: (lambda ws: ws[1:] if len(ws) == 4 else None)(doc(d)['workspaces']))
    check(added and [w[0] for w in shape(added)] == ['업무', '공부', '리스본 여행'], f'in Korean {added and shape(added)}')
    check(until(lambda: '금요일 마감' in d.inner_text('#board')), 'notes in Korean too')
    d.locator('[data-sonner-toast]').get_by_role('button', name='실행 취소').click()
    check(until(lambda: len(doc(d)['workspaces']) == 1), "the toast's Undo takes them away too")
    check(not d.errors, f'no page errors {d.errors}')
done()
