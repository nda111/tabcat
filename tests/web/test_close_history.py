"""Closing tabs or a window from the open tabs panel is an undo step (D6, D5): Ctrl+Z (or the toast's Undo) opens them again where they
were, in their window and tab group (a window closed: as a new one, its tab group as it looked); Ctrl+Shift+Z closes them again; undoing
one close takes nothing else with it. (1.x's test_close_history.py)"""
from common import *

WS = [W('Home', [C('General', [G('Inbox', [L('h1')])])])]


def demo(sw, mark):
    return sw.evaluate(f"chrome.tabs.query({{}}).then(ts => ts.filter(t => (t.url || t.pendingUrl).includes('?{mark}')).sort((a, b) => a.windowId - b.windowId || a.index - b.index)"
                       ".map(t => ({ url: (t.url || t.pendingUrl).split('?')[1], group: t.groupId, window: t.windowId, index: t.index })))")


def look(sw, gid):
    return sw.evaluate(f"chrome.tabGroups.get({gid}).then(g => [g.title, g.color])")


serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS, look={'pinnedDashboard': False})  # (not pinned: it stays where it is)
    # a window of three tabs, the last two in a blue tab group "Work"
    sw.evaluate(f"""chrome.windows.create({{url: ['a1', 'a2', 'a3'].map(x => '{page_url('')}' + x), focused: false}}).then(async (w) => {{
      const g = await chrome.tabs.group({{tabIds: w.tabs.slice(1).map(t => t.id), createProperties: {{windowId: w.id}}}});
      await chrome.tabGroups.update(g, {{title: 'Work', color: 'blue'}}) }})""")
    row = lambda x: f'#windows .tab-row[data-url$="?{x}"]'
    check(until(lambda: d.locator(row('a3')).count() == 1 and d.locator('#windows .win').count() == 2), 'set up: a window with a tab group')
    before = demo(sw, 'a')
    win = before[0]['window']

    # tabs closed from the panel (two picked, its menu): Ctrl+Z opens them in their window, their tab group
    d.click(row('a2'), modifiers=['Control']); d.click(row('a3'), modifiers=['Control'])
    d.click(row('a3'), button='right')
    d.get_by_role('menuitem', name='Close 2 tabs').click()
    check(until(lambda: [t['url'] for t in demo(sw, 'a')] == ['a1']), 'the picked tabs closed from their menu')
    check(until(lambda: d.locator(row('a2')).count() == 0), 'gone from the panel')
    d.mouse.click(1000, 25); d.keyboard.press('Control+z')
    back = until(lambda: (lambda b: len(b) == 3 and b[1]['group'] > -1 and b)(demo(sw, 'a')))
    check(back and [t['url'] for t in back] == ['a1', 'a2', 'a3'] and all(t['window'] == win for t in back), f'Ctrl+Z: open again in their window, in their places {back}')
    check(back and back[1]['group'] == back[2]['group'] and look(sw, back[1]['group']) == ['Work', 'blue'], 'in their tab group')
    d.keyboard.press('Control+Shift+z')
    check(until(lambda: [t['url'] for t in demo(sw, 'a')] == ['a1']), 'Ctrl+Shift+Z: closed again')
    d.keyboard.press('Control+z')
    check(until(lambda: len(demo(sw, 'a')) == 3), 'and Ctrl+Z: back')
    # one tab closed by its row's button: the toast's Undo
    d.hover(row('a1')); d.click(f'{row("a1")} [aria-label="Close tab"]')
    check(until(lambda: [t['url'] for t in demo(sw, 'a')] == ['a2', 'a3']), "a tab's close button")
    d.locator('[data-sonner-toast]', has_text='Closed a tab').get_by_role('button', name='Undo').click()
    check(until(lambda: [t['url'] for t in demo(sw, 'a')] == ['a1', 'a2', 'a3'] and demo(sw, 'a')[0]['group'] == -1), "the toast's Undo: open again, first, out of the tab group")

    # the whole window closed (asked first): Ctrl+Z opens it again as one window, its tab group as it looked
    def close_window(n):
        time.sleep(.8)  # (the panel told of what's open)
        count = d.locator('#windows .win').count()
        d.locator('#windows .win').nth(n).locator('.win-head [aria-label="Close window"]').click()
        check(until(lambda: d.locator('#confirm').is_visible()) and '3 tabs' in d.inner_text('#confirm'), f"asked first, saying how many tabs ({d.inner_text('#confirm')!r})")
        d.click('#confirm-ok')
        until(lambda: d.locator('#windows .win').count() == count - 1)
    close_window(1)
    check(until(lambda: demo(sw, 'a') == []), 'the window closed')
    d.mouse.click(1000, 25); d.keyboard.press('Control+z')
    back = until(lambda: (lambda b: len(b) == 3 and b[1]['group'] > -1 and b)(demo(sw, 'a')))
    check(back and [t['url'] for t in back] == ['a1', 'a2', 'a3'] and len({t['window'] for t in back}) == 1, f'Ctrl+Z: open again, as one window {back}')
    check(back and back[0]['group'] == -1 and back[1]['group'] == back[2]['group'] and look(sw, back[1]['group']) == ['Work', 'blue'], 'its tab group as it looked')
    d.keyboard.press('Control+Shift+z')
    check(until(lambda: demo(sw, 'a') == []), 'Ctrl+Shift+Z: closed again')
    d.keyboard.press('Control+z')
    check(until(lambda: len(demo(sw, 'a')) == 3), 'and Ctrl+Z: back again')

    # two windows closed one after the other: the first one's toast brings back only that one, Ctrl+Z then the second
    sw.evaluate(f"chrome.windows.create({{url: ['{page_url('b1')}', '{page_url('b2')}', '{page_url('b3')}'], focused: false}})")
    check(until(lambda: d.locator('#windows .win').count() == 3 and d.locator(row('b3')).count() == 1), 'set up: another window')
    wins = [int(d.locator('#windows .win').nth(i).get_attribute('data-window')) for i in range(3)]
    a_at = next(i for i in range(3) if d.locator(f'#windows .win[data-window="{wins[i]}"] .tab-row[data-url$="?a1"]').count())
    close_window(a_at)
    close_window(next(i for i in range(d.locator('#windows .win').count()) if d.locator('#windows .win').nth(i).locator('.tab-row[data-url$="?b1"]').count()))
    check(until(lambda: demo(sw, 'a') == [] and demo(sw, 'b') == []), 'both closed')
    toasts = d.locator('[data-sonner-toast]').filter(has_text='Closed a window')
    toasts.nth(1).get_by_role('button', name='Undo').dispatch_event('click')  # (the first one's: under the newest, stacked behind it)
    check(until(lambda: len(demo(sw, 'a')) == 3) and demo(sw, 'b') == [], "the first one's toast Undo: only that window")
    d.mouse.click(1000, 25); d.keyboard.press('Control+z')
    check(until(lambda: len(demo(sw, 'b')) == 3), 'Ctrl+Z then: the second (not lost)')
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()
done()
