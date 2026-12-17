"""A card's head: its buttons named as 1.x's tooltips said; with a mouse, the head lit while the pointer is on one of its buttons, a
button lit in the card's own colour (not grey); Open all opens every link (through the extension); on a phone nothing lights up."""
from common import *

WS = [W('Home', [C('General', [G('Red', [L('r1'), L('r2'), L('r3')], 0, color='red'), G('Plain', [L('p1')], 1)])])]
serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False, mouse=True)
    d = dashboard(ctx, sw, WS)
    head = d.locator('.tc-group[data-id="Red"] .group-head')
    names = head.locator('.node-tools button').evaluate_all('bs => bs.map(b => b.title)')
    check(names == ['Add a link', 'Add a folder', 'Note', 'Open all', 'More'], f"the head's buttons, named (as 1.x's tooltips) ({names})")
    bg = lambda loc: loc.evaluate('e => getComputedStyle(e).backgroundColor')
    plain = bg(d.locator('.tc-group[data-id="Plain"] .group-head'))
    d.mouse.move(5, 5); d.wait_for_timeout(200)
    still = bg(head)
    d.hover('.tc-group[data-id="Red"] .group-head .name'); d.wait_for_timeout(250)
    btn = head.locator('button[aria-label="Add a link"]')
    btn.hover(); d.wait_for_timeout(250)
    lit_head, lit_btn = bg(head), bg(btn)
    head.locator('.name').hover(); d.mouse.move(5, 5)
    mid = []
    for _ in range(6): mid.append(bg(head)); d.wait_for_timeout(30)
    check(len(set(mid)) > 2, f'the head unlit softly, not at once ({mid})')
    check(lit_head != still, f'on one of its buttons: the head still lit ({lit_head} / {still})')
    grey = d.evaluate("(() => { const e = document.createElement('div'); e.style.background = 'var(--accent)'; document.body.append(e); const c = getComputedStyle(e).backgroundColor; e.remove(); return c })()")
    check(lit_btn not in (grey, lit_head, 'rgba(0, 0, 0, 0)'), f"the button lit in the card's colour, not grey ({lit_btn}, grey {grey})")
    before = len(tabs(sw))
    btn = head.locator('button[aria-label="Open all"]'); btn.click()
    check(until(lambda: len(tabs(sw)) == before + 3), f'Open all: its three links open ({len(tabs(sw)) - before})')
    # a phone (touch): nothing lights up
    d.set_viewport_size({'width': 390, 'height': 844})
    d.evaluate("document.documentElement.dataset.touch = ''")
    head.locator('button[aria-label="Add a link"]').hover(); d.wait_for_timeout(250)
    check(bg(head.locator('button[aria-label="Add a link"]')) == 'rgba(0, 0, 0, 0)' and bg(head) == still, 'on a touch screen: no hover lighting')
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()
done()
