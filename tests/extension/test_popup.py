"""The toolbar popup, as 1.x's: the tab in front (its icon, its name to save it by, its address); "Save to" from the board's outline the
dashboard left (no dashboard open): a button with the group's symbol, name and where it is, opening a search field over the groups and
folders as a tree (headings, folders set in), arrows, Enter, Esc, typing to search; first the default group, else the last one saved to
from the popup (kept in the extension), else the first. Save this tab: to the one picked, by the name given, remembered as the last
used. Saving a window: a new group (`newGroup`) in the one picked's category, to the outbox (the dashboard takes it), its tabs closed;
undone: out of the outbox, the tabs back; taken by the dashboard already, an undo for it sent. Its tidying buttons say how many tabs
they'd touch (off at none); the dashboard line shows its shortcut. Before the dashboard has ever opened: it says to open it once. A long
list scrolls inside the popup, which stays within Chrome's 600px; long names are cut. (1.x's test_popup.py, test_popup_picker.py)
(TABCAT_SHOTS=<folder>: screenshots there)"""
import os
from harness import *

PAGE = page_url('').split('?')[0] + '?'
OUTBOX = "chrome.storage.local.get('tabcat:outbox').then(r => r['tabcat:outbox'] || [])"
LAST = "chrome.storage.local.get('tabcat:lastGroupId').then(r => r['tabcat:lastGroupId'] ?? null)"
SETTINGS = {'closeOnSave': True, 'pinnedDashboard': True, 'language': 'en', 'theme': 'system', 'defaultGroupId': 'g2'}
VIEW = {'workspaces': [{'id': 'w1', 'type': 'workspace', 'name': 'Home', 'symbol': '🏠', 'kids': [{'id': 'c1', 'type': 'category', 'name': 'Work', 'kids': [
    {'id': 'g1', 'type': 'group', 'name': 'Inbox', 'symbol': '📥'}, {'id': 'g2', 'type': 'group', 'name': 'Reading', 'symbol': 'R', 'kids': [{'id': 'f1', 'type': 'folder', 'name': 'Later'}]}]}]}],
    'settings': SETTINGS}
LONG = 'A group with a name so long that it could never fit on one line of the popup'
BIG = {'workspaces': [{'id': f'w{w}', 'type': 'workspace', 'name': f'Workspace {w} with a rather long name', 'kids': [{'id': f'c{w}', 'type': 'category', 'name': 'Projects', 'kids': [
    {'id': f'b{w}-{i}', 'type': 'group', 'name': LONG if i == 0 else f'Group {i}', 'symbol': '📁', 'kids': [{'id': f'bf{w}-{i}', 'type': 'folder', 'name': 'Folder', 'kids': [{'id': f'bff{w}-{i}', 'type': 'folder', 'name': 'Deeper folder with a long name too'}]}]}
    for i in range(6)]}]} for w in range(3)], 'settings': {**SETTINGS, 'defaultGroupId': 'b0-0'}}
SHOTS = os.environ.get('TABCAT_SHOTS')

serve()
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    w = sw.evaluate(f"chrome.windows.create({{url:['{PAGE}a','{PAGE}a','{PAGE}b']}}).then(w => w.id)"); time.sleep(1)
    tab_b = until(lambda: sw.evaluate(f"chrome.tabs.query({{windowId:{w}}}).then(ts => ts.find(t => (t.url || t.pendingUrl || '').endsWith('?b'))?.id)"))

    def popup(front=None, size=(320, 600)):
        pp = ctx.new_page()
        pp.set_viewport_size({'width': size[0], 'height': size[1]})
        pp.goto(f'chrome-extension://{EXT_ID}/popup.html')
        # (as a page in that window: pinned there, so Save window doesn't take the popup itself; the real one isn't a tab)
        me = sw.evaluate(f"chrome.tabs.query({{}}).then(ts => ts.find(t => (t.url || '').endsWith('/popup.html')).id)")
        sw.evaluate(f"chrome.tabs.move({me}, {{windowId:{w}, index:0}}).then(() => chrome.tabs.update({me}, {{active: true, pinned: true}}))")
        if front:  # (that tab in front instead, to be saved)
            sw.evaluate(f"chrome.tabs.update({front}, {{active: true}})")
        pp.reload(); pp.wait_for_selector('main')
        return pp

    def shot(pp, name):
        if SHOTS:
            pp.screenshot(path=os.path.join(SHOTS, f'popup-{name}.png'), full_page=True)

    pp = popup()
    check('Open the dashboard once' in pp.inner_text('main'), 'no dashboard yet: it says to open it once')
    font = pp.evaluate("getComputedStyle(document.body).fontFamily")
    check(font.startswith('Archivo'), f"corecat's fonts, not Chrome's own for extension pages ({font})")
    check(pp.is_disabled('#save-tab') and pp.input_value('#cur-name') == 'This page cannot be saved', 'the popup itself in front: it cannot be saved')
    pp.close()

    sw.evaluate(f"chrome.storage.local.set({{'tabcat:view': {json.dumps({**VIEW, 'at': 1})}}})")
    pp = popup()
    check(pp.inner_text('#dedupe-n') == '1' and not pp.is_disabled('#dedupe'), f"Close duplicates says 1 ({pp.inner_text('#dedupe-n')})")
    check(pp.inner_text('#suspend-n') == '3' and not pp.is_disabled('#suspend'), f"Suspend says 3, the pages not in front ({pp.inner_text('#suspend-n')})")
    check(pp.inner_text('#open-key') == 'Ctrl+Shift+X', f"the dashboard line shows its shortcut ({pp.inner_text('#open-key')!r})")
    got = (pp.inner_text('.corecat-tree-name'), pp.inner_text('.corecat-tree-path'))
    check(got == ('Reading', '🏠 Home › Work'), f'Save to: the default group, where it is ({got})')

    # the list: a tree under workspace › category, folders set in; the one chosen marked
    pp.click('#target-btn')
    check(until(lambda: pp.is_visible('[role=searchbox]')) and pp.evaluate("document.activeElement.getAttribute('role')") == 'searchbox', 'opened: the search field, focused')
    rows = pp.locator('[role=listbox] > *').all_inner_texts()
    check([r.replace('\n', '').strip() for r in rows] == ['🏠 Home › Work', '📥Inbox', 'RReading', 'Later'], f'the tree: the heading, the groups, the folder ({rows})')
    pad = lambda id: pp.evaluate(f"parseFloat(document.querySelector('[data-value={id}]').style.paddingLeft)")
    check(pad('f1') > pad('g2'), f"the folder set in under its group ({pad('f1')} > {pad('g2')})")
    check(pp.get_attribute('[data-value=g2]', 'aria-selected') == 'true', 'the one chosen, marked')
    # keys: down to the next, Enter picks it
    pp.keyboard.press('ArrowDown'); pp.keyboard.press('Enter')
    check(until(lambda: not pp.is_visible('[role=searchbox]')) and pp.inner_text('.corecat-tree-name') == 'Later' and pp.inner_text('.corecat-tree-path') == '🏠 Home › Work › Reading', 'ArrowDown, Enter: the folder picked, with where it is')
    # typing on the button: a search; Esc shuts it (not the popup)
    pp.focus('#target-btn'); pp.keyboard.type('inb')
    check(until(lambda: pp.input_value('[role=searchbox]') == 'inb') and [r.replace('\n', '') for r in pp.locator('[role=option]').all_inner_texts()] == ['📥Inbox'], 'typing on it: searched for that')
    pp.keyboard.press('Escape')
    check(until(lambda: not pp.is_visible('[role=searchbox]')) and pp.inner_text('.corecat-tree-name') == 'Later' and pp.evaluate('document.activeElement.id') == 'target-btn', 'Esc: shut, nothing changed, the button focused')
    pp.click('#target-btn'); pp.fill('[role=searchbox]', 'zzz')
    check(until(lambda: pp.inner_text('[role=listbox]') == 'No matching groups or folders'), 'nothing matches: it says so')
    pp.fill('[role=searchbox]', 'later')
    check(until(lambda: pp.locator('[role=option] .corecat-tree-where').all_inner_texts() == ['Reading']), 'a search: where each is, beside it')
    pp.keyboard.press('Escape')
    # (opened again at once, while the old one is still fading out: a new search, its field focused)
    pp.click('#target-btn')
    box = '.corecat-tree-picker [role=searchbox]:focus'
    check(until(lambda: pp.locator(box).count() == 1) and pp.input_value(box) == '', 'opened again while closing: no old search, the field focused')
    pp.click('[role=option][data-value=g1]')
    check(until(lambda: pp.inner_text('.corecat-tree-name') == 'Inbox'), 'clicked: picked')
    pp.click('#save-window')
    out = until(lambda: sw.evaluate(OUTBOX))
    check(len(out) == 1 and out[0]['to'] == 'g1' and out[0].get('newGroup') is True and [t['url'] for t in out[0]['tabs']] == [PAGE + 'a', PAGE + 'a', PAGE + 'b'],
          f"Save window: its tabs, as a new group in the one chosen's category, in the outbox ({out and [out[0]['to'], out[0].get('newGroup'), len(out[0]['tabs'])]})")
    check(sw.evaluate(LAST) is None, 'a window saved: not remembered as the last used (as 1.x)')
    left = lambda: [t['url'] for t in tabs(sw) if t['windowId'] == w and t['url'].startswith(PAGE)]
    check(until(lambda: left() == []), f'and closed (the setting) ({left()})')
    check(until(lambda: pp.is_visible('#undo')), 'Undo shows')
    pp.click('#undo')
    check(until(lambda: sw.evaluate(OUTBOX) == []), 'undone before the dashboard took it: out of the outbox')
    check(until(lambda: sorted(left()) == sorted([PAGE + 'a', PAGE + 'a', PAGE + 'b'])), f'and its tabs back ({left()})')

    # taken by the dashboard already: an undo for it goes to the dashboard
    pp.close(); pp = popup()
    pp.click('#save-window')
    first = until(lambda: sw.evaluate(OUTBOX))
    check(first and first[0]['to'] == 'g2', f"nothing picked: the default group's category ({first and first[0]['to']})")
    sw.evaluate("chrome.storage.local.set({'tabcat:outbox': []})")  # (the dashboard took it)
    until(lambda: pp.is_visible('#undo')); pp.click('#undo')
    sent = until(lambda: sw.evaluate(OUTBOX))
    check(sent and sent[0]['kind'] == 'undo' and sent[0]['of'] == first[0]['id'], f'taken already: an undo for it, for the dashboard ({sent})')
    check(until(lambda: len(left()) == 3), 'and its tabs back')
    sw.evaluate("chrome.storage.local.set({'tabcat:outbox': []})")

    # the last used: no default group, the one last saved to from the popup is the first pick
    sw.evaluate(f"chrome.storage.local.set({{'tabcat:view': {json.dumps({**VIEW, 'settings': {**SETTINGS, 'defaultGroupId': None}, 'at': 2})}}})")
    pp.close()
    tab_b = until(lambda: sw.evaluate(f"chrome.tabs.query({{windowId:{w}}}).then(ts => ts.find(t => (t.url || t.pendingUrl || '').endsWith('?b'))?.id)"))
    pp = popup(front=tab_b)
    check(pp.inner_text('.corecat-tree-name') == 'Inbox', f"no default, none used yet: the first group ({pp.inner_text('.corecat-tree-name')})")
    check(pp.input_value('#cur-name') == 'b' and pp.inner_text('#cur-url') == PAGE + 'b' and not pp.is_disabled('#save-tab'), 'the tab in front: its name and address')
    shot(pp, 'light-en')
    pp.click('#target-btn'); pp.click('[role=option][data-value=f1]')
    pp.fill('#cur-name', 'Page B, renamed')
    pp.get_by_text('Close tab after saving').click()  # (kept open, for what follows)
    pp.click('#save-tab')
    out = until(lambda: sw.evaluate(OUTBOX))
    check(out and out[0]['to'] == 'f1' and not out[0].get('newGroup') and out[0]['tabs'][0]['title'] == 'Page B, renamed' and out[0]['tabs'][0]['url'] == PAGE + 'b',
          f'Save this tab: to the folder picked, by the name given ({out})')
    check(until(lambda: sw.evaluate(LAST) == 'f1'), 'and remembered as the last used')
    sw.evaluate("chrome.storage.local.set({'tabcat:outbox': []})")
    pp.close(); pp = popup()
    check(pp.inner_text('.corecat-tree-name') == 'Later', f"opened again: the last used first ({pp.inner_text('.corecat-tree-name')})")
    pp.click('#save-window')
    out = until(lambda: sw.evaluate(OUTBOX))
    check(out and out[0]['to'] == 'f1', 'and a window saved goes beside it')
    until(lambda: pp.is_visible('#undo')); pp.click('#undo')
    until(lambda: sw.evaluate(OUTBOX) == [])
    check(until(lambda: len(left()) == 3), 'undone: the tabs back')
    tab_b = until(lambda: sw.evaluate(f"chrome.tabs.query({{windowId:{w}}}).then(ts => ts.find(t => (t.url || t.pendingUrl || '').endsWith('?b'))?.id)"))
    sw.evaluate(f"chrome.storage.local.set({{'tabcat:view': {json.dumps({**VIEW, 'at': 3})}}})")
    pp.close(); pp = popup()
    check(pp.inner_text('.corecat-tree-name') == 'Reading', 'a default group set: it comes before the last used')

    # a long list and long names: the popup within 600px, the list scrolling inside, names cut
    sw.evaluate(f"chrome.storage.local.set({{'tabcat:view': {json.dumps({**BIG, 'at': 4})}}})")
    pp.close(); pp = popup(front=tab_b)
    name = "document.querySelector('.corecat-tree-name')"
    check(pp.evaluate(f'{name}.scrollWidth > {name}.clientWidth') and pp.evaluate('document.documentElement.scrollWidth') <= 320, 'a long name on the button: cut, the popup no wider')
    pp.click('#target-btn'); pp.wait_for_timeout(500)
    h = pp.evaluate("document.querySelector('main').getBoundingClientRect().height")
    sc = "document.querySelector('.corecat-tree-picker [data-scroller]')"
    check(h <= 600 and pp.evaluate(f'{sc}.scrollHeight > {sc}.clientHeight + 100'), f'many: the list scrolls inside, the popup within 600px ({h:.0f})')
    check(pp.evaluate('document.documentElement.scrollWidth') <= 320, 'and nothing wider than the popup')
    shot(pp, 'long-light-en')
    for _ in range(12): pp.keyboard.press('ArrowDown')
    act = pp.evaluate("(() => { const s = document.querySelector('.corecat-tree-picker [data-scroller]').getBoundingClientRect(), a = document.querySelector('[aria-activedescendant]'), e = document.getElementById(a.getAttribute('aria-activedescendant')).getBoundingClientRect(); return e.top >= s.top - 1 && e.bottom <= s.bottom + 1 })()")
    check(act, 'arrows: the one moved to kept in sight')
    pp.keyboard.press('Escape')

    # dark, Korean
    sw.evaluate(f"chrome.storage.local.set({{'tabcat:view': {json.dumps({**VIEW, 'settings': {**SETTINGS, 'theme': 'dark', 'language': 'ko'}, 'at': 5})}}})")
    pp.close(); pp = popup(front=tab_b)
    check('저장할 곳' in pp.inner_text('main'), 'in Korean')
    pp.click('#target-btn'); pp.wait_for_timeout(400)
    shot(pp, 'open-dark-ko')
    pp.keyboard.press('Escape')
    sw.evaluate(f"chrome.storage.local.set({{'tabcat:view': {json.dumps({**BIG, 'settings': {**BIG['settings'], 'theme': 'dark'}, 'at': 6})}}})")
    pp.close(); pp = popup(front=tab_b)
    pp.click('#target-btn'); pp.wait_for_timeout(400)
    pp.keyboard.type('deep')
    pp.wait_for_timeout(300)
    shot(pp, 'search-dark-en')
    tall = pp.evaluate("document.querySelector('main').getBoundingClientRect().height")
    pp.fill('[role=searchbox]', 'group 5')
    height = lambda: pp.evaluate("document.querySelector('main').getBoundingClientRect().height")
    until(lambda: height() < tall)
    short = height()
    held = pp.evaluate("(() => { const m = document.querySelector('main').getBoundingClientRect(), t = document.querySelector('.corecat-tree').getBoundingClientRect(); return t.bottom <= m.bottom })()")
    check(short < tall and held, f'a search: the popup as tall as the shorter list, which it still holds ({tall:.0f} > {short:.0f})')
    pp.keyboard.press('Escape')

    pp.close(); pp = popup()
    pp.click('#dedupe')
    check(until(lambda: len(left()) == 2), 'Close duplicates: one of the two the same closed')
    ctx.close()
done()
