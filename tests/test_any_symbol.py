# Whatever the kind, any symbol: a link an emoji (its page's icon until then, and again once cleared), a group the icon
# of a site whose address is put in the search, a folder an image uploaded, a workspace the image at an address. One
# of the two is kept: picking an emoji drops the picture.
import base64, os, tempfile
from harness import *

ws = workspace('Any', [group('G', [link('a', 'https://example.com/'), folder('F', [link('b')])])])
NODES = "chrome.storage.local.get('tabcat').then(r => { const out = {}; const walk = (n) => { out[n.id] = { symbol: n.symbol || '', icon: n.icon || '' }; (n.categories || n.groups || n.items || []).forEach(walk); }; r.tabcat.workspaces.filter(w => w.id === 'Any').forEach(walk); return out; })"
PNG = os.path.join(tempfile.mkdtemp(), 'mine.png')
open(PNG, 'wb').write(base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAgAAAAICAIAAABLbSncAAAAEklEQVR4nGP4z8CAFWEXHbQSACj/P8Fu7N9hAAAAAElFTkSuQmCC'))

serve()
errors = []
with sync_playwright() as p:
    ctx, sw = launch(p)
    d = dashboard(ctx, errors)
    seed(sw, d, ws)
    def edit(sel):  # (its menu's Edit)
        d.click(sel, button='right'); settle(d); d.keyboard.press('e'); d.wait_for_selector('dialog[open] .emoji-search'); settle(d)
    def save(id_, want):
        d.locator('dialog[open] .btn.primary').click()
        check(until(lambda: sw.evaluate(NODES)[id_] == want, 5), f'saved: { {k: v[:40] for k, v in sw.evaluate(NODES)[id_].items()} }')
    search = lambda: d.locator('dialog[open] .emoji-search')

    # a link: an emoji, in its icon's place
    edit('#board .link-row')
    check(d.is_visible('dialog[open] .sym-wrap.blank .sym-default img'), "a link's box, empty: its page's icon, faint")
    search().fill('rocket'); d.wait_for_selector('dialog[open] .emoji-grid button[data-emoji="🚀"]')
    d.click('dialog[open] .emoji-grid button[data-emoji="🚀"]')
    save('a', {'symbol': '🚀', 'icon': ''})
    check(until(lambda: d.inner_text('#board .link-row > .sym') == '🚀'), 'its row: the emoji, where its icon was')

    # a group: a site's icon, by its address in the search (the site's icon offered first)
    edit('#board .group .group-head')
    search().fill('github.com'); d.wait_for_selector('dialog[open] .emoji-grid button[data-emoji^="site:"]')
    first = d.locator('dialog[open] .emoji-grid button').first.get_attribute('data-emoji')
    check(first == 'site:https://github.com', f'an address: that site\'s icon, first ({first})')
    d.locator('dialog[open] .emoji-grid button').first.click()
    check(until(lambda: d.is_visible('dialog[open] .sym-wrap.is-pic .sym-pic-view img'), 2), 'in the box: the picture')
    save('G', {'symbol': '', 'icon': 'site:https://github.com'})
    check(until(lambda: d.is_visible('#board .group .node-sym .sym-pic img')), 'on its card: the picture')

    # a folder: an image of your own, uploaded
    edit('#board .folder-head')
    # (a photo: a 400x300 JPEG, made in the page)
    jpeg = d.evaluate("(() => { const c = document.createElement('canvas'); c.width = 400; c.height = 300; const x = c.getContext('2d'); x.fillStyle = '#c63'; x.fillRect(0, 0, 400, 300); x.fillStyle = '#36c'; x.fillRect(100, 75, 200, 150); return c.toDataURL('image/jpeg', .9).split(',')[1]; })()")
    JPEG = os.path.join(os.path.dirname(PNG), 'photo.jpg'); open(JPEG, 'wb').write(base64.b64decode(jpeg))
    d.set_input_files('dialog[open] .sym-row input[type=file]', JPEG)
    check(until(lambda: d.is_visible('dialog[open] .sym-wrap.is-pic')), 'uploaded: in the box')
    d.locator('dialog[open] .btn.primary').click()
    check(until(lambda: sw.evaluate(NODES)['F']['icon'].startswith('data:image/webp'), 5) and sw.evaluate(NODES)['F']['symbol'] == '', 'saved: the image, as WebP')
    size = d.evaluate("src => new Promise(r => { const i = new Image(); i.onload = () => r([i.naturalWidth, i.naturalHeight, src.length]); i.src = src; })", sw.evaluate(NODES)['F']['icon'])
    check(size[:2] == [128, 128] and size[2] < 20000, f'a photo shrunk to a 128 px square, a few KB {size}')
    check(until(lambda: d.is_visible('#board .folder-head > .sym-pic img')), 'in its row: the image')
    # an SVG stays one (the logo, 6 KB); a big, busy one becomes a WebP when that's smaller
    LOGO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'icons', 'logo.svg')
    BUSY = os.path.join(os.path.dirname(PNG), 'busy.svg')
    import random; random.seed(1)
    open(BUSY, 'w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">' + ''.join(
        f'<circle cx="{random.randint(0,512)}" cy="{random.randint(0,512)}" r="{random.randint(4,40)}" fill="#{random.randint(0,0xffffff):06x}"/>' for _ in range(2000)) + '</svg>')
    for path, kind, what in [(LOGO, 'svg+xml', 'an SVG kept as it is'), (BUSY, 'webp', 'a big SVG (%d KB) as a WebP' % (os.path.getsize(BUSY) // 1024))]:
        edit('#board .folder-head')
        d.set_input_files('dialog[open] .sym-row input[type=file]', path)
        d.wait_for_selector('dialog[open] .sym-wrap.is-pic'); d.locator('dialog[open] .btn.primary').click()
        check(until(lambda: sw.evaluate(NODES)['F']['icon'].startswith(f'data:image/{kind}'), 5), f"{what} ({sw.evaluate(NODES)['F']['icon'][:24]}, {len(sw.evaluate(NODES)['F']['icon'])})")
        settle(d)

    # the workspace: the image at an address (offered first, it being an image's), then an emoji instead: the picture goes
    edit('.ws-item:has(.name:text-is("Any"))')
    search().fill(URL + 'icons/icon32.png'); d.wait_for_selector('dialog[open] .emoji-grid button[data-pic-image]')
    check(d.locator('dialog[open] .emoji-grid button').first.get_attribute('data-pic-image') == '', "an image's address: that image, first")
    d.locator('dialog[open] .emoji-grid button').first.click()
    search().fill(''); d.wait_for_selector('dialog[open] .emoji-grid button[data-emoji="⭐"]'); d.click('dialog[open] .emoji-grid button[data-emoji="⭐"]')
    save('Any', {'symbol': '⭐', 'icon': ''})

    # pictures in use, offered again: right after the logo, before the emoji
    edit('.ws-item:has(.name:text-is("Any"))')
    folder_pic = sw.evaluate(NODES)['F']['icon']
    marks = d.eval_on_selector_all('dialog[open] .emoji-grid button', 'els => els.slice(0, 3).map(e => e.dataset.emoji)')
    check(set(marks[1:3]) == {folder_pic, 'site:https://github.com'} and d.is_visible('dialog[open] .emoji-grid button[data-emoji^="data:"] img'),
          f'the pictures in use, after the logo {[m[:24] for m in marks]}')
    d.locator('dialog[open] .emoji-grid button[data-emoji^="data:"]').click()
    save('Any', {'symbol': '', 'icon': folder_pic})

    # dropped on the symbol field: a file is uploaded; an image dragged from a page, its address offered
    DROP = '''([sel, kind, data]) => { const dt = new DataTransfer();
      if (kind === 'file') dt.items.add(new File([Uint8Array.from(atob(data), c => c.charCodeAt(0))], 'dropped.png', { type: 'image/png' }));
      else dt.setData('text/html', data);
      const el = document.querySelector(sel), r = el.getBoundingClientRect(), at = { bubbles: true, cancelable: true, dataTransfer: dt, clientX: r.x + 5, clientY: r.y + 5 };
      el.dispatchEvent(new DragEvent('dragenter', at)); el.dispatchEvent(new DragEvent('dragover', at));
      const on = el.closest('.field').classList.contains('drop-on'); el.dispatchEvent(new DragEvent('drop', at)); return on; }'''
    edit('#board .group .group-head')
    on = d.evaluate(DROP, ['dialog[open] .emoji-search', 'file', base64.b64encode(open(PNG, 'rb').read()).decode()])
    check(on and until(lambda: d.is_visible('dialog[open] .sym-wrap.is-pic')), 'a file dragged over: the field shows it takes it; dropped: in the box')
    check(not d.locator('dialog[open] .field.drop-on').count(), 'and the field plain again')
    d.locator('dialog[open] .btn.primary').click()
    check(until(lambda: sw.evaluate(NODES)['G']['icon'].startswith('data:image/'), 5), 'the dropped file saved as the picture')
    edit('#board .group .group-head')
    d.evaluate(DROP, ['dialog[open] .sym-wrap', 'html', f'<a href="https://example.com/"><img src="{URL}icons/icon48.png"></a>'])
    check(until(lambda: search().input_value() == URL + 'icons/icon48.png' and d.locator('dialog[open] .emoji-grid button').first.get_attribute('data-pic-image') == ''),
          f'an image from a page: its address in the search, the image first ({search().input_value()})')
    d.keyboard.press('Escape'); d.keyboard.press('Escape'); settle(d)  # (the first clears the search)

    # the picker's tabs: the suggested as it opens; pictures in use; letters; the emoji's groups. A search: none chosen,
    # and a tab chosen clears it
    edit('#board .link-row')
    tab = lambda: d.eval_on_selector('dialog[open] .emoji-tabs button.on', 'b => b.dataset.tab') if d.locator('dialog[open] .emoji-tabs button.on').count() else None
    grid = lambda: d.eval_on_selector_all('dialog[open] .emoji-grid button', 'els => els.map(e => e.dataset.emoji)')
    keys = d.eval_on_selector_all('dialog[open] .emoji-tabs button', 'els => els.map(e => e.dataset.tab)')
    check(keys[:3] == ['suggested', 'pictures', 'letters'] and keys[-1] == 'flags' and tab() == 'suggested', f'tabs {keys}, the suggested chosen')
    d.click('dialog[open] .emoji-tabs button[data-tab="pictures"]')
    check(until(lambda: grid() and all(e.startswith(('data:', 'site:', 'http')) for e in grid())), f'pictures: those in use {[e[:20] for e in grid()]}')
    d.click('dialog[open] .emoji-tabs button[data-tab="letters"]')
    check(until(lambda: 'A' in grid() and '9' in grid()), 'letters: A to Z, 0 to 9')
    d.click('dialog[open] .emoji-tabs button[data-tab="nature"]')
    check(until(lambda: '🐶' in grid() and '😀' not in grid(), 10), f'animals and nature ({len(grid())})')
    search().fill('rocket')
    check(until(lambda: '🚀' in grid()) and tab() is None, 'a search: its finds, no tab chosen')
    d.click('dialog[open] .emoji-tabs button[data-tab="flags"]')
    check(until(lambda: '🇰🇷' in grid(), 10) and search().input_value() == '' and tab() == 'flags', 'a tab chosen: the search cleared, the flags')
    d.click('dialog[open] .emoji-tabs button[data-tab="suggested"]')
    check(until(lambda: grid()[:1] == [':tabcat:'] or 'site:https://github.com' in grid()), 'back to the suggested')
    d.keyboard.press('Escape'); settle(d)

    # the link again: cleared, its page's icon again
    edit('#board .link-row')
    d.hover('dialog[open] .sym-wrap'); d.click('dialog[open] .sym-clear')
    save('a', {'symbol': '', 'icon': ''})
    check(until(lambda: d.locator('#board .link-row:has(.name:text-is("a")) > img.fav').count() == 1), "cleared: its page's icon again")
    check(not errors, f'no page errors {errors}')
    ctx.close()
done()
