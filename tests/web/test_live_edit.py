"""The editor shows its changes on the board as they're typed, as 1.x's (showPreview): a group's name, symbol, colour and note on its card;
a link's name, symbol and description on its row (not its address: kept as it was until saved); a folder's name and symbol; a category's
name on its tab; a workspace's name and symbol in the sidebar and the heading, its description in the heading. Never a change of the
doc while typed (another dashboard here sees nothing of it); Save keeps it as one change (Ctrl+Z takes it back); Esc, Cancel, the × and
a click outside put it back as it was, the doc untouched. A symbol that changes springs in, the old one shrinking away where it was.
Saved elsewhere meanwhile: shown under the draft, and in the editor's fields not edited here; a name changed elsewhere cross-fades. On a computer and a 390px phone."""
from common import *

WS = [W('Home', [C('General', [G('Inbox', [L('h1'), F('Fo', [L('f1')])], 0), G('Reading', [L('r1')], 1)]), C('Other', [G('O', [L('o1')])])]),
      W('Spare', [C('S', [G('Sg', [L('s1')])])])]
E = '#editor'
# (every animation started from now on: on what, its keyframes)
WATCH = """() => { window.__anims = []; if (Element.prototype.__watched) return; Element.prototype.__watched = true; const a = Element.prototype.animate;
  Element.prototype.animate = function (k, o) { window.__anims.push({ cls: String(this.className?.baseVal ?? this.className), ks: JSON.stringify(k) }); return a.call(this, k, o) } }"""
serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)

    def run(d, phone):
        tag = ' (phone)' if phone else ''
        card = lambda gid, sel: d.locator(f'.tc-group[data-id="{gid}"] > .group-head {sel}')
        anims = lambda: d.evaluate('window.__anims')
        sprang = lambda: any('scale(.6)' in a['ks'] or 'scale(0.6)' in a['ks'] for a in anims())
        shrank = lambda: any('swap-leaving' in a['cls'] for a in anims())

        def edit(sel, how='right'):
            if how == 'dbl': d.dblclick(sel)
            else: d.click(sel, button='right'); d.get_by_role('menuitem', name='Edit…').click()
            d.wait_for_selector(E)

        def gone(): return until(lambda: d.locator(E).count() == 0)

        def typed(sel, text):
            d.fill(f'{E} {sel}', text)

        # ---- a group: name, symbol, colour, note; Esc puts it back
        before = doc(d)
        edit('.tc-group[data-id="Inbox"] .group-head')
        typed('input[name=name]', 'Inbox live')
        check(until(lambda: card('Inbox', '.node-line .name').inner_text() == 'Inbox live'), f'a group: its name on the card as typed{tag}')
        check(find(d, 'Inbox')['name'] == 'Inbox', f'not in the doc{tag}')
        d.evaluate(WATCH)
        typed('input[name=symbol]', '🐱')
        check(until(lambda: card('Inbox', '.node-sym').count() == 1 and '🐱' in card('Inbox', '.node-sym').inner_text()), f'its symbol on the card{tag}')
        check(until(sprang), f'the new symbol springs in{tag}')
        d.evaluate(WATCH)
        typed('input[name=symbol]', '🐶')
        check(until(lambda: '🐶' in card('Inbox', '.node-sym').inner_text()), f'another symbol{tag}')
        check(until(shrank) and sprang(), f'the old one shrinks away as the new one springs in{tag}')
        d.click(f'{E} [data-color="blue"]')
        check(until(lambda: d.locator('.tc-group[data-id="Inbox"]').get_attribute('data-color') == 'blue'), f'its colour on the card{tag}')
        typed('textarea[name=note]', 'live note')
        check(until(lambda: 'live note' in d.locator('.tc-group[data-id="Inbox"] .note').inner_text()), f'its note on the card{tag}')
        check(doc(d) == before, f'the doc untouched while typing{tag}')
        d.evaluate(WATCH)
        d.keyboard.press('Escape'); gone()
        check(until(lambda: card('Inbox', '.node-line .name').inner_text() == 'Inbox' and card('Inbox', '.node-sym').count() == 0
                    and d.locator('.tc-group[data-id="Inbox"]').get_attribute('data-color') is None and d.locator('.tc-group[data-id="Inbox"] .note').count() == 0),
              f'Esc: back as it was{tag}')
        check(shrank(), f'the symbol shrinks away going back{tag}')
        check(doc(d) == before, f'and the doc unchanged{tag}')

        # ---- saved: kept as one change, Ctrl+Z takes it back
        edit('.tc-group[data-id="Inbox"] .group-head')
        typed('input[name=name]', 'Kept'); typed('input[name=symbol]', '📚')
        d.click(f'{E} button[type=submit]'); gone()
        g = until(lambda: (lambda g: g['name'] == 'Kept' and g)(find(d, 'Inbox')))
        check(g and g['symbol'] == '📚', f'saved: in the doc{tag}')
        d.wait_for_timeout(300)
        check(card('Inbox', '.node-line .name').inner_text() == 'Kept' and '📚' in card('Inbox', '.node-sym').inner_text(), f'and on the card{tag}')
        d.keyboard.press('Control+z')
        check(until(lambda: find(d, 'Inbox')['name'] == 'Inbox' and find(d, 'Inbox')['symbol'] == ''), f'one Ctrl+Z: back as it was (one undo step){tag}')
        check(until(lambda: card('Inbox', '.node-line .name').inner_text() == 'Inbox' and card('Inbox', '.node-sym').count() == 0), f'on the card too{tag}')

        # ---- a link: name, symbol, description as typed; its address not till saved; Cancel puts it back
        before = doc(d)
        row = lambda sel: d.locator(f'.item[data-id="h1"] > .link-row {sel}')
        href = d.locator('.item[data-id="h1"] > .link-row').get_attribute('href')
        edit('.item[data-id="h1"] > .link-row')
        typed('input[name=name]', 'Home page')
        check(until(lambda: row('.name').inner_text() == 'Home page'), f'a link: its name on its row{tag}')
        d.evaluate(WATCH)
        typed('input[name=symbol]', '⭐')
        check(until(lambda: row('> .sym').count() == 1 and '⭐' in row('> .sym').inner_text()), f'its symbol in place of its icon{tag}')
        check(until(shrank) and sprang(), f'the icon shrinks away, the symbol springs in{tag}')
        typed('textarea[name=description]', 'about it')
        check(until(lambda: row('.desc').count() == 1 and row('.desc').inner_text() == 'about it'), f'its description{tag}')
        typed('input[name=url]', 'https://example.com/x')
        d.wait_for_timeout(200)
        check(d.locator('.item[data-id="h1"] > .link-row').get_attribute('href') == href, f'its address: not till saved{tag}')
        d.click(f'{E} #editor-cancel'); gone()
        check(until(lambda: row('.name').inner_text() == 'h1' and row('> .sym').count() == 0 and row('.desc').count() == 0), f'Cancel: back as it was{tag}')
        check(doc(d) == before, f'the doc unchanged{tag}')

        # ---- a folder: name and symbol; the × puts it back
        head = lambda sel: d.locator(f'.item[data-id="Fo"] > .folder-head {sel}')
        edit('.item[data-id="Fo"] > .folder-head')
        typed('input[name=name]', 'Stack')
        d.evaluate(WATCH)
        typed('input[name=symbol]', '📦')
        check(until(lambda: head('.name').inner_text() == 'Stack' and '📦' in head('> .sym').inner_text()), f'a folder: its name and symbol{tag}')
        check(until(lambda: shrank() and sprang()), f'its symbol springs in, the folder icon shrinking away{tag}')
        d.click(f'{E} [data-slot="dialog-close"]'); gone()
        check(until(lambda: head('.name').inner_text() == 'Fo' and head('> .sym-icon').count() == 1), f'the ×: back as it was{tag}')
        check(doc(d) == before, f'the doc unchanged{tag}')

        # ---- a category: its name on its tab; a click outside puts it back
        tab = d.locator('.cat-tab[data-id="Other"] .name')
        edit('.cat-tab[data-id="Other"]')
        typed('input[name=name]', 'Elsewhere')
        check(until(lambda: tab.inner_text() == 'Elsewhere'), f'a category: its name on its tab{tag}')
        d.mouse.click(4, 4)
        gone()
        check(until(lambda: tab.inner_text() == 'Other'), f'a click outside: back as it was{tag}')
        check(doc(d) == before, f'the doc unchanged{tag}')

        # ---- a workspace: name and symbol in the sidebar and the heading, its description there; saved, Ctrl+Z
        edit('#ws-head .ws-title', 'dbl')
        typed('input[name=name]', 'House')
        check(until(lambda: d.locator('#ws-head h1').inner_text() == 'House'), f'a workspace: its name in the heading{tag}')
        d.evaluate(WATCH)
        typed('input[name=symbol]', '🏠')
        check(until(lambda: '🏠' in d.locator('#ws-head .ws-sym').inner_text()), f'its symbol there{tag}')
        check(until(sprang), f'springing in{tag}')
        typed('textarea[name=description]', 'where I live')
        check(until(lambda: d.locator('#ws-head .desc').inner_text() == 'where I live'), f'its description there{tag}')
        if not phone:
            check(d.locator('.ws-item[data-id="Home"] .name').inner_text() == 'House' and '🏠' in d.locator('.ws-item[data-id="Home"] .sym-slot').inner_text(), 'and in the sidebar')
        check(doc(d) == before, f'the doc untouched while typing{tag}')
        d.click(f'{E} button[type=submit]'); gone()
        w = until(lambda: (lambda w: w['name'] == 'House' and w)(find(d, 'Home')))
        check(w and w['symbol'] == '🏠' and w['description'] == 'where I live', f'saved{tag}')
        d.keyboard.press('Control+z')
        check(until(lambda: find(d, 'Home')['name'] == 'Home' and d.locator('#ws-head h1').inner_text() == 'Home' and d.locator('#ws-head .ws-sym').count() == 0),
              f'one Ctrl+Z: back{tag}')

    # ---------- a computer
    d = dashboard(ctx, sw, WS)
    run(d, False)

    # another dashboard here sees nothing of what's typed; a change it saves shows under the draft, and in the fields not edited here
    with ctx.expect_page() as info:
        sw.evaluate(f"chrome.windows.create({{url: '{URL}', type: 'popup', width: 1300, height: 800}})")
    e = info.value; e.errors = []; e.on('pageerror', lambda x: e.errors.append(str(x))); e.wait_for_selector('[data-ready]')
    d.bring_to_front()
    d.click('.tc-group[data-id="Reading"] .group-head', button='right'); d.get_by_role('menuitem', name='Edit…').click()
    d.fill(f'{E} input[name=name]', 'Draft name')
    check(until(lambda: d.locator('.tc-group[data-id="Reading"] .node-line .name').inner_text() == 'Draft name'), 'the draft shown here')
    e.wait_for_timeout(500)
    check(e.locator('.tc-group[data-id="Reading"] .node-line .name').inner_text() == 'Reading', 'the other dashboard: not')
    e.bring_to_front()
    e.click('.tc-group[data-id="Reading"] .group-head', button='right'); e.get_by_role('menuitem', name='Edit…').click()
    e.fill(f'{E} input[name=name]', 'Theirs'); e.click(f'{E} [data-color="green"]'); e.click(f'{E} button[type=submit]')
    until(lambda: e.locator(E).count() == 0)
    d.bring_to_front()
    check(until(lambda: d.locator('.tc-group[data-id="Reading"]').get_attribute('data-color') == 'green'), "saved elsewhere: its colour shows under the draft")
    check(d.locator('.tc-group[data-id="Reading"] .node-line .name').inner_text() == 'Draft name', 'the name typed here still shown')
    check(until(lambda: d.locator(f'{E} [data-color="green"]').get_attribute('aria-checked') == 'true'), "the editor's colour (not edited here) follows")
    e.evaluate(WATCH)
    d.click(f'{E} button[type=submit]'); until(lambda: d.locator(E).count() == 0)
    r = until(lambda: (lambda g: g['name'] == 'Draft name' and g)(find(d, 'Reading')))
    check(r and r['color'] == 'green', f'saved over it: the name typed here, the colour saved there ({r and [r["name"], r["color"]]})')
    check(until(lambda: e.locator('.tc-group[data-id="Reading"] .node-line .name').inner_text() == 'Draft name'), 'and the other dashboard has it')
    fades = lambda: [a for a in e.evaluate('window.__anims') if 'swap-leaving' in a['cls'] and 'scale' not in a['ks']]
    check(until(lambda: len(fades()) >= 1), "there, the name changed elsewhere cross-fades: the old fading out where it was (1.x's relabel)")
    check(not d.errors and not e.errors, f'no page errors {d.errors} {e.errors}')
    e.close()
    # (back as it was, for the phone)
    d.evaluate("""new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const s = r.result.transaction('kv', 'readwrite').objectStore('kv'); const q = s.get('doc'); q.onsuccess = () => {
      const g = q.result.workspaces[0].categories[0].groups.find((x) => x.id === 'Reading'); g.name = 'Reading'; g.color = ''; s.put(q.result, 'doc').onsuccess = ok } } })""")
    d.close()

    # ---------- a phone
    d = dashboard(ctx, sw, WS, size=(390, 844))
    run(d, True)
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()
