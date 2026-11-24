# An empty category (only its New group card): the number of columns changed in Settings, the card glides to its new
# size and place as the cards of a full one do, not jumping there.
from harness import *

serve()
errors = []
with sync_playwright() as p:
    ctx, sw = launch(p)
    d = dashboard(ctx, errors)
    settings(sw, columns=4)
    seed(sw, d, workspace('Empty', []))
    card = d.locator('#board.empty-cat .col:first-child .add-group')
    check(until(lambda: card.is_visible()), 'an empty category: its New group card')
    before = card.bounding_box()
    d.click('#btn-settings'); d.wait_for_selector('#settings[open]'); settle(d)
    d.evaluate("window.__moved = 0; requestAnimationFrame(function f() { const c = document.querySelector('#board .col:first-child .add-group'); if (c) window.__moved = Math.max(window.__moved, c.getAnimations().length); requestAnimationFrame(f); })")
    d.fill('#settings-form [name=columns]', '2'); d.dispatch_event('#settings-form [name=columns]', 'change')
    check(until(lambda: d.evaluate('window.__moved') > 0, 3), 'the columns changed: the New group card glides to its new size')
    d.keyboard.press('Escape'); settle(d)
    after = card.bounding_box()
    check(after['width'] > before['width'] * 1.5, f"and ends there, as wide as a column now is ({before['width']:.0f} -> {after['width']:.0f}px)")
    check(not errors, f'no page errors {errors}')
    ctx.close()
done()
