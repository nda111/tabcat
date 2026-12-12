"""Dragging (D4): a link to another group, between rows, into a folder; a group to another column, between two columns (a column opened
there), past the last column (a new one), onto another card's middle (merged, after asking); a group onto another category's tab (it
flies there) and onto another workspace; a category's tab put in order; a workspace put in order; links picked with Shift and dragged
together; a box drawn on the board picks groups, Delete deletes them; every move one undo step (Ctrl+Z). Then: a group at the board's
left edge (a column opened before the first), held over another category's tab (it opens there, the drag still going), a category
flying into another workspace, a Shift-box within a card picking its rows. The engine, the carried things, the line and the box are
corecat's (lib/drag, lib/list, lib/marquee). (1.x's test_board drag parts, test_travel.py, test_column_edge.py) The lists themselves
(picks, room made, Escape, Alt+arrows, one glide): test_lists.py"""
from common import *

WS = [W('Home', [C('General', [
    G('A', [L('a1'), L('a2'), L('a3'), F('fold', [L('f1')])], 0),
    G('B', [L('b1')], 1),
    G('C', [L('c1')], 2),
]), C('Other', [G('O', [L('o1')], 0)])]), W('Spare', [C('S', [G('Sg', [L('s1')])])])]


def still_boxes(d, *sels):
    """Where these are, once they've stopped gliding (cards and rows glide to new places: motion's layout)"""
    last = None
    for _ in range(40):
        now = [d.locator(x).first.bounding_box() for x in sels]
        if now == last: return now
        last = now; d.wait_for_timeout(50)
    return last


def drag(d, src, dst, dx=0, dy=0, steps=12, hold=0, top=None):
    s, t = still_boxes(d, src, dst)
    sx, sy = s['x'] + min(30, s['width'] / 2), s['y'] + min(12, s['height'] / 2)
    tx, ty = t['x'] + t['width'] / 2 + dx, (t['y'] + top if top is not None else t['y'] + t['height'] / 2 + dy)
    d.mouse.move(sx, sy); d.mouse.down()
    for i in range(1, steps + 1):
        d.mouse.move(sx + (tx - sx) * i / steps, sy + (ty - sy) * i / steps); d.wait_for_timeout(16)
    for k in range(3):
        d.mouse.move(tx + k % 2, ty); d.wait_for_timeout(40)
    if hold: d.wait_for_timeout(hold)
    d.mouse.up()
    d.wait_for_timeout(150)


def ids(d, gid):
    return [n['id'] for n in find(d, gid)['items']]


def col(d, gid):
    return find(d, gid)['column']


serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS, size=(1800, 900), look={'columns': 4})
    row = lambda i: f'.item[data-id="{i}"] > :is(.link-row, .folder-head)'
    card = lambda i: f'.group[data-id="{i}"]'

    drag(d, row('a1'), card('B') + ' .items', dy=6)
    check(until(lambda: ids(d, 'B') == ['b1', 'a1']), f'a link into another group ({ids(d, "B")})')
    d.keyboard.press('Control+z')
    check(until(lambda: ids(d, 'A')[0] == 'a1' and ids(d, 'B') == ['b1']), 'Ctrl+Z: back where it was')
    d.keyboard.press('Control+Shift+z')
    check(until(lambda: ids(d, 'B') == ['b1', 'a1']), 'Ctrl+Shift+Z: moved again')
    d.keyboard.press('Control+z'); until(lambda: ids(d, 'A')[0] == 'a1')

    drag(d, row('a3'), row('a1'), dy=-6)
    check(until(lambda: ids(d, 'A')[:3] == ['a3', 'a1', 'a2']), f'between rows: before the first ({ids(d, "A")})')
    drag(d, row('a2'), row('fold'))
    check(until(lambda: [n['id'] for n in find(d, 'fold')['items']] == ['f1', 'a2']), 'into a folder (its head\'s middle)')

    # links picked with Shift-click (1.x), dragged together
    d.keyboard.press('Escape')  # (the last one dragged is still picked: let go of it)
    d.click(row('a1'), modifiers=['Shift']); d.click(row('a3'), modifiers=['Shift'])
    check(d.locator('[data-pick="items"][data-picked]').count() == 2, 'Shift-click picks links')
    drag(d, row('a1'), card('C') + ' .items', dy=6)
    check(until(lambda: ids(d, 'C') == ['c1', 'a3', 'a1']), f'picked links dragged together, in board order ({ids(d, "C")})')

    # groups
    drag(d, card('C') + ' .group-head .name', card('A'), top=6)
    check(until(lambda: col(d, 'C') == 0 and [g['id'] for g in find(d, 'General')['groups']].index('C') < [g['id'] for g in find(d, 'General')['groups']].index('A')),
          f'a group before another, in its column ({col(d, "C")})')
    drag(d, card('C') + ' .group-head .name', '.col[data-col="3"]')
    check(until(lambda: col(d, 'C') == 3), 'a group to an empty column')
    # past the last column: a new one
    box = d.locator('.columns > .col').last.bounding_box()
    hb = d.locator(card('B') + ' .group-head .name').bounding_box()
    d.mouse.move(hb['x'] + 5, hb['y'] + 5); d.mouse.down()
    for i in range(1, 13): d.mouse.move(hb['x'] + (box['x'] + box['width'] + 4 - hb['x']) * i / 12, hb['y'] + 40 * i / 12); d.wait_for_timeout(16)
    d.wait_for_timeout(80); d.mouse.up()
    check(until(lambda: doc(d)['look']['columns'] == 5 and col(d, 'B') == 4), f'past the last column: a new column ({doc(d)["look"]["columns"]}, {col(d, "B")})')
    d.keyboard.press('Control+z')
    check(until(lambda: doc(d)['look']['columns'] == 4 and col(d, 'B') == 1), 'undone: the column gone again')

    # merged: dropped on another card's middle, after asking
    drag(d, card('B') + ' .group-head .name', card('A'), dy=10)
    ok = until(lambda: d.locator('#confirm').is_visible())
    if not ok: d.screenshot(path='/tmp/claude-1000/s/365343611059/scratchpad/merge-fail.png'); print([g['id'] for g in find(d, 'General')['groups']], col(d, 'B'))
    check(ok, 'onto a card\'s middle: asks to merge')
    d.click('#confirm-ok')
    check(until(lambda: find(d, 'B') is None and 'b1' in ids(d, 'A')), 'merged')

    # a group onto another category's tab: what's carried shrinks into it
    drag(d, card('C') + ' .group-head .name', '.cat-tab[data-id="Other"]')
    check(until(lambda: [g['id'] for g in find(d, 'Other')['groups']] == ['O', 'C']), 'a group onto another category\'s tab')
    check(until(lambda: not d.locator('.corecat-lifted, .corecat-carried').count()), 'the carried card gone into the tab, nothing left hidden')
    # a group onto another workspace
    d.click('.cat-tab[data-id="Other"]')
    drag(d, card('C') + ' .group-head .name', '.ws-item[data-id="Spare"]')
    check(until(lambda: 'C' in [g['id'] for g in find(d, 'S')['groups']]), 'a group onto another workspace (its first category)')

    # category tabs and workspaces in order
    drag(d, '.cat-tab[data-id="Other"]', '.cat-tab[data-id="General"]', dx=-20)
    check(until(lambda: [c['id'] for c in find(d, 'Home')['categories']] == ['Other', 'General']), 'a category\'s tab put first')
    drag(d, '.ws-item[data-id="Spare"]', '.ws-item[data-id="Home"]', dy=-8)
    check(until(lambda: [w['id'] for w in doc(d)['workspaces']] == ['Spare', 'Home']), 'a workspace put first')

    # a box on empty board space picks groups; Delete deletes them (asked: they hold links)
    d.click('.ws-item[data-id="Home"]'); d.click('.cat-tab[data-id="General"]')
    until(lambda: d.locator(card('A')).count())
    b = d.locator('#board').bounding_box()
    a = d.locator(card('A')).bounding_box()
    d.mouse.move(a['x'] - 6, b['y'] + 4); d.mouse.down()
    d.mouse.move(a['x'] + 40, a['y'] + 40, steps=6); d.mouse.up()
    check(until(lambda: d.locator('.group[data-picked]').count() == 1), 'a box picks the groups it covers')
    d.keyboard.press('Delete')
    check(until(lambda: d.locator('#confirm').is_visible()), 'Delete asks (the group holds links)')
    d.click('#confirm-ok')
    check(until(lambda: find(d, 'A') is None), 'deleted')
    check(until(lambda: d.locator('[data-sonner-toast]').count() > 0), 'a toast offers to undo')
    d.keyboard.press('Control+z')
    check(until(lambda: find(d, 'A') is not None), 'Ctrl+Z brings it back')
    check(not d.errors, f'no page errors {d.errors}')
    d.screenshot(path='/tmp/claude-1000/s/365343611059/scratchpad/drag-board.png')
    ctx.close()

    # (a second browser, its own data)
    ctx, sw, _ = launch(p, dashboard=False)
    WS2 = [W('Home', [C('General', [G('A', [L('a1'), L('a2'), L('a3')], 0), G('B', [L('b1')], 1), G('C', [L('c1')], 2)]),
                      C('Other', [G('O', [L('o1')], 0)])]), W('Spare', [C('S', [G('Sg', [L('s1')])])])]
    d = dashboard(ctx, sw, WS2, size=(1800, 900), look={'columns': 4})
    cols = lambda: {g: col(d, g) for g in 'ABC'}

    # at the board's left edge, before the first column: an upright line there; dropped, the group takes the first column and the
    # others shift one to the right (1.x test_column_edge)
    h, first = still_boxes(d, card('C') + ' .group-head .name', '.columns > .col')
    sx, sy, tx, ty = h['x'] + 10, h['y'] + h['height'] / 2, first['x'] + 2, first['y'] + 30
    d.mouse.move(sx, sy); d.mouse.down()
    for i in range(1, 21): d.mouse.move(sx + (tx - sx) * i / 20, sy + (ty - sy) * i / 20); d.wait_for_timeout(16)
    for k in range(3): d.mouse.move(tx + k % 2, ty + 1); d.wait_for_timeout(60)
    line = d.evaluate("(() => { const l = document.querySelector('.corecat-drop-line[data-drop-line]'); return l && [parseFloat(l.style.left), parseFloat(l.style.width), parseFloat(l.style.height)] })()")
    lifted = d.evaluate("[...document.querySelectorAll('.corecat-lifted')].map((e) => e.querySelector('.name')?.textContent)")
    check(lifted == ['C'] and d.locator(card('C') + '.corecat-carried').count() == 1, f'dragging: the card itself carried, see-through, hidden where it was ({lifted!r})')
    check(bool(line) and line[2] > line[1] and line[0] < first['x'] + 4, f'at the left edge: an upright drop line there ({line})')
    d.mouse.up()
    check(until(lambda: cols() == {'C': 0, 'A': 1, 'B': 2}), f'dropped: C first, A and B pushed one to the right ({cols()})')
    check(until(lambda: not d.locator('.corecat-lifted, .corecat-carried, .corecat-drop-line[data-drop-line]').count()) and not d.evaluate('document.documentElement.dataset.dragging'),
          'the carried copy and the line gone, the page no longer dragging')

    # held over another category's tab a moment: it opens, the drag still going, and the group goes where it's dropped there
    s_, t_ = still_boxes(d, card('A') + ' .group-head .name', '.cat-tab[data-id="Other"]')
    sx, sy, tx, ty = s_['x'] + 12, s_['y'] + s_['height'] / 2, t_['x'] + t_['width'] / 2, t_['y'] + t_['height'] / 2
    d.mouse.move(sx, sy); d.mouse.down()
    for i in range(1, 21): d.mouse.move(sx + (tx - sx) * i / 20, sy + (ty - sy) * i / 20); d.wait_for_timeout(16)
    lit = False
    for k in range(25):
        d.mouse.move(tx + k % 2, ty); d.wait_for_timeout(60)
        lit = lit or d.evaluate("document.querySelector('.cat-tab[data-id=Other]').hasAttribute('data-drop-into')")
    opened = d.evaluate("document.querySelector('#board').dataset.parent")
    check(lit and opened == 'Other' and d.evaluate('document.documentElement.dataset.dragging') == 'group',
          f'held over its tab: it\'s lit, then the category opens, the drag still going ({lit}, {opened})')
    z = still_boxes(d, card('O'))[0]
    zx, zy = z['x'] + z['width'] + 30, z['y'] + 20  # (the next column, beside O)
    for i in range(1, 16): d.mouse.move(tx + (zx - tx) * i / 15, ty + (zy - ty) * i / 15); d.wait_for_timeout(16)
    for k in range(3): d.mouse.move(zx + k % 2, zy); d.wait_for_timeout(60)
    d.mouse.up()
    check(until(lambda: (find(d, 'A') or {}).get('column') == 1 and 'A' in [g['id'] for g in find(d, 'Other')['groups']]),
          f'dropped there: in that category, in the column it was dropped in ({[(g["id"], g["column"]) for g in find(d, "Other")["groups"]]})')

    # a category onto another workspace: its tab, carried, shrinks into it (1.x test_travel)
    drag(d, '.cat-tab[data-id="Other"]', '.ws-item[data-id="Spare"]')
    check(until(lambda: 'Other' in [c['id'] for c in find(d, 'Spare')['categories']]), 'a category onto another workspace: moved there')
    check(until(lambda: not d.locator('.corecat-lifted, .corecat-carried').count()), 'and the carried tab gone once there, nothing left hidden')

    # Shift and a box drawn within a card, below its head: its rows, the box dashed
    d.click('.cat-tab[data-id="General"]')
    r1, r3 = still_boxes(d, row('b1'), card('B'))
    d.keyboard.down('Shift')
    d.mouse.move(r1['x'] + r1['width'] - 6, r1['y'] - 2); d.mouse.down()
    d.mouse.move(r1['x'] + r1['width'] - 30, r1['y'] + r1['height'] / 2, steps=4)
    dashed = d.evaluate("(() => { const m = document.querySelector('.corecat-marquee'); return m && m.classList.contains('picking-items') && getComputedStyle(m).borderStyle })()")
    d.mouse.up(); d.keyboard.up('Shift')
    check(dashed == 'dashed', f'Shift and a box within a card: it picks rows, drawn dashed ({dashed!r})')
    check(until(lambda: d.locator('[data-pick="items"][data-picked]').count() == 1) and not d.locator('.corecat-marquee').count(), 'the row it spans picked; the box gone once let go')
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()
done()
