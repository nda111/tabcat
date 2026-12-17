"""An empty category's New group card, as 1.x's: grey and dashed (not the accent), shown at once on a board drawn empty; when the
category's last group goes, the card fades in only once that group is gone from the place it takes."""
from common import *

WS = [W('Home', [C('One', [G('Only', [L('o1')], 0)]), C('Empty', [])])]
serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS)
    card = d.locator('#board .col:first-child .add-group')
    look = lambda: card.evaluate("e => { const s = getComputedStyle(e); return [s.borderTopStyle, s.borderTopColor, s.color, +s.opacity] }")
    primary = d.evaluate("(() => { const e = document.createElement('div'); e.style.color = 'var(--primary)'; document.body.append(e); const c = getComputedStyle(e).color; e.remove(); return c })()")

    d.click('.cat-tab[data-id="Empty"]')
    until(lambda: d.locator('#board.empty-cat').count() == 1)
    # (it comes in as the new board's cards do on a switch: test_switch_motion)
    until(lambda: look()[3] == 1)
    style, border, color, op = look()
    check(style == 'dashed' and border != primary and color != primary and op == 1, f'an empty category: the card grey and dashed ({style}, {border}, {color}, {op})')

    d.click('.cat-tab[data-id="One"]')
    until(lambda: d.locator('.tc-group[data-id="Only"]').count() == 1)
    d.wait_for_timeout(500)
    d.evaluate("""() => { window.__seen = []; const t0 = performance.now(); const look = () => {
      const c = document.querySelector('#board .col:first-child .add-group'), g = document.querySelector('.tc-group[data-id="Only"], .tc-group.leaving')
      window.__seen.push([Math.round(performance.now() - t0), +getComputedStyle(c).opacity, g ? +getComputedStyle(g).opacity : null])
      if (performance.now() - t0 < 900) requestAnimationFrame(look) }; requestAnimationFrame(look) }""")
    d.click('.tc-group[data-id="Only"] .group-head', button='right')
    d.get_by_role('menuitem', name='Move to trash').click()
    if until(lambda: d.locator('#confirm-ok').is_visible(), 1): d.click('#confirm-ok')
    d.wait_for_timeout(1100)
    seen = d.evaluate('window.__seen')
    while_there = [op for _, op, g in seen if g is not None and g > 0.05]
    check(seen and max(while_there or [0]) < 0.05, f'while the group is still leaving, the card not shown ({seen[:14]})')
    check(any(0.05 < op < 0.95 for _, op, g in seen if g is None), f'then it fades in ({[s for s in seen if s[2] is None][:10]})')
    check(until(lambda: look()[3] == 1, 2), 'and is there')
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()
done()
