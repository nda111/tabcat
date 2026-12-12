"""Scrolling with give, sideways (corecat scroll-feel, axis x): the category bar, with more tabs than fit. The wheel's up and down move it
sideways; past an end it pulls the bar a little and it springs back; a slim bar along its bottom (not the browser's), shown over it and
dragged to scroll; a finger swipes it; a tab is still clicked and dragged as before. Without more than fit: no bar. (1.x's
test_scroll_feel, its wheel, bounce, thumb and touch checks, on the row that scrolls sideways in 2.0; 1.x's board scrolled with give
both ways, which corecat's scroll-feel doesn't yet do: 24_v2_drag_scroll_icons_result.md)"""
from common import *
from harness import _ENV

CATS = [C(f'Cat{i}', [G(f'G{i}', [L(f'l{i}')])]) for i in range(24)]
WS = [W('Home', CATS), W('Few', [C('One', [G('Og', [L('o1')])])])]
BAR = "document.querySelector('#cat-bar')"
PULLX = "() => { window.__px = []; const e = document.querySelector('#cat-bar'); (function f() { __px.push(parseFloat((e.style.translate || '0 0').split(' ')[0]) || 0); if (__px.length < 100) requestAnimationFrame(f) })() }"

serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS, size=(900, 600))
    left = lambda: d.evaluate(f'{BAR}.scrollLeft')
    room = d.evaluate(f'{BAR}.scrollWidth - {BAR}.clientWidth')
    check(room > 200 and d.evaluate(f'getComputedStyle({BAR}).scrollbarWidth') == 'none', f"more tabs than fit: the bar scrolls sideways, without the browser's bar ({room}px)")
    b = d.locator('#cat-bar').bounding_box()
    bx, by = b['x'] + b['width'] / 2, b['y'] + b['height'] / 2
    cdp = ctx.new_cdp_session(d)
    wheel = lambda dx, dy: cdp.send('Input.dispatchMouseEvent', {'type': 'mouseWheel', 'x': bx, 'y': by, 'deltaX': dx, 'deltaY': dy})

    # the wheel's up and down: sideways
    d.mouse.move(bx, by); time.sleep(.2)
    wheel(0, 200); time.sleep(.6)
    check(left() > 100, f'the wheel turned down over the bar scrolls it sideways ({left()})')
    thumb = d.locator('.cat-bar-box > .corecat-thumb')
    tb = thumb.bounding_box()
    check(thumb.get_attribute('data-axis') == 'x' and thumb.is_visible() and tb and abs(tb['y'] + tb['height'] - (b['y'] + b['height'])) < 2 and tb['width'] > tb['height'],
          f'its slim bar lies along its bottom ({tb})')

    # past the left end: pulled, and back
    d.evaluate(f'{BAR}.scrollLeft = 0'); time.sleep(.4)
    d.evaluate(PULLX)
    for _ in range(6): wheel(0, -40); time.sleep(.016)
    time.sleep(1.6)
    px = d.evaluate('__px')
    check(8 < max(px) <= 110 and px[-1] == 0, f'the wheel past the left end pulls the bar (at most 110px) and it springs back ({max(px)})')
    # a turn of the wheel past the right end bounces off it
    d.evaluate(f'{BAR}.scrollLeft = 1e5'); time.sleep(.4)
    d.evaluate(PULLX)
    wheel(0, 300); time.sleep(1.6)
    px = d.evaluate('__px')
    check(min(px) < -5 and px[-1] == 0, f'a turn of the wheel past the right end bounces off it ({min(px)})')
    # the wheel's own sideways turn too
    d.evaluate(f'{BAR}.scrollLeft = 0'); time.sleep(.4)
    for _ in range(5): wheel(60, 0); time.sleep(.016)
    time.sleep(.5)
    check(left() > 100, f"the wheel's sideways turn scrolls it ({left()})")

    # the bar dragged: scrolls it
    d.evaluate(f'{BAR}.scrollLeft = 0'); time.sleep(.3)
    d.mouse.move(bx, by); time.sleep(.3)
    tb = thumb.bounding_box()
    d.mouse.move(tb['x'] + 10, tb['y'] + tb['height'] / 2); d.mouse.down()
    d.mouse.move(tb['x'] + 400, tb['y'] + tb['height'] / 2, steps=6); d.mouse.up(); time.sleep(.3)
    check(left() > 200, f'dragging its bar scrolls it ({left()})')
    # away from the bar, a moment later, it fades
    d.mouse.move(bx, b['y'] + 300); time.sleep(1.5)
    check(thumb.evaluate('e => getComputedStyle(e).opacity') == '0', f"away from it, its bar fades ({thumb.evaluate('e => getComputedStyle(e).opacity')})")

    # a tab scrolled into view: clicked, it opens; dragged, it's put in order
    d.evaluate(f'{BAR}.scrollLeft = 1e5'); time.sleep(.4)
    d.click('.cat-tab[data-id="Cat22"]')
    check(until(lambda: d.evaluate("document.querySelector('#board').dataset.parent") == 'Cat22'), 'a tab scrolled into view opens when clicked')
    s_, t_ = d.locator('.cat-tab[data-id="Cat23"]').bounding_box(), d.locator('.cat-tab[data-id="Cat21"]').bounding_box()
    sx, sy, tx, ty = s_['x'] + 10, s_['y'] + s_['height'] / 2, t_['x'] + 4, t_['y'] + t_['height'] / 2
    d.mouse.move(sx, sy); d.mouse.down()
    for i in range(1, 13): d.mouse.move(sx + (tx - sx) * i / 12, sy + (ty - sy) * i / 12); d.wait_for_timeout(16)
    for k in range(3): d.mouse.move(tx + k % 2, ty); d.wait_for_timeout(40)
    d.mouse.up()
    order = lambda: [c['id'] for c in find(d, 'Home')['categories']][-3:]
    check(until(lambda: order() == ['Cat23', 'Cat21', 'Cat22']), f'and dragged, put in order ({order()})')

    # a workspace whose tabs fit: nothing to scroll, no bar
    d.click('.ws-item[data-id="Few"]')
    until(lambda: d.evaluate("document.querySelector('#board').dataset.parent") == 'One')
    time.sleep(.3)
    check(d.evaluate(f'{BAR}.scrollWidth - {BAR}.clientWidth') <= 1 and thumb.evaluate('e => e.hidden'), 'tabs that fit: no bar')
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()

    # a phone (a touch screen, without the extension, the data in IndexedDB): a finger swipes the bar sideways; past its left end it
    # pulls it, and it springs back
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
    until(lambda: d.locator('.cat-tab[data-id="Cat0"]').count())
    left = lambda: d.evaluate(f'{BAR}.scrollLeft')
    b = d.locator('#cat-bar').bounding_box()
    by = b['y'] + b['height'] / 2
    cdp = ph.new_cdp_session(d)
    touch = lambda kind, x, y: cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind == 'touchEnd' else [{'x': x, 'y': y}]})
    touch('touchStart', 330, by)
    for i in range(1, 11): touch('touchMove', 330 - i * 25, by); time.sleep(.016)
    touch('touchEnd', 0, 0); time.sleep(.8)
    check(left() > 100, f'phone: a finger swipes it sideways ({left()})')
    d.evaluate(f'{BAR}.scrollLeft = 0'); time.sleep(.4)
    d.evaluate(PULLX)
    touch('touchStart', 60, by)
    for i in range(1, 11): touch('touchMove', 60 + i * 20, by); time.sleep(.016)
    touch('touchEnd', 0, 0); time.sleep(1.4)
    px = d.evaluate('__px')
    check(max(px) > 8 and px[-1] == 0, f'phone: past the left end the finger pulls it, and it springs back ({max(px)})')
    check(not errors, f'phone: no page errors {errors}')
    browser.close()
done()
