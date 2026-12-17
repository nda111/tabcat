"""More motion: a category deleted, its tab shrinking away (not gone at once), the + gliding to its place; an editor's warning (a group
without a name) fading in, and shaking a little when asked again with it still wrong."""
from common import *

WS = [W('Home', [C('One', [G('A', [L('a1')], 0)]), C('Two', []), C('Three', [])])]
serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS)

    # a category deleted: its tab fades and shrinks away
    d.evaluate("""() => { window.__tab = []; const t0 = performance.now(); const look = () => {
      const e = document.querySelector('#cat-bar .cat-tab[data-id="Two"]'); window.__tab.push(e ? +getComputedStyle(e).opacity : null)
      if (performance.now() - t0 < 800) requestAnimationFrame(look) }; requestAnimationFrame(look) }""")
    d.click('.cat-tab[data-id="Two"]', button='right')
    d.get_by_role('menuitem', name='Move to trash').click()
    if until(lambda: d.locator('#confirm-ok').is_visible(), 1): d.click('#confirm-ok')
    d.wait_for_timeout(900)
    seen = d.evaluate('window.__tab')
    check(any(o is not None and 0.05 < o < 0.95 for o in seen) and seen[-1] is None, f'a category deleted: its tab fades away, then is gone ({[o for o in seen if o is not None][-8:]})')

    # an editor's warning: a new group with no name
    d.click('#board .col:first-child .add-group')
    until(lambda: d.locator('#editor').is_visible(), 5)
    d.fill('#editor input[name=name]', '')
    d.click('#editor button[type=submit]')
    first = [d.evaluate("(() => { const e = document.querySelector('#editor-error span'); return e ? +getComputedStyle(e).opacity : null })()") for _ in range(3)]
    check(until(lambda: d.inner_text('#editor-error').strip() != '', 2), 'no name: told')
    check(any(o is not None and o < 0.95 for o in first), f'the warning fades in ({first})')
    d.wait_for_timeout(500)
    d.click('#editor button[type=submit]')
    check(d.evaluate("document.querySelector('#editor-error').getAnimations().length") > 0, 'asked again, still no name: it shakes')
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()
done()
