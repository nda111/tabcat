"""The board (D2): the workspaces (each with how many links), its categories, the groups in their columns (fewer or more of them), a
card's links and folders folded and unfolded (this browser's own: not a change to keep in step), a link opened beside it; on a phone,
one column and the workspaces in a panel that slides in. (1.x's test_board.py, test_render.py, test_category_bar.py)"""
from common import *

WS = [W('Home', [C('General', [G('Inbox', [L('h1')])])]),
      W('Research', [C('Papers', [G('Vision', [L('a1'), L('a2'), F('Seg', [L('a3'), F('Deep', [L('a4')])])], 0, color='blue', note='Read before Friday'),
                                  G('Language', [L('b1')], 1), G('Tools', [L('c1'), L('c2')], 2), G('Later', [], 3)]),
                     C('Projects', [G('tabcat', [L('e1')])])])]
serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS)
    items = d.locator('.ws-item:not(.ws-trash)').all_inner_texts()
    check(items == ['Home\n1', 'Research\n8'], f'the workspaces, each with how many links ({items})')
    d.click('.ws-item:has-text("Research")')
    check(d.inner_text('#ws-head h1') == 'Research', 'a workspace picked: it opens')
    cats = d.locator('.cat-tab').all_inner_texts()
    check(cats == ['Papers7', 'Projects1'], f'its categories, each with how many links ({cats})')
    cols = lambda: d.evaluate("[...document.querySelectorAll('#board .col')].map(c => [...c.querySelectorAll('.tc-group')].map(g => g.dataset.id))")
    check(cols() == [['Vision'], ['Language'], ['Tools'], ['Later'], []], f'the groups in their columns, 5 of them ({cols()})')
    d.click('[aria-label="Fewer columns"]'); d.click('[aria-label="Fewer columns"]')
    check(until(lambda: cols() == [['Vision'], ['Language'], ['Tools', 'Later']]), f'fewer columns: those past the last under it ({cols()})')
    check(until(lambda: doc(d)['look']['columns'] == 3), 'and kept (a setting)')
    check(d.locator('.tc-group[data-id="Vision"] .note').inner_text() == 'Read before Friday', "a group's note")
    check(d.locator('.tc-group[data-id="Vision"]').get_attribute('data-color') == 'blue', 'its colour')
    check(d.locator('.tc-group[data-id="Later"] .items').count() == 0 and 'empty-group' in d.locator('.tc-group[data-id="Later"]').get_attribute('class'), 'an empty group: just its head')
    rows = d.locator('.tc-group[data-id="Vision"] .items').first.locator(':scope > li').count()
    check(rows == 3, f'its links and folders ({rows})')
    d.click('.tc-group[data-id="Vision"] .folder[data-id="Deep"] > .folder-head')
    check(until(lambda: d.locator('.folder[data-id="Deep"] .items').count() == 0), 'a folder folded')
    check(until(lambda: find(d, 'Deep')['collapsed'] is True), 'kept here')
    d.click('.tc-group[data-id="Vision"] .collapse-btn')
    check(until(lambda: d.locator('.tc-group[data-id="Vision"] .group-body').count() == 0), 'a card folded')
    d.click('.tc-group[data-id="Vision"] .collapse-btn')
    check(until(lambda: d.locator('.tc-group[data-id="Vision"] .group-body').count() == 1), 'and unfolded')
    d.click('.cat-tab:has-text("Projects")')
    check(until(lambda: cols()[0] == ['tabcat']), 'another category')
    d.click('.tc-group[data-id="tabcat"] .link-row')
    check(until(lambda: any(t['url'].endswith('?e1') for t in tabs(sw))), 'a link clicked: opened beside the dashboard (the extension)')
    d.reload(); d.wait_for_selector('[data-ready]')
    check(d.inner_text('#ws-head h1') == 'Research' and d.locator('.cat-tab.active').inner_text().startswith('Projects'), 'opened again: the workspace and category it showed')

    # a phone: one column, the workspaces in a panel that slides in
    d.set_viewport_size({'width': 390, 'height': 844})
    d.click('.cat-tab:has-text("Papers")')
    check(until(lambda: len(cols()) == 1 and cols()[0] == ['Vision', 'Language', 'Tools', 'Later']), f'a phone: one column, in board order ({cols()})')
    check(d.locator('#ws-panel').count() == 0 and d.locator('[data-drawer]').count() == 0, 'the sidebar out of the way')
    d.click('[aria-label="Menu"]')
    check(until(lambda: d.locator('[data-drawer] #sidebar').is_visible()), 'the menu: the workspaces slide in')
    d.click('[data-drawer] .ws-item:has-text("Home")')
    check(until(lambda: d.inner_text('#ws-head h1') == 'Home' and d.locator('[data-drawer]').count() == 0), 'a workspace picked: it opens, the panel goes')
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()
done()
