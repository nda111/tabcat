"""Undo and redo (D5): edits, adds and deletes are undone and redone (Ctrl+Z, Ctrl+Shift+Z, Ctrl+Y), not while typing; a second
dashboard in this browser sees each change at once and shares the history (an undo in one takes the step back in both); a delete's
toast undoes it; the toast after Ctrl+Z says what was undone. (1.x's test_history.py, test_add_edit_history.py, test_toast.py)"""
from common import *

WS = [W('Home', [C('General', [G('Inbox', [L('h1'), L('h2')], 0), G('Reading', [L('r1')], 1)])])]
serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS)
    names = lambda page, gid: [n['name'] for n in find(page, gid)['items']]
    on_page = lambda page, gid: page.locator(f'.tc-group[data-id="{gid}"] .link-row .name').all_inner_texts()

    # an edit, undone and redone
    d.click('.tc-group[data-id="Reading"] [aria-label="More"]'); d.get_by_role('menuitem', name='Edit…').click()
    d.fill('#editor input[name=name]', 'Papers'); d.click('#editor button[type=submit]')
    until(lambda: find(d, 'Reading')['name'] == 'Papers')
    d.keyboard.press('Control+z')
    check(until(lambda: find(d, 'Reading')['name'] == 'Reading'), 'an edit undone')
    check(until(lambda: 'Undone' in ' '.join(d.locator('[data-sonner-toast]').all_inner_texts())), 'a toast says what was undone')
    d.keyboard.press('Control+y')
    check(until(lambda: find(d, 'Reading')['name'] == 'Papers'), 'redone (Ctrl+Y)')

    # a second dashboard: sees changes at once, shares the history
    # (in a window of its own with no tab strip, as an installed app's: a second dashboard tab beside the pinned one is closed by the extension)
    with ctx.expect_page() as info:
        sw.evaluate(f"chrome.windows.create({{url: '{URL}', type: 'popup', width: 1300, height: 800}})")
    e = info.value; e.errors = []; e.on('pageerror', lambda x: e.errors.append(str(x))); e.wait_for_selector('[data-ready]')
    d.click('.tc-group[data-id="Inbox"] .link-row:has-text("h2")', button='right'); d.get_by_role('menuitem', name='Move to trash').click()
    check(until(lambda: on_page(e, 'Inbox') == ['h1']), 'the other dashboard shows the delete at once')
    check(until(lambda: d.locator('[data-sonner-toast]:has-text("Deleted")').count() > 0), 'the delete toasts, with Undo')
    e.bring_to_front(); e.locator('body').click(position={'x': 700, 'y': 600})
    e.keyboard.press('Control+z')
    check(until(lambda: on_page(e, 'Inbox') == ['h1', 'h2'] and on_page(d, 'Inbox') == ['h1', 'h2']), 'undone from the other dashboard: back in both')
    d.bring_to_front(); d.locator('body').click(position={'x': 700, 'y': 600})
    d.keyboard.press('Control+Shift+z')
    check(until(lambda: on_page(e, 'Inbox') == ['h1'] and on_page(d, 'Inbox') == ['h1']), 'redone from the first: the step had moved there too')
    d.keyboard.press('Control+z'); until(lambda: on_page(d, 'Inbox') == ['h1', 'h2'])

    # the toast's Undo
    d.click('.tc-group[data-id="Inbox"] .link-row:has-text("h1")', button='right'); d.get_by_role('menuitem', name='Move to trash').click()
    until(lambda: names(d, 'Inbox') == ['h2'])
    d.locator('[data-sonner-toast]:has-text("Deleted") button').first.click()  # (the newest toast is the first)
    check(until(lambda: names(d, 'Inbox') == ['h1', 'h2']), "the toast's Undo puts it back")

    # not while typing
    d.click('.tc-group[data-id="Inbox"] [aria-label="Add a link"]')
    d.fill('#editor input[name=url]', 'example.com')
    d.keyboard.press('Control+z')
    check(names(d, 'Inbox') == ['h1', 'h2'], 'Ctrl+Z in a field is the field\'s')
    d.click('#editor-cancel')
    check(not d.errors and not e.errors, f'no page errors {d.errors} {e.errors}')
    ctx.close()
done()
