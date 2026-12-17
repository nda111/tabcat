"""Dragged onto the category bar's + : a new category at the end, holding it. A group (or several picked) goes there, each in the column it
was in; a link, a folder, an open tab: in a new group there. The new category is opened; one undo step takes it away, puts
back what was moved, and the page is on the category it was on. Esc over it, a category dragged there, a link let go elsewhere: no category made. By touch too. What's
carried is see-through enough to read what's behind (--lifted-opacity, corecat's)."""
from common import *

WS = [W('Home', [C('General', [
    G('A', [L('a1'), L('a2'), F('fold', [L('f1')])], 0), G('B', [L('b1')], 1), G('C', [L('c1')], 2),
]), C('Other', [G('O', [L('o1')], 0)])])]
ADD = '#cat-bar .cat-add'
row = lambda i: f'.item[data-id="{i}"] > :is(.link-row, .folder-head)'
head = lambda i: f'.tc-group[data-id="{i}"] .group-head'


def mid(d, sel):
    b = d.locator(sel).first.bounding_box()
    return b['x'] + b['width'] / 2, b['y'] + b['height'] / 2


def carry(d, src, over):
    """Pressed, carried over `over`, still held"""
    d.wait_for_timeout(500)
    b = d.locator(src).first.bounding_box()
    sx, sy = b['x'] + min(30, b['width'] / 2), b['y'] + min(12, b['height'] / 2)
    d.mouse.move(sx, sy); d.mouse.down()
    tx, ty = mid(d, over)
    for i in range(1, 13):
        d.mouse.move(sx + (tx - sx) * i / 12, sy + (ty - sy) * i / 12); d.wait_for_timeout(16)
    for k in range(3):
        tx, ty = mid(d, over); d.mouse.move(tx + k % 2, ty); d.wait_for_timeout(40)


cats = lambda d: doc(d)['workspaces'][0]['categories']
before = lambda d: [[c['name'], [[g['id'], g['column'], [x['id'] for x in g['items']]] for g in c['groups']]] for c in cats(d)]
shown = lambda d: d.get_attribute('#board', 'data-parent')


def undone(d, was, what):
    d.keyboard.press('Control+z')
    check(until(lambda: before(d) == was), f'{what}: one Ctrl+Z, the category gone and all back ({before(d) if before(d) != was else "same"})')
    check(until(lambda: shown(d) == AT), f'and the page back on the category it was on ({shown(d)})')
    d.keyboard.press('Escape')


AT = 'General'
serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS, size=(1700, 900), look={'columns': 4, 'closeOnSave': False})
    was = before(d)

    # a group
    carry(d, head('B'), ADD)
    check(until(lambda: d.locator(f'{ADD}[data-drop-into]').count() == 1, 2), 'a group over +: lit, it takes it')
    op = d.evaluate("+getComputedStyle(document.querySelector('.corecat-lifted')).opacity")
    check(abs(op - .4) < .01, f'what is carried: see-through ({op})')
    d.mouse.up()
    check(until(lambda: len(cats(d)) == 3) and [(g['id'], g['column']) for g in cats(d)[2]['groups']] == [('B', 1)], f'a new category, the group in it, its column kept ({before(d)[2:]})')
    check(until(lambda: shown(d) == cats(d)[2]['id']) and until(lambda: d.locator('#board .tc-group[data-id="B"]').is_visible()), 'the new category opened, the group on its board')
    undone(d, was, 'a group')

    # several picked
    d.click(head('A'), modifiers=['Control'], position={'x': 60, 'y': 8}); d.click(head('C'), modifiers=['Control'], position={'x': 60, 'y': 8})
    check(d.locator('[data-pick="groups"][data-picked]').count() == 2, 'two groups picked')
    carry(d, head('A'), ADD); d.mouse.up()
    check(until(lambda: len(cats(d)) == 3) and sorted((g['id'], g['column']) for g in cats(d)[2]['groups']) == [('A', 0), ('C', 2)], f'both in one new category, each in its column ({before(d)[2:]})')
    undone(d, was, 'two groups')

    # a link; a folder
    for i in ('a2', 'fold'):
        carry(d, row(i), ADD); d.mouse.up()
        check(until(lambda: len(cats(d)) == 3) and [[x['id'] for x in g['items']] for g in cats(d)[2]['groups']] == [[i]], f'{i}: in a new group of a new category ({before(d)[2:]})')
        undone(d, was, i)

    # an open tab
    url = page_url('opened')
    sw.evaluate(f"chrome.tabs.create({{url: '{url}', active: false}})")
    tab = f'#windows .tab-row[data-url="{url}"]'
    d.bring_to_front(); d.wait_for_selector(tab)
    carry(d, tab, ADD)
    check(until(lambda: d.locator(f'{ADD}[data-drop-into]').count() == 1, 2), 'an open tab over +: lit')
    d.mouse.up()
    check(until(lambda: len(cats(d)) == 3) and [[x['url'] for x in g['items']] for g in cats(d)[2]['groups']] == [[url]], f'saved in a new group of a new category ({before(d)[2:]})')
    check(until(lambda: shown(d) == cats(d)[2]['id']), 'and opened')
    undone(d, was, 'an open tab')

    # from the second category: undone, back on that one, not the first
    d.click('#cat-bar .cat-tab[data-id="Other"]'); until(lambda: shown(d) == 'Other'); AT = 'Other'
    carry(d, row('o1'), ADD); d.mouse.up()
    check(until(lambda: len(cats(d)) == 3 and shown(d) == cats(d)[2]['id']), 'a link from the second category: the new one opened')
    undone(d, was, 'from the second category')
    d.click('#cat-bar .cat-tab[data-id="General"]'); until(lambda: shown(d) == 'General')

    # nothing made: Esc over it; let go elsewhere; a category
    carry(d, head('B'), ADD); d.keyboard.press('Escape'); d.mouse.up(); d.wait_for_timeout(600)
    check(before(d) == was and d.locator('#cat-bar .cat-tab').count() == 2, 'Esc over it: nothing made')
    carry(d, head('B'), ADD); d.mouse.move(*mid(d, '#ws-head h1')); d.wait_for_timeout(200); d.mouse.up(); d.wait_for_timeout(600)
    check(len(cats(d)) == 2, 'let go elsewhere: no category made')
    carry(d, '#cat-bar .cat-tab >> nth=0', ADD)
    check(d.locator(f'{ADD}[data-drop-into]').count() == 0, 'a category over it: not its place')
    d.keyboard.press('Escape'); d.mouse.up(); d.wait_for_timeout(500)
    check(len(cats(d)) == 2, 'and none made')
    check(not d.errors, f'no page errors {d.errors}')

    # by touch, on a phone's width: held, then carried there (nothing picked: else that's what would go)
    while d.locator('[data-pick][data-picked]').count(): d.keyboard.press('Escape'); d.wait_for_timeout(200)
    d.set_viewport_size({'width': 390, 'height': 800}); d.wait_for_timeout(800)
    was = before(d)
    cdp = ctx.new_cdp_session(d)
    cdp.send('Emulation.setTouchEmulationEnabled', {'enabled': True, 'maxTouchPoints': 1})
    touch = lambda kind, at: cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [{'x': at[0], 'y': at[1]}] if at else []})
    s = mid(d, row('a1')); touch('touchStart', s); d.wait_for_timeout(700)
    e = mid(d, ADD)
    for i in range(1, 16):
        touch('touchMove', (s[0] + (e[0] - s[0]) * i / 15, s[1] + (e[1] - s[1]) * i / 15)); d.wait_for_timeout(30)
    lit = until(lambda: d.locator(f'{ADD}[data-drop-into]').count() == 1, 2)
    touch('touchEnd', None)
    check(lit and until(lambda: len(cats(d)) == 3) and [[x['id'] for x in g['items']] for g in cats(d)[2]['groups']] == [['a1']], f'by touch: a link to a new category ({before(d)[2:]})')
    ctx.close()
done()
