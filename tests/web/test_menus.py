"""Right-click menus (62_context_menus.md, csw-studio's 07): each kind's rows, groups and order, read as they are; the one submenu, Add ▸
(a group's and a folder's), by the mouse, by the keys (→, ←, Esc) and by a finger (in place, a Back row); A link and A folder there each
open their editor. The commands themselves are tested where they always were."""
from common import *
from harness import CHROMES

WS = [W('Home', [C('General', [G('Reading', [L('r1'), L('r2'), F('Papers', [L('p1')])], 0), G('Later', [L('l1')], 1)]), C('Trips', [G('T', [L('t1')])])]),
      W('Studio', [C('S', [G('Sg', [L('s1')])])])]
READ = """() => { const m = [...document.querySelectorAll('[role=menu]')][0]; if (!m) return null; const out = [[]]
  for (const e of m.querySelectorAll(':scope [role=menuitem], :scope [role=separator], :scope [data-slot$=separator]')) {
    if (e.closest('[role=menu]') !== m) continue
    if (e.getAttribute('role') !== 'menuitem') { if (out.at(-1).length) out.push([]) } else out.at(-1).push(e.innerText.replace(/\\s+/g, ' ').trim()) }
  return out.filter((g) => g.length) }"""
WANT = {
    'group': [['Open all (3) O', 'Open all in a new window W'], ['Edit… E', 'Note N', 'Add'], ['Sort by name S', 'Remove duplicate links', 'Save tabs here by default'], ['Move to trash D']],
    'folder': [['Open all (1) O', 'Open all in a new window W'], ['Edit… E', 'Add'], ['Sort by name S'], ['Move to trash D']],
    'link': [['Open O', 'Open in a new window W'], ['Edit… E'], ['Copy address C'], ['Move to trash D']],
    'category': [['Edit… E'], ['Move to trash D']],
    'workspace': [['Edit… E'], ['Move to trash D']],
    'picked links': [['Open 2 links O', 'Open all in a new window W'], ['Copy addresses C'], ['Clear selection X'], ['Move 2 to trash D']],
    'picked groups': [['Open 4 links O', 'Open all in a new window W', 'Fold', 'Unfold'], ['Clear selection X'], ['Move 2 to trash D']],
    'open tab': [['Save tab to “Reading” S', 'Suspend tab Z'], ['Move to a new window W'], ['Close tab D']],
}
row = lambda i: f'.item[data-id="{i}"] > :is(.link-row, .folder-head)'
HEAD = {'position': {'x': 150, 'y': 14}}  # (a card's head's empty space: a Ctrl-click there picks the card)
menus = lambda d: d.locator('[role=menu]').count()


def put(d, ws):
    d.evaluate("""(ws) => new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const s = r.result.transaction('kv', 'readwrite').objectStore('kv'); const q = s.get('doc')
      q.onsuccess = () => { q.result.workspaces = ws; s.put(q.result, 'doc'); s.delete('pristine'); s.transaction.oncomplete = () => ok() } } })""", ws)
    d.reload(); d.wait_for_selector('.tc-group[data-id="Reading"]')


serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS, size=(1300, 860))

    def read(name, sel, **kw):
        d.click(sel, button='right', **kw); until(lambda: menus(d) > 0, 4); d.wait_for_timeout(300)
        got = d.evaluate(READ)
        check(got == WANT[name], f'{name}: its rows, in their groups ({got})')
        d.keyboard.press('Escape'); until(lambda: menus(d) == 0, 3); d.wait_for_timeout(250)

    read('group', '.tc-group[data-id="Reading"] .group-head', **HEAD); read('folder', row('Papers')); read('link', row('r1'))
    read('category', '.cat-tab[data-id="General"]'); read('workspace', '.ws-item[data-id="Home"]')
    d.click(row('r1'), modifiers=['Shift']); d.click(row('r2'), modifiers=['Shift']); read('picked links', row('r2')); d.keyboard.press('Escape')
    d.click('.tc-group[data-id="Reading"] .group-head', modifiers=['Control'], **HEAD); d.click('.tc-group[data-id="Later"] .group-head', modifiers=['Control'], **HEAD)
    read('picked groups', '.tc-group[data-id="Later"] .group-head', **HEAD); d.keyboard.press('Escape')
    here = sw.evaluate("chrome.windows.getLastFocused().then((w) => w.id)"); sw.evaluate(f"chrome.tabs.create({{windowId: {here}, url: '{page_url('x1')}', active: false}})")
    if not d.locator('#windows').count(): d.click('#tabs-toggle')
    until(lambda: d.locator('#windows .tab-row[data-url$="?x1"]').count() == 1, 8); read('open tab', '#windows .tab-row[data-url$="?x1"]')

    # Add ▸ by the mouse: beside its row; A link opens the link's editor, A folder the folder's
    sub = lambda: [x.strip() for x in d.locator('[role=menu]').nth(1).locator('[role=menuitem]').all_inner_texts()] if menus(d) > 1 else None
    for what, field in (('A link', 'url'), ('A folder', 'name')):
        d.click('.tc-group[data-id="Reading"] .group-head', button='right', **HEAD); until(lambda: menus(d) == 1, 4)
        d.get_by_role('menuitem', name='Add').hover()
        check(until(lambda: sub() == ['A link', 'A folder'], 3), f'Add ▸, by the mouse: its submenu beside it ({sub()})')
        d.locator('[role=menu]').nth(1).get_by_role('menuitem', name=what).click()
        check(until(lambda: d.locator(f'#editor input[name={field}]').is_visible(), 4) and menus(d) == 0, f'{what}: its editor, the menu gone')
        d.keyboard.press('Escape'); until(lambda: not d.locator('#editor').count(), 4); d.wait_for_timeout(300)

    # by the keys: → opens it, ← and Esc go back to its row, the menu still there
    d.click(row('Papers'), button='right'); until(lambda: menus(d) == 1, 4); d.wait_for_timeout(250)
    for _ in range(8):
        if d.evaluate("document.activeElement?.innerText?.trim()") == 'Add': break
        d.keyboard.press('ArrowDown'); d.wait_for_timeout(80)
    d.keyboard.press('ArrowRight'); check(until(lambda: sub() == ['A link', 'A folder'], 3), 'by the keys: → opens it')
    d.keyboard.press('ArrowLeft'); check(until(lambda: menus(d) == 1, 3) and d.evaluate("document.activeElement?.innerText?.trim()") == 'Add', '← goes back to its row')
    d.keyboard.press('ArrowRight'); until(lambda: menus(d) == 2, 3); d.keyboard.press('Escape')
    check(until(lambda: menus(d) == 1, 3), 'Esc goes back too, the menu still open')
    d.keyboard.press('Escape'); until(lambda: menus(d) == 0, 3)
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()

    # by a finger: a long press; Add opens in place, with Back
    b = p.chromium.launch(executable_path=str(CHROMES[-1]) if CHROMES else None, args=['--headless=new'])
    t = b.new_context(has_touch=True, is_mobile=True, viewport={'width': 390, 'height': 844}); f = t.new_page(); f.errors = []; f.on('pageerror', lambda e: f.errors.append(str(e)))
    f.goto(URL); f.wait_for_selector('[data-ready]'); put(f, WS); cdp = t.new_cdp_session(f)
    bx = f.locator('.tc-group[data-id="Reading"] .group-head').bounding_box(); x, y = bx['x'] + 150, bx['y'] + 14
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]}); f.wait_for_timeout(900); cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    check(until(lambda: menus(f) == 1, 4), 'a phone: a long press, its menu')
    f.wait_for_timeout(400); f.get_by_role('menuitem', name='Add').tap(); f.wait_for_timeout(500)
    rows = lambda: [x.strip() for x in f.locator('[role=menu]').last.locator('[role=menuitem]').all_inner_texts()]
    check(menus(f) == 1 and f.locator('[role=menu] [data-back]').count() == 1 and rows()[1:] == ['A link', 'A folder'], f'Add: in place, with Back ({rows()})')
    f.locator('[role=menu] [data-back]').tap(); f.wait_for_timeout(500)
    check(f.locator('[role=menu] [data-back]').count() == 0 and 'Add' in rows(), f'Back: the menu again ({rows()})')
    f.keyboard.press('Escape'); until(lambda: menus(f) == 0, 3)

    # a menu's button by a finger (corecat 1.8): opens as a short tap is let go of, not as it comes down nor when it's moved; a tap closes it
    def finger(kind, at=None): cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [{'x': at[0], 'y': at[1]}] if at else []})
    def button(sel, name):
        bx = f.locator(sel).bounding_box(); at = (bx['x'] + bx['width'] / 2, bx['y'] + bx['height'] / 2)
        finger('touchStart', at); f.wait_for_timeout(200); down = menus(f); finger('touchEnd')
        check(down == 0 and until(lambda: menus(f) == 1, 3), f'{name}: opens as the finger lets go ({down} as it came down)')
        f.wait_for_timeout(400); check(menus(f) == 1, f'{name}: and stays open')
        f.touchscreen.tap(*at); check(until(lambda: menus(f) == 0, 3), f'{name}: a tap on it again closes it'); f.wait_for_timeout(400)
        check(menus(f) == 0, f'{name}: and it stays closed')
        finger('touchStart', at); [(finger('touchMove', (at[0], at[1] - i * 8)), f.wait_for_timeout(16)) for i in range(1, 8)]; finger('touchEnd'); f.wait_for_timeout(500)
        check(menus(f) == 0, f'{name}: a finger that moves from it opens nothing')
    button('.tc-group[data-id="Reading"] .node-tools [aria-haspopup=menu]', "a card's ⋯")
    f.locator('#topbar .panel-toggle').tap(); f.wait_for_selector('#side-language'); f.wait_for_timeout(600)
    button('#side-language', 'the language row in the drawer')
    check(not f.errors, f'no page errors {f.errors}')
    b.close()
done()
