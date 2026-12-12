"""The toolbar popup: the board's outline the dashboard left (no dashboard open), "Save to" a group; saving a window goes to the outbox
(the dashboard takes it), its tabs closed; undone: out of the outbox, the tabs back; taken by the dashboard already, an undo for it sent.
Its tidying buttons say how many tabs they'd touch (off at none); the dashboard line shows its shortcut. Before the dashboard has ever
opened: it says to open it once. (1.x's test_popup.py)"""
from harness import *

PAGE = page_url('').split('?')[0] + '?'
OUTBOX = "chrome.storage.local.get('tabcat:outbox').then(r => r['tabcat:outbox'] || [])"
VIEW = {'workspaces': [{'id': 'w1', 'type': 'workspace', 'name': 'Home', 'kids': [{'id': 'c1', 'type': 'category', 'name': 'Work', 'kids': [
    {'id': 'g1', 'type': 'group', 'name': 'Inbox', 'symbol': '📥'}, {'id': 'g2', 'type': 'group', 'name': 'Reading', 'kids': [{'id': 'f1', 'type': 'folder', 'name': 'Later'}]}]}]}],
    'settings': {'closeOnSave': True, 'pinnedDashboard': True, 'language': 'en', 'theme': 'system', 'defaultGroupId': 'g2'}}

serve()
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    w = sw.evaluate(f"chrome.windows.create({{url:['{PAGE}a','{PAGE}a','{PAGE}b']}}).then(w => w.id)"); time.sleep(1)

    def popup():
        pp = ctx.new_page()
        pp.goto(f'chrome-extension://{EXT_ID}/popup.html')
        # (as a page in that window: pinned there, so Save window doesn't take the popup itself; the real one isn't a tab)
        me = sw.evaluate(f"chrome.tabs.query({{}}).then(ts => ts.find(t => (t.url || '').endsWith('/popup.html')).id)")
        sw.evaluate(f"chrome.tabs.move({me}, {{windowId:{w}, index:0}}).then(() => chrome.tabs.update({me}, {{active: true, pinned: true}}))")
        pp.reload(); pp.wait_for_selector('main')
        return pp

    pp = popup()
    check('Open the dashboard once' in pp.inner_text('main'), 'no dashboard yet: it says to open it once')
    font = pp.evaluate("getComputedStyle(document.body).fontFamily")
    check(font.startswith('Archivo'), f"corecat's fonts, not Chrome's own for extension pages ({font})")
    pp.close()

    sw.evaluate(f"chrome.storage.local.set({{'tabcat:view': {json.dumps({**VIEW, 'at': 1})}}})")
    pp = popup()
    pp.screenshot(path=os.environ.get('TABCAT_SHOT', '/dev/null')) if os.environ.get('TABCAT_SHOT') else None
    check(pp.inner_text('#dedupe-n') == '1' and not pp.is_disabled('#dedupe'), f"Close duplicates says 1 ({pp.inner_text('#dedupe-n')})")
    check(pp.inner_text('#suspend-n') == '3' and not pp.is_disabled('#suspend'), f"Suspend says 3, the pages not in front ({pp.inner_text('#suspend-n')})")
    check(pp.inner_text('#open-key') == 'Ctrl+Shift+X', f"the dashboard line shows its shortcut ({pp.inner_text('#open-key')!r})")
    label = pp.inner_text('main')
    check('Home › Work › Reading' in label, f"Save to: the default group, where it is ({label[:120]!r})")
    pp.get_by_role('button', name='Save to').click()
    pp.get_by_text('Home › Work › 📥 Inbox').first.click()
    time.sleep(.3)
    pp.click('#save-window')
    out = until(lambda: sw.evaluate(OUTBOX))
    check(len(out) == 1 and out[0]['to'] == 'g1' and [t['url'] for t in out[0]['tabs']] == [PAGE + 'a', PAGE + 'a', PAGE + 'b'], f"Save window: its tabs, to the group chosen, in the outbox ({out and [out[0]['to'], len(out[0]['tabs'])]})")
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
    sw.evaluate("chrome.storage.local.set({'tabcat:outbox': []})")  # (the dashboard took it)
    until(lambda: pp.is_visible('#undo')); pp.click('#undo')
    sent = until(lambda: sw.evaluate(OUTBOX))
    check(sent and sent[0]['kind'] == 'undo' and sent[0]['of'] == first[0]['id'], f'taken already: an undo for it, for the dashboard ({sent})')
    check(until(lambda: len(left()) == 3), 'and its tabs back')

    pp.close(); pp = popup()
    pp.click('#dedupe')
    check(until(lambda: len(left()) == 2), 'Close duplicates: one of the two the same closed')
    ctx.close()
done()
