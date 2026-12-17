"""The editor's symbol field, as 1.x's (1.x's test_any_symbol.py, what 2.0 keeps: symbols are emoji, letters, the logo or a picture of one's
own, no longer a site's icon or an image's address): the box, the search and the upload in a row; tabs over the grid (the suggested
as it opens, the pictures in use, letters and digits, the emoji's groups; a search shows its finds with no tab chosen, a tab chosen
clears it); Enter picks the first find, then saves; Escape clears the search first; a single letter offered first; the emoji picked
most suggested; a picture uploaded or dropped; the box typed in; cleared by its ×."""
import base64, os, tempfile
from common import *

WS = [W('Any', [C('C', [G('G', [L('a'), F('F', [L('b')])], 0)])])]
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAgAAAAICAIAAABLbSncAAAAEklEQVR4nGP4z8CAFWEXHbQSACj/P8Fu7N9hAAAAAElFTkSuQmCC')
serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS)
    E = '#editor'
    grid = lambda: d.eval_on_selector_all(f'{E} .emoji-grid button', 'els => els.map(e => e.dataset.emoji)')
    tab = lambda: d.eval_on_selector_all(f'{E} .emoji-tabs button.on', 'els => els.map(e => e.dataset.tab)')
    search = lambda: d.locator(f'{E} .emoji-search')
    sym = lambda i: find(d, i).get('symbol', '')

    def edit(sel):
        d.click(sel, button='right'); d.get_by_role('menuitem', name='Edit…').click(); d.wait_for_selector(f'{E} .emoji-search')

    def save():
        d.click(f'{E} button[type=submit]'); until(lambda: d.locator(E).count() == 0)

    # a link: its box, empty, shows its page's icon faintly; the row: box, search, upload; the tabs, the suggested chosen
    edit('.link-row:has-text("a")')
    check(d.locator(f'{E} .sym-wrap.blank .sym-default .fav').count() == 1, "a link's empty box: its page's icon, faint")
    keys = d.eval_on_selector_all(f'{E} .emoji-tabs button', 'els => els.map(e => e.dataset.tab)')
    check(keys == ['suggested', 'letters', 'smileys', 'people', 'nature', 'food', 'travel', 'activities', 'objects', 'symbols', 'flags'] and tab() == ['suggested'],
          f'tabs (no pictures in use yet) {keys}, the suggested chosen')
    FAMILY = [':tabcat:', ':pdfcat:', ':bibcat:', ':hubcat:', ':corecat:', ':cswstudio:']
    check(grid()[:7] == FAMILY + ['🐱'], f'the suggested: the CSW Studio family\'s logos first (tabcat\'s), then the common ones {grid()[:7]}')
    # each logo drawn in its app's colour (pdfcat's red), its own shape
    pdf = d.locator(f'{E} .emoji-grid button[data-emoji=":pdfcat:"] .logo')
    paint = pdf.evaluate("e => [getComputedStyle(e).backgroundColor, getComputedStyle(e).maskImage || getComputedStyle(e).webkitMaskImage]")
    check(paint[0] == 'rgb(211, 21, 16)' and 'family/pdfcat.svg' in paint[1], f'pdfcat\'s logo: its shape, its red {paint}')
    boxes = [d.locator(f'{E} {s}').bounding_box() for s in ('.sym-box', '.emoji-search', '.sym-upload')]
    check(boxes[0]['x'] < boxes[1]['x'] < boxes[2]['x'] and abs(boxes[0]['y'] - boxes[2]['y']) < 2 and abs(boxes[0]['width'] - boxes[0]['height']) < 1, f'box, search and upload in a row {boxes}')
    # a search: its finds, no tab chosen; Enter picks the first, Enter again saves
    search().fill('rocket')
    check(until(lambda: grid()[:1] == ['🚀']) and tab() == [], f'a search: its finds, no tab chosen {grid()[:3]}')
    search().press('Enter')
    check(until(lambda: d.input_value(f'{E} .sym-box') == '🚀') and d.locator(f'{E} .emoji-grid button.selected[data-emoji="🚀"]').count() == 1, 'Enter: the first picked, marked in the grid')
    search().press('Enter')
    check(until(lambda: d.locator(E).count() == 0) and sym('a') == '🚀', f'Enter again: saved ({sym("a")})')
    check(until(lambda: '🚀' in d.inner_text('.link-row:has-text("a")')), 'its row: the emoji, where its icon was')

    # a group: the tabs; a letter searched; Escape clears the search, then closes
    edit('.tc-group[data-id="G"] .group-head')
    d.click(f'{E} .emoji-tabs button[data-tab="letters"]')
    check(until(lambda: grid()[:6] == FAMILY and 'A' in grid() and '9' in grid()) and tab() == ['letters'], 'letters: the logo, A to Z, 0 to 9')
    d.click(f'{E} .emoji-tabs button[data-tab="nature"]')
    check(until(lambda: '🐶' in grid() and '😀' not in grid(), 10), f'animals and nature ({len(grid())})')
    search().fill('k')
    check(until(lambda: grid()[:1] == ['K']) and tab() == [], f'a single letter: offered first {grid()[:3]}')
    d.click(f'{E} .emoji-tabs button[data-tab="flags"]')
    check(until(lambda: '🇰🇷' in grid()) and search().input_value() == '' and tab() == ['flags'] and '🇦' not in grid(), 'a tab chosen: the search cleared, the flags (no lone regional letters)')
    search().fill('zzzzqq')
    check(until(lambda: grid() == [] and 'No emoji' in d.inner_text(f'{E} .emoji-area')), 'nothing found: said, over the empty grid')
    h = d.locator(f'{E} .emoji-scroll').bounding_box()['height']
    check(round(h) == 156, f'the grid as tall whatever it shows ({h})')
    search().press('Escape')
    check(until(lambda: search().input_value() == '' and tab() == ['suggested']) and d.locator(E).count() == 1, 'Escape: the search cleared, back to the suggested, the editor still open')
    search().press('Escape')
    check(until(lambda: d.locator(E).count() == 0), 'Escape again: closed')

    # the picked most: suggested first (after the logo); typed in the box: a letter, made a capital
    edit('.tc-group[data-id="G"] .group-head')
    check(grid()[:7] == FAMILY + ['🚀'], f'the emoji picked here: suggested, after the logos {grid()[:7]}')
    d.fill(f'{E} .sym-box', 'q')
    check(d.input_value(f'{E} .sym-box') == 'Q' and 'letter' in d.get_attribute(f'{E} .sym-box', 'class'), 'typed in the box: a letter, as a capital, drawn as one')
    save()
    check(until(lambda: sym('G') == 'Q'), f'saved ({sym("G")})')

    # a folder: its box, empty, its line icon; a picture uploaded, then offered again under Pictures in use
    edit('.folder-head')
    check(d.locator(f'{E} .sym-wrap.blank .sym-default svg').count() == 1, "a folder's empty box: its line icon")
    png = os.path.join(tempfile.mkdtemp(), 'p.png'); open(png, 'wb').write(PNG)
    d.set_input_files(f'{E} .sym-row input[type=file]', png)
    check(until(lambda: d.locator(f'{E} .sym-wrap.is-pic .sym-view img').count() == 1) and d.input_value(f'{E} .sym-box') == '', 'uploaded: the picture in the box')
    save()
    check(until(lambda: sym('F').startswith('data:image/')), 'saved, kept small in the data')
    pic = sym('F')
    edit('.tc-group[data-id="G"] .group-head')
    keys = d.eval_on_selector_all(f'{E} .emoji-tabs button', 'els => els.map(e => e.dataset.tab)')
    check(keys[:3] == ['suggested', 'pictures', 'letters'], f'a picture in use: its tab {keys[:3]}')
    check(grid()[:7] == FAMILY + [pic], 'and suggested, after the logos')
    d.click(f'{E} .emoji-tabs button[data-tab="pictures"]')
    check(until(lambda: grid() == [pic]), 'Pictures in use: it')
    d.click(f'{E} .emoji-grid button[data-emoji^="data:"]')
    check(until(lambda: d.locator(f'{E} .sym-wrap.is-pic').count() == 1), 'picked again: in the box')
    # cleared by its ×
    d.hover(f'{E} .sym-wrap'); d.click(f'{E} .sym-clear')
    check(until(lambda: d.locator(f'{E} .sym-wrap.blank').count() == 1), 'cleared by its ×')
    save()
    check(until(lambda: sym('G') == ''), f'saved without one ({sym("G")!r})')

    # a file dropped on the field: it shows it takes it; dropped, the picture in the box
    edit('.ws-item:has-text("Any")')
    DROP = '''([sel, data]) => { const dt = new DataTransfer();
      dt.items.add(new File([Uint8Array.from(atob(data), c => c.charCodeAt(0))], 'dropped.png', { type: 'image/png' }));
      const el = document.querySelector(sel), r = el.getBoundingClientRect(), at = { bubbles: true, cancelable: true, dataTransfer: dt, clientX: r.x + 5, clientY: r.y + 5 };
      el.dispatchEvent(new DragEvent('dragenter', at)); el.dispatchEvent(new DragEvent('dragover', at));
      // (the field's look is React's, drawn a frame or so later: up to 10 frames, as a person's drag goes on over it)
      return new Promise((ok) => { let n = 0; const look = () => { const on = el.closest('.sym-field').classList.contains('drop-on')
        if (on || ++n >= 10) { el.dispatchEvent(new DragEvent('drop', at)); ok(on) } else { el.dispatchEvent(new DragEvent('dragover', at)); requestAnimationFrame(look) } }
        requestAnimationFrame(look) }) }'''
    on = d.evaluate(DROP, [f'{E} .emoji-search', base64.b64encode(PNG).decode()])
    check(on and until(lambda: d.locator(f'{E} .sym-wrap.is-pic').count() == 1), 'a file dragged over: the field shows it takes it; dropped: in the box')
    check(d.locator(f'{E} .sym-field.drop-on').count() == 0, 'and the field plain again')
    save()
    check(until(lambda: sym('Any').startswith('data:image/')), "the workspace's symbol: the dropped picture")
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()
done()
