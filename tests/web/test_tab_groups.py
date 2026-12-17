"""Tab groups following groups (D6): a group's "Open all" (groupTabs on) opens its links in a Chrome tab group titled and coloured like it
(an emoji symbol first, the logo as a cat, a letter left out), a folder's in its group's colour; renamed, given another symbol or colour,
the group's tab group follows, and its folders' too; the setting off, no tab group. (1.x's test_tab_groups.py)"""
from common import *

WS = [W('TG', [C('C', [
    G('Reading', [L('a1'), L('a2'), F('Papers', [L('p1'), L('p2')])], 0, color='cyan', symbol='📚'),
    G('Logo', [L('b1')], 1, color='purple', symbol=':tabcat:'),
    G('Letter', [L('c1')], 2, symbol='A'),
])])]
GROUPS = """async () => { const out = []; for (const g of await chrome.tabGroups.query({})) { const tabs = await chrome.tabs.query({ groupId: g.id });
  out.push([g.title, g.color, tabs.map(t => (t.pendingUrl || t.url).split('?')[1]).join(',')]) } return out.sort() }"""
RESET = """async () => { for (const t of await chrome.tabs.query({})) if ((t.pendingUrl || t.url || '').includes('/page?')) await chrome.tabs.remove(t.id) }"""
OPEN_ALL = '.tc-group[data-id="{}"] [aria-label="Open all"]'


def drag(d, src, dst, where=0.5):
    s, t = d.locator(src).bounding_box(), d.locator(dst).bounding_box()
    sx, sy, tx, ty = s['x'] + 30, s['y'] + s['height'] / 2, t['x'] + t['width'] / 2, t['y'] + t['height'] * where
    d.mouse.move(sx, sy); d.mouse.down()
    for i in range(1, 21): d.mouse.move(sx + (tx - sx) * i / 20, sy + (ty - sy) * i / 20); d.wait_for_timeout(16)
    for k in range(3): d.mouse.move(tx + k % 2, ty); d.wait_for_timeout(60)
    d.mouse.up()

serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS)

    def opened(fn, want=None):
        sw.evaluate(RESET); time.sleep(.3); fn()
        if want: until(lambda: sw.evaluate(GROUPS) == want)
        else: time.sleep(1.2)
        return sw.evaluate(GROUPS)

    g = opened(lambda: d.click(OPEN_ALL.format('Reading')), [['📚 Reading', 'cyan', 'a1,a2,p1,p2']])
    check(g == [['📚 Reading', 'cyan', 'a1,a2,p1,p2']], f'a group: one tab group, its emoji symbol first, its colour {g}')
    check(until(lambda: d.locator('#windows .tab-row[data-tg="cyan"]').count() == 4), 'shown in the open tabs panel by its colour')

    def edit(gid, name=None, color=None):
        d.click(f'.tc-group[data-id="{gid}"] [aria-label="More"]')
        d.get_by_role('menuitem', name='Edit…').click()
        if name is not None: d.fill('#editor input[name=name]', name)
        if color: d.click(f'#editor [data-color="{color}"]')
        d.click('#editor button[type=submit]')
        until(lambda: d.locator('#editor').count() == 0)
        # (saved, not only shown: the editor's draft shows on the board, and the tab group follows it, before the save is in)
        until(lambda: (name is None or find(d, gid)['name'] == name) and (not color or find(d, gid)['color'] == color))

    edit('Reading', name='Books')
    check(until(lambda: sw.evaluate(GROUPS) == [['📚 Books', 'cyan', 'a1,a2,p1,p2']]), f'renamed: its tab group follows {sw.evaluate(GROUPS)}')
    edit('Reading', color='blue')
    check(until(lambda: sw.evaluate(GROUPS) == [['📚 Books', 'blue', 'a1,a2,p1,p2']]), f'another colour: followed {sw.evaluate(GROUPS)}')
    d.keyboard.press('Control+z')
    check(until(lambda: sw.evaluate(GROUPS) == [['📚 Books', 'cyan', 'a1,a2,p1,p2']]), f'Ctrl+Z: back as it was {sw.evaluate(GROUPS)}')

    # a folder dragged onto the open tabs panel: opened there, in a tab group of its own in its group's colour, which follows it
    g = opened(lambda: drag(d, '.folder[data-id="Papers"] > .folder-head', '#windows .win:first-child .win-head'), [['Papers', 'cyan', 'p1,p2']])
    check(g == [['Papers', 'cyan', 'p1,p2']], f"a folder dragged onto the panel: its own tab group, in its group's colour {g}")
    edit('Reading', color='green')
    check(until(lambda: sw.evaluate(GROUPS) == [['Papers', 'green', 'p1,p2']]), f"the group's colour changed: the folder's tab group follows {sw.evaluate(GROUPS)}")
    # a link dragged onto the panel: opened there, where it's dropped
    here = int(d.locator('#windows .win').first.get_attribute('data-window'))
    first = d.evaluate("document.querySelector('#windows .win .tab-row').dataset.url")
    drag(d, '.tc-group[data-id="Reading"] .link-row:has-text("a2")', f'#windows .win:first-child .tab-row[data-url="{first}"]', 0.2)
    check(until(lambda: sw.evaluate(f"chrome.tabs.query({{windowId: {here}}}).then(ts => ts.map(t => t.url || t.pendingUrl))").__contains__(page_url('a2'))), 'a link dragged onto the panel: opened in that window')
    order = sw.evaluate(f"chrome.tabs.query({{windowId: {here}}}).then(ts => ts.map(t => t.url || t.pendingUrl))")
    check(order.index(page_url('a2')) == order.index(first) - 1, f'before the tab it was dropped on ({order})')

    g = opened(lambda: d.click(OPEN_ALL.format('Logo')), [['🐱 Logo', 'purple', 'b1']])
    check(g == [['🐱 Logo', 'purple', 'b1']], f'the logo as a symbol: a cat in the title {g}')
    g = opened(lambda: d.click(OPEN_ALL.format('Letter')), [['Letter', 'grey', 'c1']])
    check(g == [['Letter', 'grey', 'c1']], f'a letter symbol: left out of the title; no colour: grey {g}')

    # deleted: its tab group left as it is
    d.click('.tc-group[data-id="Letter"] [aria-label="More"]'); d.get_by_role('menuitem', name='Move to trash').click()
    time.sleep(1)
    check(sw.evaluate(GROUPS) == [['Letter', 'grey', 'c1']], f'the group deleted: its tab group left {sw.evaluate(GROUPS)}')

    # the setting off: no tab group
    d.evaluate("""new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const s = r.result.transaction('kv', 'readwrite').objectStore('kv'); const q = s.get('doc'); q.onsuccess = () => { q.result.look.groupTabs = false; s.put(q.result, 'doc').onsuccess = ok } } })""")
    d.reload(); d.wait_for_selector('[data-ready]')
    g = opened(lambda: d.click(OPEN_ALL.format('Logo')))
    check(g == [] and sum('/page?b1' in (t['url'] or '') for t in tabs(sw)) == 1, f'groupTabs off: opened, no tab group {g}')
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()
done()
