"""Every list on the dashboard is corecat's (lib/list: 29_v2_lists.md, 30_v2_lists_rule_groups.md): the workspaces, the category tabs,
the cards in each column (all one selection) and the rows in each card and folder (all one selection). For each: a click (opens, or
picks), Ctrl- and Shift-click, a box (Ctrl: added; Shift: turned over), a drag let go with Escape (put back: no copy left, nothing
hidden, the order as it was), a drop within the list and into another, Alt+arrow (moved by one). Cards and rows are clicked as in
1.x: a head's click folds, Ctrl or Shift picks (then any click on a card picks); a link's Ctrl-click opens it behind, Shift picks
(rows of one card). And for cards: the others make room as one is carried, a merge onto a card's middle (about half its height)
that doesn't flicker, and a dropped card glides once (corecat's glide, not motion's layout glide on top of it)."""
import re
from common import *

WS = [W('Home', [C('General', [
    G('A', [L('a1'), L('a2'), L('a3'), F('fold', [L('f1')])], 0),
    G('B', [L('b1'), L('b2')], 0),
    G('C', [L('c1')], 1),
    G('D', [L('d1')], 1),
]), C('Other', [G('O', [L('o1')], 0)]), C('Third', [G('T', [L('t1')], 0)])]),
      W('Spare', [C('S', [G('Sg', [L('s1')])])]), W('Last', [C('Z', [G('Zg', [L('z1')])])])]

card = lambda i: f'.group[data-id="{i}"]'
head = lambda i: f'.group[data-id="{i}"] > .group-head .name'
row = lambda i: f'.item[data-id="{i}"] > :is(.link-row, .folder-head)'
ws = lambda i: f'.ws-item[data-id="{i}"]'
tab = lambda i: f'.cat-tab[data-id="{i}"]'
picked = lambda d, kind: d.evaluate(f"[...document.querySelectorAll('[data-pick=\"{kind}\"][data-picked]')].map((e) => e.dataset.key)")
left = lambda d: d.evaluate("document.querySelectorAll('.corecat-lifted, .corecat-carried, .corecat-carried-count').length")


def settle(d, sel):
    last = None
    for _ in range(40):
        now = d.locator(sel).first.bounding_box()
        if now == last: return now
        last = now; d.wait_for_timeout(50)
    return last


def carry(d, src, x, y, steps=14):
    """Pressed on `src` and moved to (x, y), still held"""
    s = settle(d, src)
    sx, sy = s['x'] + min(14, s['width'] / 2), s['y'] + min(10, s['height'] / 2)
    d.mouse.move(sx, sy); d.mouse.down()
    for i in range(1, steps + 1):
        d.mouse.move(sx + (x - sx) * i / steps, sy + (y - sy) * i / steps); d.wait_for_timeout(16)
    for k in range(3): d.mouse.move(x + k % 2, y); d.wait_for_timeout(50)


def drop(d, src, dst, fy=0.75, fx=0.5):
    t = settle(d, dst)
    carry(d, src, t['x'] + t['width'] * fx, t['y'] + t['height'] * fy)
    d.mouse.up(); d.wait_for_timeout(450)


def escape(d, src, dst, what):
    """Carried over `dst`, then Escape: put back, nothing left"""
    t = settle(d, dst)
    carry(d, src, t['x'] + t['width'] / 2, t['y'] + t['height'] * 0.8)
    lifted = d.evaluate("document.querySelectorAll('.corecat-lifted').length")
    d.keyboard.press('Escape'); d.wait_for_timeout(450); d.mouse.up(); d.wait_for_timeout(100)
    check(lifted >= 1 and until(lambda: left(d) == 0) and not d.evaluate('document.documentElement.dataset.dragging'),
          f'{what}: carried itself, then Escape puts it back, no copy left and nothing hidden ({lifted})')


def order(d, sel, attr='data-id'):
    return d.evaluate(f"[...document.querySelectorAll('{sel}')].map((e) => e.getAttribute('{attr}'))")


serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS, size=(1500, 900), look={'columns': 3})

    # ---------- workspaces ----------
    wss = lambda: [w['id'] for w in doc(d)['workspaces']]
    d.click(ws('Spare'))
    check(until(lambda: d.inner_text('#ws-head h1') == 'Spare') and not picked(d, 'workspaces'), 'a workspace clicked: it opens (not picked)')
    d.click(ws('Home'))
    d.click(ws('Spare'), modifiers=['Control'])
    check(picked(d, 'workspaces') == ['Spare'] and d.inner_text('#ws-head h1') == 'Home', 'Ctrl-click: picked, not opened')
    d.click(ws('Last'), modifiers=['Shift'])
    check(sorted(picked(d, 'workspaces')) == ['Last', 'Spare'], f'Shift-click: the range from the last one clicked ({picked(d, "workspaces")})')
    d.click(ws('Last'), modifiers=['Control'])
    check(picked(d, 'workspaces') == ['Spare'], 'Ctrl-click again: unpicked')
    escape(d, ws('Last'), ws('Home'), 'a workspace')
    check(wss() == ['Home', 'Spare', 'Last'], f'the order as it was ({wss()})')
    drop(d, ws('Last'), ws('Home'), fy=0.2)
    check(until(lambda: wss() == ['Last', 'Home', 'Spare']), f'dropped before the first: put first ({wss()})')
    check(until(lambda: left(d) == 0), 'nothing left once it lands')
    d.keyboard.press('Escape')  # (the one dragged is still picked: let go of it)
    d.click(ws('Spare'), modifiers=['Control'])
    d.keyboard.press('Alt+ArrowUp')
    check(until(lambda: wss() == ['Last', 'Spare', 'Home']), f'Alt+↑: the picked one moved up by one ({wss()})')
    d.keyboard.press('Escape')
    check(not picked(d, 'workspaces'), 'Esc: unpicked')
    # a box drawn up from the empty space below them picks those it covers; Ctrl adds; Shift turns over; a click there lets go
    def wbox(top, mods=()):
        lst, t = d.locator('#ws-list').bounding_box(), d.locator(ws(top)).bounding_box()
        for m in mods: d.keyboard.down(m)
        d.mouse.move(lst['x'] + 30, lst['y'] + lst['height'] - 10); d.mouse.down()
        d.mouse.move(lst['x'] + 60, t['y'] + t['height'] / 2, steps=8); d.mouse.up()
        for m in mods: d.keyboard.up(m)
    check(d.locator('#ws-list').bounding_box()['height'] > d.locator('.ws-list').first.bounding_box()['height'] + 40, 'room below the workspaces to draw a box in')
    # (Alt+↑'s glide done: the workspaces where they're drawn now)
    until(lambda: d.evaluate("[...document.querySelectorAll('#ws-list [data-pick=workspaces]')].sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top).map(e => e.dataset.key)") == wss())
    wbox('Spare')
    check(sorted(picked(d, 'workspaces')) == ['Home', 'Spare'], f'a box over the last two: both picked ({picked(d, "workspaces")})')
    wbox('Last', ['Shift'])
    check(sorted(picked(d, 'workspaces')) == ['Last'], f'a box with Shift: each turned over ({picked(d, "workspaces")})')
    wbox('Home', ['Control'])
    check(sorted(picked(d, 'workspaces')) == ['Home', 'Last'], f'a box with Ctrl: added ({picked(d, "workspaces")})')
    lst = d.locator('#ws-list').bounding_box(); d.mouse.click(lst['x'] + 30, lst['y'] + lst['height'] - 10)
    check(not picked(d, 'workspaces'), 'a click on their empty space: unpicked')
    d.click(ws('Spare'), modifiers=['Control'])
    d.mouse.click(900, 860)
    check(not picked(d, 'workspaces'), 'a press anywhere else (the board): unpicked')
    d.click(ws('Spare'), modifiers=['Control']); d.click(ws('Home'))
    check(not picked(d, 'workspaces') and d.inner_text('#ws-head h1') == 'Home', 'a plain click on another: it opens, the picked let go')

    # ---------- category tabs ----------
    cats = lambda: [c['id'] for c in find(d, 'Home')['categories']]
    d.click(tab('Other'))
    check(until(lambda: d.locator('#board').get_attribute('data-parent') == 'Other') and not picked(d, 'categories'), 'a tab clicked: it opens')
    d.click(tab('General'))
    d.click(tab('Third'), modifiers=['Control'])
    check(picked(d, 'categories') == ['Third'] and d.locator('#board').get_attribute('data-parent') == 'General', 'Ctrl-click a tab: picked, not opened')
    d.click(tab('Other'), modifiers=['Shift'])
    check(sorted(picked(d, 'categories')) == ['Other', 'Third'], 'Shift-click a tab: the range')
    d.keyboard.press('Escape')
    escape(d, tab('Third'), tab('General'), 'a category tab')
    check(cats() == ['General', 'Other', 'Third'], 'the order as it was')
    drop(d, tab('Third'), tab('General'), fy=0.5, fx=0.15)
    check(until(lambda: cats() == ['Third', 'General', 'Other']), f'a tab dropped before the first ({cats()})')
    d.keyboard.press('Alt+ArrowRight')
    check(until(lambda: cats() == ['General', 'Third', 'Other']), f'Alt+→: moved right by one ({cats()})')
    d.mouse.click(900, 860)
    check(not picked(d, 'categories'), 'a press anywhere else: the tab unpicked')
    d.click(tab('General'))

    # ---------- cards ----------
    cols = lambda: d.evaluate("[...document.querySelectorAll('#board .col')].map(c => [...c.querySelectorAll(':scope > .group')].map(g => g.dataset.id))")
    d.keyboard.press('Escape')
    # (1.x's: a click on a head's empty space folds; on its name, nothing; Ctrl/⌘ or Shift picks; while picked, any click picks)
    space = lambda g: (lambda b: (b['x'] + b['width'] * 0.55, b['y'] + 6))(settle(d, card(g) + ' > .group-head'))
    d.mouse.click(*space('A'))
    check(until(lambda: find(d, 'A')['collapsed'] is True) and not picked(d, 'groups'), 'a plain click on a card\'s head folds it (1.x), no pick')
    d.mouse.click(*space('A'))
    check(until(lambda: find(d, 'A')['collapsed'] is False), 'and again unfolds it')
    d.click(head('A')); d.wait_for_timeout(250)
    check(find(d, 'A')['collapsed'] is False and not picked(d, 'groups'), 'a click on its name: neither')
    d.click(card('C') + ' .group-head button[aria-label="Add a folder"]'); d.wait_for_timeout(300)
    d.keyboard.press('Escape'); d.wait_for_timeout(300)
    check(not picked(d, 'groups'), f'a click on its own buttons isn\'t a pick ({picked(d, "groups")})')
    d.click(head('A'), modifiers=['Control'])
    check(picked(d, 'groups') == ['A'] and d.evaluate("document.body.classList.contains('select-mode')"), 'Ctrl-click a head: picked (1.x select mode on)')
    d.wait_for_timeout(400)
    ring = d.evaluate("""(() => { const g = document.querySelector('#board .group[data-id="A"]'), s = getComputedStyle(g), o = getComputedStyle(document.querySelector('#board .group[data-id="B"]'))
      const p = document.createElement('i'); p.style.color = 'var(--primary)'; document.body.append(p); const primary = getComputedStyle(p).color; p.remove()
      return { ring: s.outlineColor === primary && s.outlineWidth === '2px' && s.outlineStyle === 'solid' && s.outlineOffset === '2px', bg: s.backgroundColor === o.backgroundColor, other: o.outlineColor } })()""")
    check(ring['ring'] and ring['bg'] and 'rgba(0, 0, 0, 0)' in ring['other'].replace('transparent', 'rgba(0, 0, 0, 0)'), f"picked, 1.x's look: a 2px ring in the accent, 2px out, the card's own colour kept ({ring})")
    d.click(head('B'), modifiers=['Shift'])
    check(picked(d, 'groups') == ['A', 'B'], 'Shift-click: one more, as 1.x')
    d.mouse.click(*space('D'))
    check(sorted(picked(d, 'groups')) == ['A', 'B', 'D'] and find(d, 'D')['collapsed'] is False, 'while picked, a plain click picks another (in another column), no fold')
    b = settle(d, card('A') + ' .group-body'); d.mouse.click(b['x'] + 40, b['y'] + 8)
    check(sorted(picked(d, 'groups')) == ['B', 'D'], f'and a click on a card\'s body (its links still) unpicks it ({picked(d, "groups")})')
    # a box over two columns: plain replaces, Ctrl adds, Shift turns each over
    def box(mods=()):
        b = d.locator('#board').bounding_box(); a = d.locator(card('A')).bounding_box(); c = d.locator(card('C')).bounding_box()
        for m in mods: d.keyboard.down(m)
        d.mouse.move(a['x'] + 20, b['y'] + 3); d.mouse.down()
        d.mouse.move(c['x'] + 30, a['y'] + 20, steps=6); d.mouse.up()
        for m in mods: d.keyboard.up(m)
        d.wait_for_timeout(100)
    box()
    check(sorted(picked(d, 'groups')) == ['A', 'C'], f'a box over two columns picks the cards it covers ({picked(d, "groups")})')
    d.click(head('D'), modifiers=['Control']); d.click(head('A'), modifiers=['Control'])
    box(['Control'])
    check(sorted(picked(d, 'groups')) == ['A', 'C', 'D'], f'a box with Ctrl: added ({picked(d, "groups")})')
    box(['Shift'])
    check(sorted(picked(d, 'groups')) == ['D'], f'a box with Shift: each turned over ({picked(d, "groups")})')
    a, c = d.locator(card('A')).bounding_box(), d.locator(card('C')).bounding_box()
    d.mouse.click((a['x'] + a['width'] + c['x']) / 2, a['y'] + 10)  # (between two columns)
    check(not picked(d, 'groups'), 'a click on empty board: unpicked')

    # carried, the others make room; Escape puts it back
    before = cols()
    a = settle(d, card('A')); c = settle(d, card('C'))
    carry(d, head('D'), c['x'] + c['width'] / 2, c['y'] + 4)
    moved = d.evaluate(f"getComputedStyle(document.querySelector('{card('C')}')).translate")
    d.keyboard.press('Escape'); d.wait_for_timeout(450); d.mouse.up(); d.wait_for_timeout(100)
    check(moved not in ('none', '', '0px'), f'carried over a column: its cards make room ({moved})')
    check(until(lambda: left(d) == 0) and cols() == before, f'Escape mid-drag: put back, the order as it was ({cols()})')
    check(d.evaluate(f"getComputedStyle(document.querySelector('{card('C')}')).translate") in ('none', '0px'), 'and the cards back in place')

    # a drop within its column, then into another; it glides once (corecat's, motion's layout glide not on top)
    drop(d, head('B'), card('A'), fy=0.1)
    check(until(lambda: cols()[0] == ['B', 'A']), f'a card dropped above another in its column ({cols()})')
    d.evaluate("""window.__tf = []; const g = () => document.querySelector('.group[data-id="A"]'); const t0 = performance.now()
      const look = () => { const e = g(); if (e) __tf.push(e.style.transform || 'none'); if (performance.now() - t0 < 700) requestAnimationFrame(look) }
      window.__startLook = () => requestAnimationFrame(look)""")
    t = settle(d, card('C'))
    carry(d, head('A'), t['x'] + t['width'] / 2, t['y'] + t['height'] + 30)
    d.evaluate('__startLook()'); d.mouse.up(); d.wait_for_timeout(800)
    check(until(lambda: cols()[1][:2] == ['C', 'A']), f'a card dropped into another column, after the card there ({cols()})')
    tf = d.evaluate('[...new Set(__tf)]')
    check(not any(re.search(r'translate[XY]?\(\s*-?(?:[1-9]|0\.\d*[1-9])', x) for x in tf), f'dropped, it glides once: no layout glide of motion\'s on top ({tf})')
    check(until(lambda: left(d) == 0), 'nothing left hidden once it lands')
    # Alt+↓ on a picked card
    d.keyboard.press('Escape'); d.click(head('C'), modifiers=['Control'])
    d.keyboard.press('Alt+ArrowDown')
    check(until(lambda: cols()[1][:2] == ['A', 'C']), f'Alt+↓: the picked card moved down by one ({cols()})')

    # merge: the middle third of a card, judged where it's laid out: the drop stays a merge as the pointer moves in that band
    t = settle(d, card('B'))
    carry(d, head('D'), t['x'] + t['width'] / 2, t['y'] + t['height'] / 2)
    seen = []
    for k in range(10):
        d.mouse.move(t['x'] + t['width'] / 2 + k, t['y'] + t['height'] / 2 + (k % 3) - 1); d.wait_for_timeout(40)
        seen.append(d.evaluate(f"document.querySelector('{card('B')}').hasAttribute('data-drop-into')"))
    d.keyboard.press('Escape'); d.wait_for_timeout(400); d.mouse.up()
    check(all(seen), f'over a card\'s middle third: merge, lit, every frame (no flicker) ({seen})')
    drop(d, head('D'), card('B'), fy=0.5)
    check(until(lambda: d.locator('#confirm').is_visible()), 'dropped there: asks to merge')
    d.click('#confirm-ok')
    check(until(lambda: find(d, 'D') is None and 'd1' in [n['id'] for n in find(d, 'B')['items']]), 'merged')

    # ---------- rows ----------
    d.keyboard.press('Escape')  # (no cards picked: their rows aren't still, 1.x's select mode)
    ids = lambda g: [n['id'] for n in find(d, g)['items']]
    before = len(tabs(sw))
    d.click(row('a2'))
    check(until(lambda: len(tabs(sw)) == before + 1) and not picked(d, 'items'), 'a link clicked: it opens (not picked)')
    d.bring_to_front(); d.wait_for_timeout(200)  # (the link opened in front: the dashboard's motion paused till it's back)
    d.click(row('a1'), modifiers=['Control'])
    check(until(lambda: len(tabs(sw)) == before + 2) and not picked(d, 'items'), 'Ctrl-click a link: opened (in the background, 1.x), not picked')
    check(not next(t for t in tabs(sw) if t['url'].endswith('?a1'))['active'], 'in the background')
    d.click(row('a1'), modifiers=['Shift'])
    check(picked(d, 'items') == ['a1'] and len(tabs(sw)) == before + 2, 'Shift-click a link: picked, not opened (1.x)')
    d.click(row('a3'), modifiers=['Shift'])
    check(picked(d, 'items') == ['a1', 'a3'], f'Shift-click another: one more ({picked(d, "items")})')
    d.click(row('a2'))
    check(picked(d, 'items') == ['a1', 'a2', 'a3'] and len(tabs(sw)) == before + 2, 'a plain click in the card whose rows are picked: picked too, not opened (1.x)')
    d.click(row('a2'))
    check(picked(d, 'items') == ['a1', 'a3'], 'and again: unpicked')
    d.click(row('c1'), modifiers=['Shift'])
    check(picked(d, 'items') == ['a1', 'a3'], 'Shift-click in another card: nothing (rows of one card at a time, 1.x)')
    d.click(head('C'), modifiers=['Control'])
    check(not picked(d, 'items') and picked(d, 'groups') == ['C'], 'a card picked: the rows let go (one kind at a time)')
    d.keyboard.press('Escape')
    # a box within a card, with Shift (1.x): the rows it spans turned over; without, none
    def rbox(top, bottom, mods=()):
        r1, r2 = settle(d, row(top)), settle(d, row(bottom)); body = settle(d, card('A') + ' .group-body')
        for m in mods: d.keyboard.down(m)
        d.mouse.move(body['x'] + body['width'] - 3, r1['y'] + 3); d.mouse.down()
        d.mouse.move(body['x'] + body['width'] - 40, r2['y'] + r2['height'] - 3, steps=5); d.mouse.up()
        for m in mods: d.keyboard.up(m)
        d.wait_for_timeout(100)
    rbox('a1', 'a2')
    check(not picked(d, 'items'), f'a box in a card without Shift: nothing picked ({picked(d, "items")})')
    rbox('a1', 'a2', ['Shift'])
    check(picked(d, 'items') == ['a1', 'a2'], f'with Shift: the rows it spans ({picked(d, "items")})')
    rbox('a2', 'a3', ['Shift'])
    check(picked(d, 'items') == ['a1', 'a3'], f'again with Shift: turned over ({picked(d, "items")})')
    d.keyboard.press('Escape')
    escape(d, row('a1'), row('a3'), 'a row')
    check(ids('A') == ['a1', 'a2', 'a3', 'fold'], f'the order as it was ({ids("A")})')
    drop(d, row('a1'), row('a3'), fy=0.8)
    check(until(lambda: ids('A') == ['a2', 'a3', 'a1', 'fold']), f'a row dropped within its card ({ids("A")})')
    drop(d, row('a1'), row('c1'), fy=0.2)
    check(until(lambda: ids('C') == ['a1', 'c1']), f'a row dropped into another card ({ids("C")})')
    drop(d, row('a2'), row('f1'), fy=0.8)
    check(until(lambda: [n['id'] for n in find(d, 'fold')['items']] == ['f1', 'a2']), 'a row dropped among a folder\'s rows (a list in a list)')
    check(until(lambda: left(d) == 0), 'nothing left hidden')
    d.keyboard.press('Escape'); d.click(row('c1'), modifiers=['Shift'])
    d.keyboard.press('Alt+ArrowUp')
    check(until(lambda: ids('C') == ['c1', 'a1']), f'Alt+↑: the picked row moved up by one ({ids("C")})')
    d.keyboard.press('Delete')
    check(until(lambda: ids('C') == ['a1']), 'Delete: the picked row deleted (the board\'s key)')
    check(not d.errors, f'no page errors {d.errors}')
    d.screenshot(path='/tmp/claude-1000/s/365343611059/scratchpad/lists.png')
    ctx.close()
done()
