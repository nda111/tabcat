"""Editing (D3): a link added from a card (its name follows the address: the site's name), a group edited from its ⋯ (name, symbol picked
from the emoji, searched in English and Korean, the logo first, colour), two groups can't share a name and symbol, a picture as a symbol;
a note written in place (markdown, a task ticked, math typeset); right-click menus: a link deleted (into Recently deleted), a group made
the default, a workspace deleted after asking. (1.x's test_add_edit_history.py, test_any_symbol.py, test_link_name.py)"""
import base64, os, tempfile
from common import *

WS = [W('Home', [C('General', [G('Inbox', [L('h1')], 0), G('Reading', [L('r1'), L('r2')], 1)])]), W('Spare', [C('S', [G('Sg', [L('s1')])])])]
serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS)
    names = lambda gid: [n['name'] for n in find(d, gid)['items']]

    d.click('.tc-group[data-id="Inbox"] [aria-label="Add a link"]')
    d.fill('#editor input[name=url]', 'www.overleaf.com/project')
    check(d.input_value('#editor input[name=name]') == 'Overleaf', f"the name follows the address: the site's name ({d.input_value('#editor input[name=name]')!r})")
    d.click('#editor button[type=submit]')
    check(until(lambda: names('Inbox') == ['h1', 'Overleaf']), f'a link added ({names("Inbox")})')
    check(find(d, 'Inbox')['items'][-1]['url'] == 'https://www.overleaf.com/project', 'its address made whole')

    d.click('.tc-group[data-id="Reading"] [aria-label="More"]')
    d.get_by_role('menuitem', name='Edit…').click()
    d.fill('#editor input[name=name]', 'Inbox')
    d.click('#editor button[type=submit]')
    check(until(lambda: 'name and symbol' in d.inner_text('#editor-error')), 'another group with the same name and symbol: refused')
    d.fill('#editor input[name=name]', 'Papers')
    first = until(lambda: d.locator('#editor .emoji-grid button').first.get_attribute('data-emoji'))
    check(first == ':tabcat:', f'the picker: the logo first ({first})')
    d.fill('#editor .emoji-search', 'cat face')
    d.locator('#editor .emoji-grid button[data-emoji="🐱"]').click()
    d.click('#editor [data-color="blue"]')
    d.click('#editor button[type=submit]')
    g = until(lambda: (lambda g: g['name'] == 'Papers' and g)(find(d, 'Reading')))
    check(g and g['symbol'] == '🐱' and g['color'] == 'blue', f'edited: name, symbol, colour ({g and [g["name"], g["symbol"], g["color"]]})')
    check(d.locator('.tc-group[data-id="Reading"]').get_attribute('data-color') == 'blue', 'and shown')

    # a picture as a symbol
    png = os.path.join(tempfile.mkdtemp(), 'p.png')
    open(png, 'wb').write(base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0kAAAAFklEQVR42mP8z8DwnwEIGBkZGRgYGAAkSgL+4m0CjQAAAABJRU5ErkJggg=='))
    d.click('.tc-group[data-id="Inbox"] [aria-label="More"]'); d.get_by_role('menuitem', name='Edit…').click()
    d.set_input_files('#editor .sym-row input[type=file]', png)
    d.click('#editor button[type=submit]')
    check(until(lambda: find(d, 'Inbox')['symbol'].startswith('data:image/')), 'a picture as a symbol, kept small in the data')

    # the note, written in place
    d.click('.tc-group[data-id="Inbox"] [aria-label="Note"]')
    d.fill('.tc-group[data-id="Inbox"] textarea.note-edit', '**Due** Friday\n- [ ] read $x^2$\n- [x] skim')
    d.keyboard.press('Control+Enter')
    check(until(lambda: find(d, 'Inbox')['note'].startswith('**Due**')), 'a note written in place, kept')
    check(d.locator('.tc-group[data-id="Inbox"] .note strong').inner_text() == 'Due', 'shown as markdown')
    check(until(lambda: d.locator('.tc-group[data-id="Inbox"] .note .math svg').count() >= 1, 15), 'math typeset (MathJax, bundled)')
    d.click('.tc-group[data-id="Inbox"] .note input[data-line="1"]')
    check(until(lambda: '- [x] read' in find(d, 'Inbox')['note']), 'a task ticked')

    # right click: a link deleted (into Recently deleted); a group the default
    d.click('.tc-group[data-id="Reading"] .link-row:has-text("r1")', button='right')
    menu = d.get_by_role('menu')
    check(until(lambda: menu.is_visible()) and 'Duplicate' not in menu.inner_text(), 'no Duplicate in the menu')
    keys = d.evaluate("Object.fromEntries([...document.querySelectorAll('[role=menu] [data-item]')].map((e) => [e.dataset.item, e.querySelector('[data-shortcut]')?.textContent ?? null]))")
    check(keys.get('Move to trash') == 'D' and keys.get('Edit…') == 'E' and keys.get('Copy address') == 'C', f'each item shows its key, as pdfcat ({keys})')
    d.keyboard.press('d')  # (1.x's key for Delete)
    check(until(lambda: names('Reading') == ['r2']), 'D deletes a link')
    t = doc(d)['trash']
    check(t and t[0]['node']['id'] == 'r1' and t[0]['parentId'] == 'Reading' and [x['name'] for x in t[0]['trail']] == ['Home', 'General', 'Papers'], f'into Recently deleted, with where it was ({t and t[0]["trail"]})')
    d.click('.tc-group[data-id="Reading"] .group-head', button='right')
    d.get_by_role('menuitem', name='Save tabs here by default').click()
    check(until(lambda: doc(d)['look']['defaultGroupId'] == 'Reading') and d.locator('.tc-group[data-id="Reading"] .default-mark').count() == 1, 'made the default group, marked')

    until(lambda: d.locator('[role=menu]').count() == 0)  # (the last menu gone: one closing takes the next one's first press)
    d.click('.ws-item:has-text("Spare")', button='right')
    d.get_by_role('menuitem', name='Move to trash').click()
    check(until(lambda: d.locator('#confirm').is_visible()) and '1 links' in d.inner_text('#confirm'), 'a workspace: asked first, saying how many links')
    d.click('#confirm-ok')
    check(until(lambda: [w['name'] for w in doc(d)['workspaces']] == ['Home']), 'deleted')

    # Korean: the emoji searched by their Korean names too
    d.evaluate("""new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const s = r.result.transaction('kv', 'readwrite').objectStore('kv'); const q = s.get('doc'); q.onsuccess = () => { q.result.look.language = 'ko'; s.put(q.result, 'doc').onsuccess = ok } } })""")
    d.reload(); d.wait_for_selector('[data-ready]')
    d.click('.tc-group[data-id="Inbox"] [aria-label="링크 추가"]')
    d.fill('#editor .emoji-search', '고양이')
    check(until(lambda: d.locator('#editor .emoji-grid button[data-emoji="🐱"]').count() == 1), 'in Korean: "고양이" finds 🐱')
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()
done()
