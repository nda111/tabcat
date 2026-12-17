"""The board's motion, as 1.x's (16_v2_motion_account.md section 2, 20_v2_motion_result.md): links put in another order glide to their
places, a group or folder folded shrinks (unfolded: grows), a link taken out shrinks away, a group to another column glides there,
another category fades in over the last, and the search dock springs open. The sidebar folds to a rail of its icons as 1.x's, its
rows gliding (18_v2_sidebar_rail.md, corecat's lib/fold); on a phone the drawer follows the finger and the system's Back closes only what's over the board
(17_v2_drawer_back.md). Each is seen in the first frames after it: something
moved by a transform, or a height between where it was and where it goes. On a computer, and on a phone (390px, a touch screen: a
browser context of its own, without the extension, its data put in the dashboard's database)."""
from common import *
from harness import _ENV

SAMPLER = """([sel, what]) => new Promise((ok) => {
  // (each frame for a while: the largest move by a transform among `sel`, or the heights of the first `sel`)
  const out = [], t0 = performance.now()
  const f = () => {
    const els = [...document.querySelectorAll(sel)]
    if (what === 'moved') out.push(Math.max(0, ...els.map((e) => { const m = new DOMMatrix(getComputedStyle(e).transform); return Math.hypot(m.e, m.f) + Math.abs(1 - m.a) * 100 })))
    else out.push(els[0] ? els[0].getBoundingClientRect()[what] : 0)
    if (performance.now() - t0 < 700) requestAnimationFrame(f); else ok(out)
  }
  requestAnimationFrame(f)
})"""


def watch(d, sel, what, act):
    """Starts looking at `sel` each frame, does `act`, and gives back what was seen"""
    d.evaluate("([s, w]) => { window.__p = (" + SAMPLER + ")([s, w]) }", [sel, what])
    act()
    return d.evaluate('window.__p')


def between(heights):
    """Some frame's height strictly between the first and the last one's (on its way)"""
    a, b = heights[0], heights[-1]
    lo, hi = min(a, b), max(a, b)
    return hi - lo > 10 and any(lo + 2 < h < hi - 2 for h in heights)


WS = [W('Home', [C('General', [G('A', [L('c', name='c'), L('b', name='b'), L('a', name='a'), F('Fo', [L('f1')])], 0), G('B', [L('b1')], 1), G('Cc', [L('c1')], 0)]),
                 C('Other', [G('O', [L('o1')])])])]


def checks(d, where, tap):
    press = (lambda sel: d.tap(sel)) if tap else (lambda sel: d.click(sel))
    d.wait_for_timeout(400)
    # sorted by name: the rows glide to their new places
    press('.tc-group[data-id="A"] [aria-label="More"]')
    item = d.get_by_role('menuitem', name='Sort by name')
    item.wait_for()
    seen = watch(d, '.tc-group[data-id="A"] .item', 'moved', lambda: item.click())
    check(max(seen) > 3 and seen[-1] < 1, f'{where}: sorted, the rows glide (largest move {max(seen):.0f}px, at the end {seen[-1]:.1f})')
    order = d.locator('.tc-group[data-id="A"] .items').first.evaluate("e => [...e.children].map(x => x.dataset.id).filter(x => 'abc'.includes(x)).join('')")
    check(order == 'abc', f'{where}: in order ({order})')
    d.wait_for_timeout(500)

    # a group folded: its body shrinks; unfolded: grows
    seen = watch(d, '.tc-group[data-id="A"] [data-folds]', 'height', lambda: press('.tc-group[data-id="A"] .collapse-btn'))
    check(between(seen) and seen[-1] < 1, f'{where}: a group folded shrinks ({[round(h) for h in seen[:12]]})')
    d.wait_for_timeout(300)
    seen = watch(d, '.tc-group[data-id="A"] [data-folds]', 'height', lambda: press('.tc-group[data-id="A"] .collapse-btn'))
    check(between(seen) and seen[-1] > 20, f'{where}: unfolded, it grows ({[round(h) for h in seen[:12]]})')
    d.wait_for_timeout(400)

    # a folder too
    seen = watch(d, '.item[data-id="Fo"] [data-folds]', 'height', lambda: press('.item[data-id="Fo"] .folder-head'))
    check(between(seen) and seen[-1] < 1, f'{where}: a folder folded shrinks ({[round(h) for h in seen[:12]]})')
    d.wait_for_timeout(400)

    # a link deleted: shrinks away, and is no longer one of the list's on its way
    # (a long press on a phone: not driven here)
    if not tap:
        d.locator('.item[data-id="c"] .link-row').click(button='right')
        d.get_by_role('menuitem', name='Move to trash').click()
        check(until(lambda: d.locator('.tc-group[data-id="A"] li.leaving').count() == 1, 1, 0.02) and d.locator('[data-id="c"]').count() == 0, f'{where}: a link deleted shrinks away (and is no longer the list\'s)')
        check(until(lambda: d.locator('.tc-group[data-id="A"] li.leaving').count() == 0), f'{where}: then it\'s gone')
        d.keyboard.press('Control+z')
        until(lambda: d.locator('.item[data-id="c"]').count() == 1)
        d.wait_for_timeout(400)

        # fewer columns: the cards of the column gone glide to theirs
        while int(d.locator('.col-ctl [role=spinbutton]').get_attribute('aria-valuenow')) > 2:
            d.click('[aria-label="Fewer columns"]'); d.wait_for_timeout(100)
        d.wait_for_timeout(500)
        seen = watch(d, '#board .tc-group[data-id="B"]', 'moved', lambda: d.click('[aria-label="Fewer columns"]'))
        check(max(seen) > 3, f'{where}: fewer columns, the card of the column gone glides to its new one (largest move {max(seen):.0f}px)')
        d.wait_for_timeout(400)

    # another category: the board fades over (a copy of the last fading out)
    d.evaluate("""(() => { const r = document.querySelector('#board .tc-group').getBoundingClientRect(); window.__before = [r.x, r.y]; window.__copyAt = null; window.__fades = 0
      new MutationObserver((ms) => { for (const m of ms) for (const n of m.addedNodes) if (n.dataset && 'fading' in n.dataset) {
        window.__fades++; const g = n.querySelector('.tc-group'); if (g && !window.__copyAt) { const c = g.getBoundingClientRect(); window.__copyAt = [c.x, c.y] } } }).observe(document.body, { childList: true, subtree: true }) })()""")
    press('.cat-tab[data-id="Other"]')
    check(until(lambda: d.evaluate('window.__fades') >= 1, 2), f'{where}: another category: the board fades over the last')
    at, was = d.evaluate('window.__copyAt'), d.evaluate('window.__before')
    check(at is not None and abs(at[0] - was[0]) <= 1 and abs(at[1] - was[1]) <= 1, f"{where}: the fading copy where the cards were, not moved (by the board's padding) ({at} / {was})")
    check(until(lambda: d.locator('.tc-group[data-id="O"]').count() == 1), f'{where}: and is the other one')
    press('.cat-tab[data-id="General"]')
    d.wait_for_timeout(400)

    # the search dock springs open: wider each first frame, past its width, then back
    d.evaluate("""() => { const e = document.querySelector('.search-dock'), out = [], t0 = performance.now()
      const f = () => { out.push(e.getBoundingClientRect().width); if (performance.now() - t0 < 700) requestAnimationFrame(f) }
      requestAnimationFrame(f); window.__widths = out }""")
    press('.search-field')
    d.wait_for_timeout(800)
    widths = d.evaluate('window.__widths')
    end = widths[-1]
    check(any(48 < w_ < end - 2 for w_ in widths) and end > 150, f'{where}: search opens growing ({[round(x) for x in widths[:10]]} … {end:.0f})')
    check(max(widths) > end + 1, f'{where}: and springs past its width before settling (largest {max(widths):.0f}, then {end:.0f})')
    d.keyboard.press('Escape')
    check(until(lambda: d.locator('.search-dock').bounding_box()['width'] < 60), f'{where}: closed again')



FRAMES = """([sel, ms]) => { window.__f = new Promise((ok) => {
  // (each frame for a while: each of `sel`'s first elements' box, its translate (a glide) and opacity)
  const out = [], t0 = performance.now()
  const f = () => {
    out.push(sel.map((s) => { const e = document.querySelector(s); if (!e || !e.getClientRects().length) return null
      const r = e.getBoundingClientRect(), c = getComputedStyle(e); return { x: r.x, y: r.y, w: r.width, tr: c.translate === 'none' ? '' : c.translate, o: +c.opacity } }))
    if (performance.now() - t0 < ms) requestAnimationFrame(f); else ok(out)
  }
  requestAnimationFrame(f)
}) }"""


def frames(d, sel, act, ms=700):
    """Each frame after `act`: for each selector, its first element's box, translate and opacity (None: not shown)"""
    d.evaluate(FRAMES, [sel, ms])
    act()
    return d.evaluate('window.__f')


def rail(d):
    """A computer: the sidebar folds to a 56px rail as 1.x's (18_v2_sidebar_rail.md, corecat's lib/fold): its words fade at once as it starts to
    narrow, then its rows, square now, glide up to where the rail has them (the Workspaces heading gone), the panel button gliding onto
    the logo, fading; every icon where it was across; a + at the list's end; a workspace's tooltip beside it; opened again, the rows
    gliding back, the heading surfacing"""
    icon = lambda: d.locator('.ws-item[data-id="Home"] .sym-slot').bounding_box()
    before = icon()
    sel = ['#ws-panel', '.ws-item[data-id="Home"]', '.ws-item[data-id="Home"] .name', '#sidebar .brand .panel-toggle', '.side-title']
    seen = frames(d, sel, lambda: d.click('#sidebar .panel-toggle'))
    widths = [f[0]['w'] for f in seen]
    check(between(widths), f'the sidebar folds, gliding ({[round(x) for x in widths[:12]]})')
    check(abs(widths[-1] - 56) <= 1, f'to a 56px rail ({widths[-1]})')
    names = [f[2]['o'] for f in seen if f[2]]
    check(names and min(names) < 1 and len(names) < 8, f"its names fade at once as it starts to narrow, then they're gone ({[round(o, 2) for o in names]})")
    rows = [f[1] for f in seen]
    check(any(r['tr'] for r in rows) and rows[-1]['w'] == 36 and rows[-1]['y'] < rows[0]['y'] - 20 and any(rows[-1]['y'] + 2 < r['y'] < rows[0]['y'] - 2 for r in rows if r['w'] == 36),
          f"its rows, square, glide up to the rail's places (no heading above them) ({[round(r['y']) for r in rows[:14]]})")
    tog = [f[3] for f in seen]
    check(tog[-1]['x'] < 15 and any(15 < t['x'] < 150 and 0 < t['o'] < 1 for t in tog) and tog[-1]['o'] == 0, f"the panel button glides onto the logo, fading ({[(round(t['x']), round(t['o'], 2)) for t in tog[:14]]})")
    check(seen[-1][4] is None, 'the Workspaces heading gone')
    after = icon()
    check(abs((before['x'] + before['width'] / 2) - (after['x'] + after['width'] / 2)) <= 1, f"its icons where they were ({before['x']}, {after['x']})")
    check(d.locator('.ws-item[data-id="Home"] .name').evaluate('e => getComputedStyle(e).display') == 'none', 'the names gone')
    check(d.locator('#ws-list .rail-add').is_visible() and d.locator('#ws-list .rail-add').bounding_box()['width'] == 36, 'a + at the list\'s end')
    d.mouse.move(700, 790); d.wait_for_timeout(400)
    d.hover('.ws-item[data-id="Home"]')
    ok = until(lambda: d.evaluate("!!document.querySelector('[data-tooltip]')?.matches(':popover-open')"), 1.5)
    tip, r = d.locator('[data-tooltip]').bounding_box(), d.locator('#ws-panel').bounding_box()
    check(ok and d.inner_text('[data-tooltip]').startswith('Home') and abs(tip['x'] - (r['x'] + r['width'] + 6)) <= 2, f"a workspace's tooltip: its name, beside the rail ({tip}, {r})")
    seen = frames(d, sel, lambda: d.click('.rail-open'))
    widths, rows = [f[0]['w'] for f in seen], [f[1] for f in seen]
    check(between(widths) and widths[-1] > 200, f'opened again by the logo, gliding ({[round(x) for x in widths[:12]]})')
    check(any(r['tr'] for r in rows) and any(rows[0]['y'] + 2 < r['y'] < rows[-1]['y'] - 2 for r in rows), f"its rows glide back down ({[round(r['y']) for r in rows[:14]]})")
    heads = [f[4]['o'] for f in seen if f[4]]
    check(heads and heads[0] < .5 and heads[-1] == 1, f'the heading surfaces ({[round(o, 2) for o in heads[:10]]})')
    d.hover('.rail-shut'); d.wait_for_timeout(900)
    check(not d.evaluate("!!document.querySelector('[data-tooltip]')?.matches(':popover-open')") and d.get_attribute('.rail-shut', 'title') is None, 'no tooltip on the logo')
    seen = watch(d, '#ws-panel', 'width', lambda: d.click('.rail-shut'))
    check(between(seen) and abs(seen[-1] - 56) <= 1, f'open, the logo folds it too ({[round(x) for x in seen[:12]]})')
    d.click('.rail-open'); until(lambda: d.locator('#ws-panel').bounding_box()['width'] > 200)


def drawer(d):
    """A phone: the drawer follows a finger dragged from the left, stays open let go past halfway; Back closes only it (and the
    search, and a dialog), the page the same"""
    cdp = d.context.new_cdp_session(d)
    touch = lambda kind, x, y: cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind == 'touchEnd' else [{'x': x, 'y': y}]})
    url = d.url
    touch('touchStart', 10, 420)
    for x in range(20, 150, 10): touch('touchMove', x, 422); d.wait_for_timeout(16)
    box = d.locator('.drawer-box').bounding_box()
    touch('touchEnd', 0, 0)
    check(not box or box['x'] <= -box['width'] + 1, f"from the screen's edge, the drawer stays ({box and box['x']})")
    d.wait_for_timeout(300)
    touch('touchStart', 45, 420) # (not at the screen's edge: a swipe from there is Android's Back, the drawer leaves it alone)
    for x in range(55, 185, 10): touch('touchMove', x, 422); d.wait_for_timeout(16)
    box = d.locator('.drawer-box').bounding_box()
    check(box and -box['width'] + 100 < box['x'] < -20, f"the drawer follows the finger (its left {box and box['x']:.0f} for a finger at 175)")
    for x in range(185, 295, 15): touch('touchMove', x, 424); d.wait_for_timeout(16)
    touch('touchEnd', 0, 0)
    check(until(lambda: d.locator('[data-drawer]').count() == 1 and abs(d.locator('.drawer-box').bounding_box()['x']) < 1, 2), 'let go past halfway: open')
    d.wait_for_timeout(300)
    d.evaluate('history.back()')
    check(until(lambda: d.locator('[data-drawer]').count() == 0, 2) and d.url == url, f'Back: the drawer closed, the page the same ({d.url})')
    d.wait_for_timeout(500)
    # the search
    d.tap('.search-field')
    until(lambda: d.locator('[data-search=open]').count() == 1)
    d.wait_for_timeout(400)
    d.evaluate('history.back()')
    check(until(lambda: d.locator('[data-search=open]').count() == 0, 2) and d.url == url, 'Back: the search closed, the page the same')
    d.wait_for_timeout(500)
    # a dialog
    d.tap('.tc-group[data-id="A"] [aria-label="Add a link"]')
    until(lambda: d.locator('#editor').is_visible())
    d.wait_for_timeout(400)
    d.evaluate('history.back()')
    check(until(lambda: not d.locator('#editor').is_visible(), 2) and d.url == url and d.locator('[data-ready]').count() == 1, 'Back: the dialog closed, the page the same')


serve(site='web')
with sync_playwright() as p:
    # a computer
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS)
    checks(d, 'computer', tap=False)
    rail(d)
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()

    # a phone: touch, 390px wide
    browser = p.chromium.launch(headless=False, env=_ENV, executable_path=str(CHROMES[-1]) if CHROMES else None, args=['--headless=new'])
    ph = browser.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, device_scale_factor=2)
    d = ph.new_page()
    errors = []
    d.on('pageerror', lambda e: errors.append(str(e)))
    d.goto(URL)
    d.wait_for_selector('[data-ready]', timeout=15000)
    d.evaluate("""(ws) => new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const tx = r.result.transaction('kv', 'readwrite'), s = tx.objectStore('kv');
        const q = s.get('doc'); q.onsuccess = () => { const doc = q.result; doc.workspaces = ws; s.put(doc, 'doc') }; tx.oncomplete = () => ok() } })""", WS)
    d.evaluate("localStorage.setItem('tabcat:noExtension', '1'); localStorage.setItem('tabcat:ui', JSON.stringify({ workspace: 'Home', categories: {}, sidebar: true, tabsPanel: true }))")
    d.reload(); d.wait_for_selector('[data-ready]')
    check(until(lambda: d.locator('.columns.narrow .tc-group[data-id="A"]').count() == 1), 'phone: the narrow board, with the data')
    checks(d, 'phone', tap=True)
    drawer(d)
    check(not errors, f'phone: no page errors {errors}')
    browser.close()
done()
