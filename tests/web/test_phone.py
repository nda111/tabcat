"""A phone-sized window (D11, 08_v2_mobile.md): the board in one column in board order, no open tabs panel; the menu button brings
the workspaces in from the side, a workspace picked closes it; a tap on a link opens it; the editor fits the screen; search works;
settings open. (Touch gestures (a long press to drag) aren't driven here: Playwright's persistent context has no touch screen.)"""
from common import *

WS = [W('Home', [C('General', [G('A', [L('a1')], 0), G('B', [L('b1')], 1), G('Cc', [L('c1')], 0)]), C('Other', [G('O', [L('o1')])])]), W('Spare', [C('S', [G('Sg', [L('s1')])])])]
serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS, size=(390, 844))
    order = d.locator('#board .group').evaluate_all('els => els.map(e => e.dataset.id)')
    check(order == ['A', 'Cc', 'B'], f'one column, in board order (column by column) ({order})')
    check(d.locator('#board .col').count() == 1, 'a single column')
    check(d.locator('#tabs-panel').count() == 0 and d.locator('#ws-panel').count() == 0 and d.locator('[data-drawer]').count() == 0, 'no open tabs panel, no sidebar beside the board')
    wide = d.evaluate('document.documentElement.scrollWidth')
    check(wide <= 390, f'nothing wider than the screen ({wide})')

    # categories switched by tapping: a finger's two quick taps (a dblclick) switch, never open the editor; a mouse's still edits
    tap = """el => { for (let i = 0; i < 2; i++) { el.dispatchEvent(new PointerEvent('pointerdown', { pointerType: 'touch', bubbles: true }));
      el.dispatchEvent(new PointerEvent('pointerup', { pointerType: 'touch', bubbles: true })); el.click() }
      el.dispatchEvent(new MouseEvent('dblclick', { bubbles: true, detail: 2 })) }"""
    d.locator('.cat-tab', has_text='Other').evaluate(tap)
    d.wait_for_timeout(400)
    check(d.locator('#editor').count() == 0 and d.locator('.cat-tab.active').inner_text().startswith('Other'), 'a double tap on a category: switched to it, no editor')
    d.locator('.cat-tab', has_text='General').evaluate(tap)
    d.wait_for_timeout(400)
    check(d.locator('#editor').count() == 0 and d.locator('.cat-tab.active').inner_text().startswith('General'), 'and back, no editor')
    d.locator('.cat-tab', has_text='General').dblclick()
    check(until(lambda: d.locator('#editor').is_visible(), 4), "a mouse's double click still edits")
    d.keyboard.press('Escape'); until(lambda: d.locator('#editor').count() == 0)

    mb, card = d.locator('#topbar .panel-toggle').bounding_box(), d.locator('#board .group').first.bounding_box()
    check(abs((mb['x'] + 9) - card['x']) <= 2, f"the menu button's icon in line with the cards ({mb['x']}, {card['x']})")
    d.click('#topbar .panel-toggle')
    check(until(lambda: d.locator('[data-drawer] #sidebar').is_visible()), 'the menu button brings the workspaces in')
    d.click('[data-drawer] .ws-item[data-id="Spare"]')
    check(until(lambda: d.locator('[data-drawer]').count() == 0 and d.locator('#ws-head h1').inner_text() == 'Spare'), 'a workspace picked: shown, the panel gone')
    d.click('#topbar .panel-toggle'); until(lambda: d.locator('[data-drawer] #sidebar').is_visible())
    d.click('[data-drawer-shade]', position={'x': 370, 'y': 400})
    check(until(lambda: d.locator('[data-drawer]').count() == 0), 'a tap beside it closes it')
    d.click('#topbar .panel-toggle'); d.click('[data-drawer] .ws-item[data-id="Home"]'); until(lambda: d.locator('[data-drawer]').count() == 0)

    before = len(tabs(sw))
    d.click('.item[data-id="a1"] .link-row')
    check(until(lambda: len(tabs(sw)) == before + 1), 'a tap on a link opens it')
    d.bring_to_front()

    d.click('.group[data-id="A"] [aria-label="Add a link"]')
    box = until(lambda: d.locator('#editor').bounding_box())
    check(box and box['x'] >= 0 and box['x'] + box['width'] <= 390, f'the editor fits the screen ({box})')
    d.click('#editor-cancel')

    d.keyboard.press('Control+f')
    d.keyboard.type('b1')
    check(until(lambda: d.locator('text=b1').count() >= 2), 'search finds it')
    d.keyboard.press('Escape')

    d.click('#topbar .panel-toggle'); d.click('[data-drawer] #side-settings')
    sb = until(lambda: d.locator('[role=dialog]:not(.drawer-box)').bounding_box())
    check(sb and sb['width'] <= 390, 'settings open, as wide as the screen at most')
    d.keyboard.press('Escape'); until(lambda: d.locator('[role=dialog]').count() == 0)

    # a phone's Back: lets go of what's picked first, the page not left; the drawer open over it closed first
    if d.locator('[data-drawer]').count():
        d.click('[data-drawer-shade]', position={'x': 370, 'y': 400}); until(lambda: d.locator('[data-drawer]').count() == 0)
    here = d.url
    picked = lambda: d.evaluate("document.querySelectorAll('[data-pick][data-picked]').length")
    d.locator('.link-row').first.click(modifiers=['Shift'])
    check(until(lambda: picked() == 1), f'a link picked ({picked()})')
    d.wait_for_timeout(300); d.evaluate('history.back()')
    check(until(lambda: picked() == 0, 3) and d.url == here, f'Back: let go of, the page still here ({picked()}, {d.url})')
    d.locator('.link-row').first.click(modifiers=['Shift']); until(lambda: picked() == 1)
    d.click('#topbar .panel-toggle'); until(lambda: d.locator('[data-drawer] #sidebar').is_visible()); d.wait_for_timeout(400)
    d.evaluate('history.back()')
    check(until(lambda: d.locator('[data-drawer]').count() == 0, 3) and picked() == 1 and d.url == here, f'the drawer over it: closed first, still picked ({picked()})')
    d.wait_for_timeout(500); d.evaluate('history.back()')
    check(until(lambda: picked() == 0, 3) and d.url == here, 'then let go of')
    check(not d.errors, f'no page errors {d.errors}')
    d.screenshot(path='/tmp/claude-1000/s/365343611059/scratchpad/v2/phone-test.png')
    ctx.close()
done()
