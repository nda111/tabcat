# Moved to another category or workspace: a card dropped on another category's tab flies into that tab (which bumps as
# it lands), rather than just going; undone, it flies back out of the tab into its place. A category dropped on
# another workspace flies into it in the sidebar the same way.
from harness import *

ws = workspace('Trip', [group('A', [link('a')]), group('B', [link('b')], column=1)])
ws['categories'].append({'id': 'Trip-d', 'type': 'category', 'name': 'D', 'groups': [group('Z', [link('z')])]})
other = workspace('Other', [group('O', [link('o')])])
WATCH = '''() => { window.__seen = { travel: 0, back: 0 }; const t0 = performance.now();
  (function f() { if (document.querySelector('.traveling')) __seen.travel++;
    const g = document.querySelector('#board .group[data-id="A"]');
    if (g && g.getAnimations().some(a => (a.effect.getKeyframes()[0].transform || '').includes('translate'))) __seen.back++;
    if (performance.now() - t0 < 4000) requestAnimationFrame(f); })(); }'''

def drag(d, src, dst):
    s, t = d.locator(src).bounding_box(), d.locator(dst).bounding_box()
    sx, sy, tx, ty = s['x'] + 12, s['y'] + s['height'] / 2, t['x'] + t['width'] / 2, t['y'] + t['height'] / 2
    d.mouse.move(sx, sy); d.mouse.down()
    for i in range(1, 21): d.mouse.move(sx + (tx - sx) * i / 20, sy + (ty - sy) * i / 20); d.wait_for_timeout(16)
    for k in range(3): d.mouse.move(tx + k % 2, ty); d.wait_for_timeout(60)
    d.mouse.up()

serve()
errors = []
with sync_playwright() as p:
    ctx, sw = launch(p)
    d = dashboard(ctx, errors)
    sw.evaluate("(w)=>chrome.storage.local.get('tabcat').then(r=>{const s=r.tabcat; s.workspaces.push(w); return chrome.storage.local.set({tabcat:s})})", other)
    seed(sw, d, ws)
    d.evaluate(WATCH)
    drag(d, '#board .group[data-id="A"] .group-head .name', '#cat-bar .cat-tab[data-id="Trip-d"]')
    where = lambda: sw.evaluate("chrome.storage.local.get('tabcat').then(r => r.tabcat.workspaces.find(w => w.id === 'Trip').categories.map(c => c.groups.map(g => g.id)))")
    until(lambda: 'A' in where()[1], 5); time.sleep(1)
    check('A' in where()[1], f'dropped on the other category\'s tab: moved there ({where()})')
    check(d.evaluate('__seen.travel') > 3, f"flying into the tab, rather than just gone ({d.evaluate('__seen.travel')} frames)")
    check(not d.locator('.traveling').count(), 'and gone once there')
    d.evaluate(WATCH)
    d.keyboard.press('Control+z')
    until(lambda: 'A' in where()[0], 5); time.sleep(1)
    check('A' in where()[0], 'undone: back')
    check(d.evaluate('__seen.back') > 3, f"flying back out of the tab into its place ({d.evaluate('__seen.back')} frames)")
    # held over the other category's tab a moment while dragging: it opens, and the card goes where it's dropped there
    s_ = d.locator('#board .group[data-id="A"] .group-head .name').bounding_box(); t_ = d.locator('#cat-bar .cat-tab[data-id="Trip-d"]').bounding_box()
    sx, sy, tx, ty = s_['x'] + 12, s_['y'] + s_['height'] / 2, t_['x'] + t_['width'] / 2, t_['y'] + t_['height'] / 2
    d.mouse.move(sx, sy); d.mouse.down()
    for i in range(1, 21): d.mouse.move(sx + (tx - sx) * i / 20, sy + (ty - sy) * i / 20); d.wait_for_timeout(16)
    filling = False
    for k in range(25):
        d.mouse.move(tx + k % 2, ty); d.wait_for_timeout(60)
        filling = filling or d.evaluate("!!document.querySelector('#cat-bar .cat-tab.spring')")
    opened = d.evaluate("document.querySelector('#board').dataset.parent")
    check(filling and opened == 'Trip-d', f'held over its tab: it fills, then the category opens, the drag still going ({filling}, {opened})')
    z = d.locator('#board .group[data-id="Z"]').bounding_box()
    zx, zy = z['x'] + z['width'] + 30, z['y'] + 20  # (the next column, beside Z)
    for i in range(1, 16): d.mouse.move(tx + (zx - tx) * i / 15, ty + (zy - ty) * i / 15); d.wait_for_timeout(16)
    for k in range(3): d.mouse.move(zx + k % 2, zy); d.wait_for_timeout(60)
    d.mouse.up()
    cols = lambda: sw.evaluate("chrome.storage.local.get('tabcat').then(r => Object.fromEntries(r.tabcat.workspaces.find(w => w.id === 'Trip').categories[1].groups.map(g => [g.id, g.column])))")
    until(lambda: 'A' in cols(), 5)
    check(cols().get('A') == 1, f'dropped there: in that category, in the column it was dropped in ({cols()})')
    check(not d.evaluate("document.querySelector('#drag-park')?.children.length"), 'and nothing left aside')
    d.locator('#cat-bar .cat-tab[data-id="Trip-c"]').click(); settle(d)

    # a category onto another workspace in the sidebar
    d.evaluate(WATCH)
    drag(d, '#cat-bar .cat-tab[data-id="Trip-d"]', '#ws-list .ws-item[data-id="Other"]')
    moved = lambda: sw.evaluate("chrome.storage.local.get('tabcat').then(r => r.tabcat.workspaces.find(w => w.id === 'Other').categories.map(c => c.id))")
    until(lambda: 'Trip-d' in moved(), 5); time.sleep(1)
    check('Trip-d' in moved() and d.evaluate('__seen.travel') > 3, f"a category dropped on another workspace: flies into it ({moved()}, {d.evaluate('__seen.travel')} frames)")
    check(not errors, f'no page errors {errors}')
    ctx.close()
done()
