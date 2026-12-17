"""A board with a lot on it (40 cards of 50 links): a card's body is in the page only near sight (ui/near.ts, corecat's long-list), and
nothing done with what's out of sight is lost: the board as high as ever, no empty card seen while scrolling, rows picked and scrolled
away still picked, carried and deleted, rows of one card only picked together, a drop in a card reached by scrolling, cards
picked by a box, a note being written, the search's way to a folder, folding. A small board has it all in the page."""
from common import *

N, K = 40, 50
def big():
    gs = [G(f'g{g}', [L(f'l{g}-{i}') for i in range(K)], g % 4) for g in range(N)]
    gs[30]['items'].insert(40, F('deep', [L('in1'), F('deeper', [L('in2')])], name='Deep folder'))
    gs[33]['note'] = 'one\n\ntwo **bold**\n\n- [ ] a task\n- b'
    return [W('Big', [C('All', gs)]), W('Small', [C('S', [G(f's{i}', [L(f's{i}-{j}') for j in range(6)], i % 4) for i in range(12)])])]

rows = lambda d, g: d.locator(f'.tc-group[data-id="{g}"] .item').count()
top = lambda d, y=None: d.evaluate("(y) => { const b = document.querySelector('#board'); if (y != null) b.scrollTop = y; return b.scrollTop }", y)
picked = lambda d: sorted(d.evaluate("[...document.querySelectorAll('#board [data-pick=items][data-picked]')].map((e) => e.dataset.key)"))
box = lambda d, sel: d.locator(sel).first.bounding_box()
ids = lambda d, g: [x['id'] for x in find(d, g)['items']]
# (each frame: a card's body in sight and empty? anything of a body's fold playing?)
WATCH = """() => { const w = window.w = { on: true, frames: 0, empty: 0, folds: 0 }, b = document.querySelector('#board').getBoundingClientRect()
  const look = () => { if (!w.on) return; w.frames++
    for (const e of document.querySelectorAll('#board .group-body')) { const r = e.getBoundingClientRect(); if (!e.firstElementChild && r.bottom > b.top && r.top < b.bottom) w.empty++ }
    for (const e of document.querySelectorAll('#board [data-folds]')) if (e.style.height && e.style.height !== 'auto') w.folds++
    requestAnimationFrame(() => setTimeout(look, 0)) }
  requestAnimationFrame(look) }"""

serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False, mouse=True)
    d = dashboard(ctx, sw, big(), size=(1400, 860)); d.bring_to_front(); d.wait_for_timeout(1000)
    high = d.evaluate("document.querySelector('#board').scrollHeight")
    check(d.locator('#board .tc-group').count() == N and rows(d, 'g0') == K and rows(d, 'g36') == 0, f"every card there, the rows of those far away not ({rows(d, 'g0')}, {rows(d, 'g36')})")
    n = d.evaluate("document.querySelectorAll('*').length")
    check(n < 4500, f'the page light ({n} elements)')

    # ---------- scrolled about
    b = box(d, '#board'); d.mouse.move(b['x'] + 300, b['y'] + 300)
    d.evaluate(WATCH)
    for _ in range(30): d.mouse.wheel(0, 500); d.wait_for_timeout(16)
    d.wait_for_timeout(500); w = d.evaluate('() => { w.on = false; return w }')
    check(top(d) > 8000 and rows(d, 'g36') == K and rows(d, 'g0') == 0, f"scrolled to the end: the last cards' rows there, the first's out ({top(d)})")
    check(w['frames'] > 20 and w['empty'] == 0 and w['folds'] == 0, f'no empty card in sight, nothing unfolding, on the way ({w})')
    now = d.evaluate("document.querySelector('#board').scrollHeight")
    check(abs(now - high) < 60, f'the board as high as it was thought ({high} -> {now})')
    top(d, 0); d.wait_for_timeout(300)
    check(rows(d, 'g0') == K, 'and back')

    # ---------- the search's way to a folder in a card far away
    d.keyboard.press('Control+f'); d.keyboard.type('Deep folder'); d.wait_for_timeout(400); d.keyboard.press('Enter')
    inside = "(() => { const e = document.querySelector('.item[data-id=deep]'), b = document.querySelector('#board').getBoundingClientRect(); if (!e) return false; const r = e.getBoundingClientRect(); return r.top >= b.top && r.top < b.bottom })()"
    check(until(lambda: d.evaluate("!!document.querySelector('.item[data-id=deep].corecat-flash')"), 4), "the search: a folder in a card out of sight, flashed")
    check(until(lambda: d.evaluate(inside), 4), 'and scrolled to')
    d.wait_for_timeout(2500); check(d.evaluate(inside), 'it stays in sight')
    d.keyboard.press('Escape'); d.keyboard.press('Escape'); d.wait_for_timeout(300)

    # ---------- rows picked, scrolled away
    top(d, 0); d.wait_for_timeout(400)
    for k in ('l0-1', 'l0-3'): d.click(f'.link-row[data-key="{k}"]', modifiers=['Shift'])
    check(picked(d) == ['l0-1', 'l0-3'], f'two picked ({picked(d)})')
    top(d, 9000); d.wait_for_timeout(400)
    check(rows(d, 'g0') == K and rows(d, 'g1') == 0, "scrolled away: that card's rows kept, its neighbour's out")
    far = d.evaluate("""() => { const b = document.querySelector('#board').getBoundingClientRect(); return [...document.querySelectorAll('#board .link-row')].find((r) => { const t = r.getBoundingClientRect(); return t.top > b.top + 120 && t.bottom < b.bottom - 200 }).dataset.key }""")
    d.click(f'.link-row[data-key="{far}"]', modifiers=['Shift']); d.wait_for_timeout(150)
    check(picked(d) == ['l0-1', 'l0-3'], f'a row of another card isn\'t picked with them ({picked(d)})')

    # ---------- carried to a card reached by scrolling
    top(d, 0); d.wait_for_timeout(400)
    r = box(d, '.link-row[data-key="l0-1"]'); x, y = r['x'] + 60, r['y'] + 12
    d.mouse.move(x, y); d.mouse.down(); d.mouse.move(x + 8, y + 8, steps=4); d.wait_for_timeout(200)
    for _ in range(12): d.mouse.wheel(0, 500); d.wait_for_timeout(40)
    d.wait_for_timeout(500)
    to = d.evaluate("""() => { const b = document.querySelector('#board').getBoundingClientRect(); for (const g of document.querySelectorAll('#board .tc-group')) for (const r of g.querySelectorAll('.link-row')) { const t = r.getBoundingClientRect(); if (t.top > b.top + 250 && t.top < b.top + 400 && !r.closest('.corecat-lifted')) return { g: g.dataset.id, x: t.left + 80, y: t.top + 13 } } }""")
    d.mouse.move(to['x'], to['y'], steps=12); d.wait_for_timeout(500); d.mouse.up()
    check(until(lambda: {'l0-1', 'l0-3'} <= set(ids(d, to['g']))) and len(ids(d, 'g0')) == K - 2, f"both dropped in {to['g']}, reached by scrolling")
    at = [i for i, k in enumerate(ids(d, to['g'])) if k in ('l0-1', 'l0-3')]
    check(len(at) == 2 and at[1] == at[0] + 1 and 0 < at[0] < K, f'where it was pointed ({at})')
    d.wait_for_timeout(600); d.keyboard.press('Control+z')
    check(until(lambda: len(ids(d, 'g0')) == K and ids(d, 'g0')[1] == 'l0-1'), 'undone')

    # ---------- picked, scrolled away, deleted
    d.keyboard.press('Escape'); top(d, 0); d.wait_for_timeout(400)
    for k in ('l0-5', 'l0-6'): d.click(f'.link-row[data-key="{k}"]', modifiers=['Shift'])
    top(d, 9000); d.wait_for_timeout(300); d.keyboard.press('Delete')
    yes = d.locator('[role=dialog] button, [role=alertdialog] button').last
    d.wait_for_timeout(400)
    if yes.count(): yes.click()
    check(until(lambda: len(ids(d, 'g0')) == K - 2 and 'l0-5' not in ids(d, 'g0')), 'Delete: those picked out of sight')
    d.keyboard.press('Control+z'); check(until(lambda: len(ids(d, 'g0')) == K), 'undone')

    # ---------- a box, then another with Ctrl far below (the board doesn't scroll along with a box, as ever)
    def draw(key=None):
        a, c = (box(d, f'.col[data-col="{i}"]') for i in (0, 1))
        x = (a['x'] + a['width'] + c['x']) / 2
        if key: d.keyboard.down(key)
        d.mouse.move(x, b['y'] + 60); d.mouse.down(); d.mouse.move(x + 60, b['y'] + 200, steps=5); d.mouse.move(x + 60, b['y'] + b['height'] - 4, steps=5)
        d.mouse.up(); d.wait_for_timeout(300)
        if key: d.keyboard.up(key)
        return set(d.evaluate("[...document.querySelectorAll('.tc-group[data-picked]')].map((e) => e.dataset.id)"))
    d.keyboard.press('Escape'); top(d, 0); d.wait_for_timeout(400)
    first = draw(); top(d, 9000); d.wait_for_timeout(300); both = draw('Control')
    check('g1' in first and first < both and all(int(g[1:]) % 4 == 1 for g in both), f'a box, then another far below with Ctrl: those out of sight still picked ({first}, {both})')
    d.keyboard.press('Escape')

    # ---------- a note being written, scrolled away
    top(d, 0); d.wait_for_timeout(400); d.hover('.tc-group[data-id="g2"]'); d.click('.tc-group[data-id="g2"] .node-tools button:nth-of-type(3)')
    d.wait_for_timeout(500); d.keyboard.type('half a ')
    d.mouse.move(b['x'] + 300, b['y'] + 300)
    for _ in range(14): d.mouse.wheel(0, 500); d.wait_for_timeout(16)
    d.wait_for_timeout(300)
    check(rows(d, 'g1') == 0 and d.locator('.tc-group[data-id="g2"] .note-edit').count() == 1, 'a note being written, its card out of sight: still there')
    d.keyboard.type('thought'); d.keyboard.press('Control+Enter')
    check(until(lambda: find(d, 'g2')['note'] == 'half a thought'), f"written on, and kept ({find(d, 'g2')['note']!r})")

    # ---------- folded and unfolded, to a small board and back
    top(d, 0); d.wait_for_timeout(400); d.click('.tc-group[data-id="g0"] .collapse-btn'); d.wait_for_timeout(600)
    check(d.locator('.tc-group[data-id="g0"] .group-body').count() == 0, 'folded')
    d.click('.tc-group[data-id="g0"] .collapse-btn'); d.wait_for_timeout(600)
    check(rows(d, 'g0') == K, 'unfolded')
    d.click('.ws-item:has-text("Small")'); d.wait_for_timeout(900)
    check(all(rows(d, f's{i}') == 6 for i in range(12)), 'a small board: all of it in the page')
    d.click('.ws-item:has-text("Big")'); d.wait_for_timeout(1200)
    check(rows(d, 'g0') == K and rows(d, 'g36') == 0, 'and back to the big one')

    # ---------- a phone's width
    d.set_viewport_size({'width': 390, 'height': 844}); d.wait_for_timeout(700)
    est = d.evaluate("document.querySelector('#board').scrollHeight"); d.evaluate(WATCH)
    for y in range(0, 12000, 400): top(d, y); d.wait_for_timeout(16)
    w = d.evaluate('() => { w.on = false; return w }')
    check(w['empty'] == 0, f'a phone: no empty card in sight ({w})')
    check(abs(d.evaluate("document.querySelector('#board').scrollHeight") - est) < 200, 'as high as thought')
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()
done()
