"""tabcat's own scrolling everywhere (ui/scrolls.tsx, 28_v2_scrollbars_result.md), in a browser that draws its own scrollbars (none
should show): the workspaces and what's below them in the side panel (a ScrollArea each, the slim bar); the board, up and down with give
and the slim bar (its box clips it), sideways with no bar, the bar following another category's board, the cross-fade's copy without a
bar of its own; a note's wide code and display math, sideways with give and a slim bar along their bottom, the wheel's up and down
still the board's; the editor dialog (no bar; its note field growing, not scrolling); the Default group menu in Settings."""
from common import *

LONG = 'x = ' + ' + '.join(f'value_{i}' for i in range(60))
NOTE = f"```\n{LONG}\n```\n\n$$ {' + '.join(f'a_{{{i}}}' for i in range(80))} $$"
TALL = [G(f'T{i}', [L(f't{i}-{k}') for k in range(6)], column=0, **({'note': NOTE} if i == 1 else {})) for i in range(10)]
WIDE = [G(f'W{i}', [L(f'w{i}')], column=i) for i in range(5)]
WS = [W('Home', [C('Tall', TALL), C('Short', [G('S0', [L('s0')])]), C('Wide', WIDE)])] + [W(f'Space {i}', [C('c', [G(f'g{i}', [L(f'x{i}')])])]) for i in range(30)]
BOARD = "document.querySelector('#board')"
PULL = "() => { window.__py = []; const e = document.querySelector('#board'); (function f() { __py.push(parseFloat((e.style.translate || '0 0').split(' ')[1]) || 0); if (__py.length < 90) requestAnimationFrame(f) })() }"

serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False, bars=True)  # (the browser's own scrollbars drawn: none should show)
    d = dashboard(ctx, sw, WS, size=(900, 500))
    cdp = ctx.new_cdp_session(d)
    wheel = lambda x, y, dx, dy: cdp.send('Input.dispatchMouseEvent', {'type': 'mouseWheel', 'x': x, 'y': y, 'deltaX': dx, 'deltaY': dy})
    mid = lambda sel: (lambda b: (b['x'] + b['width'] / 2, b['y'] + b['height'] / 2))(d.locator(sel).first.bounding_box())
    check(native_bars(d) == [], f"no browser scrollbar anywhere ({native_bars(d)})")

    # the workspaces: a ScrollArea, the slim bar showing and moving
    ws = "document.querySelector('.ws-list-scroll [data-scroller]')"
    wthumb = d.locator('.ws-list-scroll > [data-scroll-thumb]')
    check(d.evaluate(f'{ws}.scrollHeight > {ws}.clientHeight') and d.locator('.ws-list-scroll #ws-list').count() == 1, 'more workspaces than fit: their list scrolls in a ScrollArea')
    x, y = mid('.ws-list-scroll'); d.mouse.move(x, y); d.wait_for_timeout(300)
    t0 = wthumb.bounding_box()['y']
    d.mouse.wheel(0, 150); d.wait_for_timeout(600)
    check(d.evaluate(f'{ws}.scrollTop') > 20 and wthumb.is_visible() and wthumb.bounding_box()['y'] > t0 + 3, f"the wheel scrolls it, tabcat's slim bar showing and moving ({d.evaluate(f'{ws}.scrollTop')})")
    check(native_bars(d, '#sidebar') == [], f"no browser scrollbar in the side panel ({native_bars(d, '#sidebar')})")
    # a workspace dragged to the list's bottom edge: the list scrolls (corecat's drag, its scroller the ScrollArea)
    d.evaluate(f'{ws}.scrollTop = 0'); d.wait_for_timeout(200)
    first = d.locator('#ws-list .ws-item').nth(1).bounding_box()
    box = d.locator('.ws-list-scroll').bounding_box()
    d.mouse.move(first['x'] + 30, first['y'] + first['height'] / 2); d.mouse.down()
    d.mouse.move(first['x'] + 30, first['y'] + 40, steps=4)
    d.mouse.move(first['x'] + 30, box['y'] + box['height'] - 8, steps=6); d.wait_for_timeout(700)
    scrolled = d.evaluate(f'{ws}.scrollTop')
    d.keyboard.press('Escape'); d.mouse.up(); d.wait_for_timeout(300)
    check(scrolled > 20, f'a workspace dragged to the bottom of the list scrolls it ({scrolled})')
    d.evaluate(f'{ws}.scrollTop = 0')

    # a short window: what's below the workspaces scrolls too (1.x's .side-bottom), with no browser bar
    d.set_viewport_size({'width': 900, 'height': 300}); d.wait_for_timeout(400)
    foot = "document.querySelector('.side-foot-scroll [data-scroller]')"
    check(d.evaluate(f'{foot}.scrollHeight > {foot}.clientHeight') and native_bars(d) == [], f"a short window: the buttons below the workspaces scroll, no browser bar ({native_bars(d)})")
    x, y = mid('.side-foot-scroll'); d.mouse.move(x, y); d.mouse.wheel(0, 200); d.wait_for_timeout(600)
    check(d.evaluate(f'{foot}.scrollTop') > 10 and d.locator('#side-settings').is_visible(), f"and the wheel brings the last of them in ({d.evaluate(f'{foot}.scrollTop')})")
    d.set_viewport_size({'width': 900, 'height': 500}); d.wait_for_timeout(400)

    # the board: up and down with give and the slim bar
    check(d.evaluate(f'{BOARD}.scrollHeight > {BOARD}.clientHeight') and d.evaluate(f'getComputedStyle({BOARD}).scrollbarWidth') == 'none', 'a tall category: the board scrolls, without the browser\'s bar')
    bthumb = d.locator('.board-box > .corecat-thumb')
    bx, by = mid('#board'); d.mouse.move(bx, by); d.wait_for_timeout(300)
    t0 = bthumb.bounding_box()['y']
    d.mouse.wheel(0, 200); d.wait_for_timeout(700)
    check(d.evaluate(f'{BOARD}.scrollTop') > 50 and bthumb.is_visible() and bthumb.bounding_box()['y'] > t0 + 3, f"the wheel scrolls the board, its slim bar showing and moving ({d.evaluate(f'{BOARD}.scrollTop')})")
    d.evaluate(f'{BOARD}.scrollTop = 0'); d.wait_for_timeout(400)
    d.evaluate(PULL)
    for _ in range(6): wheel(bx, by, 0, -40); time.sleep(.016)
    time.sleep(1.6)
    py = d.evaluate('__py')
    check(8 < max(py) <= 110 and py[-1] == 0, f'past its top the wheel pulls the board, and it springs back ({max(py):.0f})')
    check(native_bars(d) == [], f'no browser scrollbar ({native_bars(d)})')
    # a box drawn on the board still picks cards (the board's box, not the board, holds the bar)
    g0 = d.locator('#board .tc-group[data-id="T0"]').bounding_box()
    d.mouse.move(g0['x'] + g0['width'] + 40, g0['y'] - 6); d.mouse.down(); d.mouse.move(g0['x'] + 20, g0['y'] + 30, steps=6); d.mouse.up()
    check(until(lambda: d.locator('#board .tc-group[data-picked]').count() >= 1, 3), 'a box drawn on the board picks the cards it covers')
    # (Esc: the focused list's picks go first, then the board's; with cards picked, their notes are still: 1.x's select mode)
    until(lambda: d.keyboard.press('Escape') or not d.locator('#board .tc-group[data-picked]').count(), 3)

    # a note's wide code and math: sideways with give and a slim bar along their bottom; the wheel's up and down: the board's
    until(lambda: d.locator('.note-x > .math.display mjx-container').count() == 1, 15)
    pre = d.locator('.note-x > pre')
    check(pre.count() == 1 and d.locator('.note-x > .math.display').count() == 1, 'the code and the display math are each in a box of their own')
    d.evaluate("document.querySelector('.note-x > pre').scrollIntoView({block: 'center'})"); d.wait_for_timeout(300)
    PRE = "document.querySelector('.note-x > pre')"
    check(d.evaluate(f'{PRE}.scrollWidth > {PRE}.clientWidth') and native_bars(d) == [], f"wider than the card, with no browser bar ({native_bars(d)})")
    px, py_ = mid('.note-x > pre'); d.mouse.move(px, py_); d.wait_for_timeout(300)
    top = d.evaluate(f'{BOARD}.scrollTop')
    d.mouse.wheel(0, 120); d.wait_for_timeout(600)
    check(d.evaluate(f'{PRE}.scrollLeft') == 0 and d.evaluate(f'{BOARD}.scrollTop') != top, f"the wheel's up and down over it scrolls the board, not the code ({d.evaluate(f'{PRE}.scrollLeft')}, {top} → {d.evaluate(f'{BOARD}.scrollTop')})")
    px, py_ = mid('.note-x > pre'); d.mouse.move(px, py_); d.wait_for_timeout(300)
    pthumb = d.locator('.note-x:has(> pre) > .corecat-thumb')
    x0 = pthumb.bounding_box()['x'] if pthumb.bounding_box() else None
    for _ in range(4): wheel(px, py_, 60, 0); time.sleep(.016)
    time.sleep(.6)
    pb = pthumb.bounding_box()
    check(d.evaluate(f'{PRE}.scrollLeft') > 50 and pthumb.get_attribute('data-axis') == 'x' and pthumb.is_visible() and x0 is not None and pb['x'] > x0 + 3,
          f"the wheel's sideways turn scrolls the code, its slim bar along its bottom moving ({d.evaluate(f'{PRE}.scrollLeft')}, {x0} → {pb and pb['x']})")
    check(native_bars(d) == [], f'no browser scrollbar ({native_bars(d)})')

    # another category: the board there, and the bar follows it; the cross-fade's copy has no bar of its own
    d.evaluate(f'{BOARD}.scrollTop = 0')
    d.evaluate("""() => { window.__copies = []; new MutationObserver((ms) => { for (const m of ms) for (const e of m.addedNodes) if (e.dataset?.fading !== undefined) __copies.push(e.querySelectorAll('.corecat-thumb').length) })
      .observe(document.querySelector('.board-box'), { childList: true }) }""")
    d.evaluate("document.querySelector('#cat-bar .cat-tab[data-id=\"Short\"]').click()")
    n = until(lambda: d.evaluate('__copies')[:1], 3)
    n = n[0] if n else None
    check(n == 0, f'the cross-fade copies the board without its bars ({n})')
    check(until(lambda: bthumb.is_hidden(), 3), 'a short category: no bar')
    d.evaluate("document.querySelector('#cat-bar .cat-tab[data-id=\"Tall\"]').click()"); d.wait_for_timeout(500)
    d.mouse.move(bx, by); d.mouse.wheel(0, 100); d.wait_for_timeout(500)
    check(not bthumb.is_hidden(), 'back to a tall one: the bar again')

    # sideways (more columns than fit): the browser's scrolling, with no bar
    d.evaluate("document.querySelector('#cat-bar .cat-tab[data-id=\"Wide\"]').click()"); d.wait_for_timeout(400)
    for _ in range(4):
        d.wait_for_timeout(250)
        if d.locator('button[aria-label="More columns"]').is_disabled(): break
        d.locator('button[aria-label="More columns"]').click(timeout=2000)
    d.wait_for_timeout(500)
    check(d.evaluate(f'{BOARD}.scrollWidth > {BOARD}.clientWidth') and native_bars(d) == [], f"more columns than fit: the board goes sideways, no browser bar ({native_bars(d)})")
    d.mouse.move(bx, by)
    for _ in range(4): wheel(bx, by, 80, 0); time.sleep(.016)
    time.sleep(.5)
    check(d.evaluate(f'{BOARD}.scrollLeft') > 50, f"the wheel's sideways turn scrolls it ({d.evaluate(f'{BOARD}.scrollLeft')})")

    # the editor: a short window, no browser bar; its note field grows (the dialog scrolls)
    d.evaluate("document.querySelector('#cat-bar .cat-tab[data-id=\"Tall\"]').click()"); d.wait_for_timeout(400)
    d.set_viewport_size({'width': 900, 'height': 360}); d.wait_for_timeout(300)
    d.dblclick('#board .tc-group[data-id="T0"] .group-head .name')
    until(lambda: d.locator('#editor').is_visible())
    d.fill('#editor textarea[name=note]', '\n'.join(f'line {i}' for i in range(30))); d.wait_for_timeout(300)
    sc = "document.querySelector('#editor [data-scroller]')"
    check(d.evaluate(f'{sc}.scrollHeight > {sc}.clientHeight') and native_bars(d) == [], f"the editor scrolls inside, with no browser bar, its note field as tall as its lines ({native_bars(d)})")
    # its keys: in a field they're the field's; elsewhere in the dialog, PageDown, End, Home and the arrows scroll it
    d.evaluate(f'{sc}.scrollTop = 0'); d.keyboard.press('End'); d.wait_for_timeout(300)
    check(d.evaluate(f'{sc}.scrollTop') == 0, 'End in the note field is the field\'s')
    d.evaluate("document.activeElement.blur(); document.querySelector('#editor').focus()")
    d.keyboard.press('PageDown'); d.wait_for_timeout(600)
    down = d.evaluate(f'{sc}.scrollTop'); check(down > 100, f'PageDown scrolls the dialog ({down})')
    d.keyboard.press('End'); d.wait_for_timeout(900)
    check(abs(d.evaluate(f'{sc}.scrollTop + {sc}.clientHeight - {sc}.scrollHeight')) <= 2, 'End takes it to the end')
    d.keyboard.press('ArrowUp'); d.wait_for_timeout(500)
    check(d.evaluate(f'{sc}.scrollHeight - {sc}.clientHeight - {sc}.scrollTop') > 30, 'ArrowUp scrolls it up a little')
    d.keyboard.press('Home'); d.wait_for_timeout(900)
    check(d.evaluate(f'{sc}.scrollTop') <= 1, 'Home takes it to the top')
    d.click('#editor-cancel'); until(lambda: d.locator('#editor').count() == 0)

    # Settings' Default group menu: a long list, no browser bar
    d.click('#side-settings'); until(lambda: d.locator('#settings').is_visible())
    d.locator('#default-group-field button').scroll_into_view_if_needed()
    d.locator('#default-group-field button').click()
    until(lambda: d.locator('[role=menu]').count() == 1)
    d.wait_for_timeout(400)
    MENU = "document.querySelector('[role=menu] [data-scroller]')"  # (corecat 1.13: a menu scrolls in its ScrollArea, the slim bar)
    check(d.evaluate(f'{MENU}.scrollHeight > {MENU}.clientHeight') and native_bars(d) == [], f"the Default group menu: a long list scrolls, no browser bar ({native_bars(d)})")
    d.keyboard.press('Escape')

    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()
done()
