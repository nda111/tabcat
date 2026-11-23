# Adding a link: its name follows the address as it's typed, the site's name (the main part of its domain, each word
# capitalised); typed in by hand, it stays; cleared, it follows again.
from harness import *

ws = workspace('Names', [group('G', [link('a')])])
serve()
errors = []
with sync_playwright() as p:
    ctx, sw = launch(p)
    d = dashboard(ctx, errors)
    seed(sw, d, ws)
    d.click('#board .group .group-head', button='right'); settle(d)
    d.keyboard.press('l'); d.wait_for_selector('dialog[open] input[name=url]')
    url, name = d.locator('dialog[open] input[name=url]'), d.locator('dialog[open] input[name=name]')
    url.press_sequentially('www.overleaf.com/project')
    check(name.input_value() == 'Overleaf', f'typed an address: the site\'s name ({name.input_value()!r})')
    url.fill(''); url.press_sequentially('https://paper-copilot.co.uk/')
    check(name.input_value() == 'Paper Copilot', f'changed: follows it, words apart and capitalised, its ending left out ({name.input_value()!r})')
    name.fill('Mine'); url.press_sequentially('x')
    check(name.input_value() == 'Mine', 'named by hand: it stays')
    name.fill(''); url.fill(''); url.press_sequentially('scholar.google.com')
    check(name.input_value() == 'Google', f'cleared: it follows again ({name.input_value()!r})')
    d.locator('dialog[open] .btn.primary').click()
    saved = until(lambda: sw.evaluate("chrome.storage.local.get('tabcat').then(r => r.tabcat.workspaces.find(w => w.id === 'Names').categories[0].groups[0].items.map(i => i.name))").__contains__('Google') and True, 5)
    saved = sw.evaluate("chrome.storage.local.get('tabcat').then(r => r.tabcat.workspaces.find(w => w.id === 'Names').categories[0].groups[0].items.map(i => i.name))")
    check(saved and 'Google' in saved, f'saved with it ({saved})')
    check(not errors, f'no page errors {errors}')
    ctx.close()
done()
