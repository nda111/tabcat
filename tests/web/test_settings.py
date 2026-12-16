"""Settings (D8): the theme (data-theme), the language (the page in Korean), the text size (the root's font size), the board's columns,
the default group, closing saved tabs, grouping tabs, the pinned dashboard (this browser's: it reaches the extension), reset; the
shortcut check (unset: a warning with a button opening chrome://extensions/shortcuts); on a phone. (1.x's test_font_size.py,
test_shortcuts.py, test_data_view.py, test_language_field.py)"""
import json, shutil, tempfile
from common import *

WS = [W('Home', [C('General', [G('Inbox', [L('h1')], 0), G('Reading', [L('r1')], 1)])]), W('Spare', [C('S', [G('Sg', [L('s1')])])])]
VIEW = "chrome.storage.local.get('tabcat:view').then(r => r['tabcat:view'] || null)"
look = lambda d: doc(d)['look']

serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False, bars=True)  # (the browser's own scrollbars drawn: none should show)
    d = dashboard(ctx, sw, WS)
    d.click('#side-settings')
    s = d.locator('#settings')
    check(until(lambda: s.is_visible()), 'the sidebar opens Settings')
    legends = s.locator('legend').all_inner_texts()
    check(legends == ['General', 'Appearance', 'Saving', 'Tabs', 'Data', 'Shortcuts'], f"its sections, as 1.x's (no colour, no updates) {legends}")

    # taller than the window: it scrolls inside, with give and no bar at all, as 1.x's dialogs (ui/scrolls.tsx); never the browser's bar
    d.set_viewport_size({'width': 1300, 'height': 600}); d.wait_for_timeout(500)
    sc = "document.querySelector('#settings [data-scroller]')"
    check(d.evaluate(f'{sc}.scrollHeight > {sc}.clientHeight + 50') and s.bounding_box()['height'] <= 600 - 32 + 1, f"a short window: it fits, and scrolls inside ({s.bounding_box()['height']:.0f}px)")
    check(native_bars(d) == [] and not d.locator('#settings .dlg-scroll > [data-scroll-thumb]').is_visible(), f"no scrollbar on it, the browser's or tabcat's ({native_bars(d)})")
    box = s.bounding_box()
    d.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
    d.mouse.wheel(0, 300); d.wait_for_timeout(600)
    check(d.evaluate(f'{sc}.scrollTop') > 100, f"the wheel scrolls it ({d.evaluate(f'{sc}.scrollTop')})")
    d.evaluate(f'{sc}.scrollTop = 0'); d.wait_for_timeout(200)
    d.evaluate(f"""() => {{ const c = {sc}; window.__pull = []; (function f() {{ __pull.push(parseFloat((c.style.translate || '0 0').split(' ')[1]) || 0); if (__pull.length < 90) requestAnimationFrame(f) }})() }}""")
    for _ in range(6): d.mouse.wheel(0, -40); d.wait_for_timeout(16)
    d.wait_for_timeout(1500)
    pull = d.evaluate('__pull')
    check(max(pull) > 5 and pull[-1] == 0, f'past its top, it gives and springs back ({max(pull):.0f}px)')
    d.set_viewport_size({'width': 1300, 'height': 800}); d.wait_for_timeout(400)

    # the theme
    s.get_by_role('radio', name='Dark').click()
    check(until(lambda: d.evaluate('document.documentElement.dataset.theme') == 'dark'), 'Dark: data-theme="dark"')
    check(until(lambda: look(d)['theme'] == 'dark'), 'kept')
    s.locator('.theme-opts').get_by_role('radio', name='System').click()
    check(until(lambda: d.evaluate('document.documentElement.dataset.theme') is None and look(d)['theme'] == 'auto'), 'System: the system\'s')

    # motion: on by default even when the system asks for less (as 1.x); "System" follows it (corecat's setMotion: <html data-motion>)
    d.emulate_media(reduced_motion='reduce')
    mode = lambda: d.evaluate('document.documentElement.dataset.motion')
    check(look(d).get('motion', 'on') == 'on' and mode() == 'on', 'motion on, the system asking for less')
    s.locator('.motion-opts').get_by_role('radio', name='System').click()
    check(until(lambda: look(d)['motion'] == 'system' and mode() == 'system'), 'Motion › System: kept, and followed')
    s.locator('.motion-opts').get_by_role('radio', name='On').click()
    check(until(lambda: look(d)['motion'] == 'on' and mode() == 'on'), 'Motion › On again')
    d.emulate_media(reduced_motion='no-preference')

    # the text size: the root's font size (corecat's rem) and --fs (tabcat's px sizes)
    root = lambda: d.evaluate('parseFloat(getComputedStyle(document.documentElement).fontSize)')
    check(abs(root() - 16) < .01, f'to begin with: as designed ({root()}px)')
    d.focus('#fs-slider input[type=range]'); d.keyboard.press('End')
    check(until(lambda: abs(root() - 16 * 1.2) < .05), f'End: the largest ({root()}px)')
    check(until(lambda: look(d)['fontScale'] == 4) and d.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--fs').trim()") == '1.2', 'kept, and --fs with it')
    check(until(lambda: abs(d.evaluate("parseFloat(getComputedStyle(document.querySelector('#fs-sample')).fontSize)") - 13 * 1.2) < .05), 'the line below in that size')
    d.keyboard.press('Home')
    check(until(lambda: abs(root() - 16 * .85) < .05 and look(d)['fontScale'] == 0), f'Home: the smallest ({root()}px)')
    d.keyboard.press('ArrowRight'); d.keyboard.press('ArrowRight')
    check(until(lambda: abs(root() - 16) < .05 and look(d)['fontScale'] == 2), 'two steps right: as designed again')

    # About: a link followed closes it at once (no fading, waiting for the page's return), and the page opens
    d.keyboard.press('Escape'); until(lambda: d.locator('[role=dialog]').count() == 0, 3)
    d.click('#side-about')
    until(lambda: d.locator('#info').is_visible())
    with ctx.expect_page() as got:
        d.click('#info a[href*="privacy"]')
    gone = d.evaluate("document.querySelector('#info') === null")
    page = got.value
    check(gone, 'About: gone the moment its link is followed')
    check(until(lambda: 'privacy' in page.url, 5), f'and the page opened ({page.url})')
    page.close(); d.bring_to_front()
    d.click('#side-settings'); until(lambda: d.locator('#settings').is_visible())

    d.fill('#columns', '3')
    check(until(lambda: look(d)['columns'] == 3), 'columns: kept')
    check(until(lambda: d.locator('#board .col').count() == 3), 'and the board has that many')

    # the default group, closing saved tabs, grouping tabs
    s.locator('#default-group-field button').click()
    d.get_by_role('menuitemradio', name='Reading', exact=True).click()
    check(until(lambda: look(d)['defaultGroupId'] == 'Reading'), 'the default group picked')
    check(until(lambda: (sw.evaluate(VIEW) or {}).get('settings', {}).get('defaultGroupId') == 'Reading'), 'the extension told')
    until(lambda: d.locator('[role=menu]').count() == 0)
    s.get_by_text('Close tabs after saving them').click()
    check(until(lambda: look(d)['closeOnSave'] is False), 'Close tabs after saving: off')
    s.get_by_text('Group tabs when opening all').click()
    check(until(lambda: look(d)['groupTabs'] is False), 'Group tabs: off')

    # the pinned dashboard: this browser's own, told to the extension
    s.get_by_text('Keep the dashboard as a pinned tab').click()
    check(until(lambda: (sw.evaluate(VIEW) or {}).get('settings', {}).get('pinnedDashboard') is False), 'the pinned dashboard off: the extension hears it')
    check(json.loads(d.evaluate("localStorage.getItem('tabcat:local')"))['pinnedDashboard'] is False and 'pinnedDashboard' not in look(d), "this browser's, not in the doc")
    s.get_by_text('Keep the dashboard as a pinned tab').click()
    check(until(lambda: sw.evaluate(VIEW)['settings']['pinnedDashboard'] is True), 'and on again')

    # each change one undo step (Ctrl+Z, outside the dialog)
    d.click('#settings-done')
    check(until(lambda: not s.is_visible()), 'Done closes it')
    d.click('#board'); d.keyboard.press('Control+z')
    check(until(lambda: look(d)['groupTabs'] is True), 'Ctrl+Z: the last setting back')

    # the shortcuts: set, nothing said
    d.click('#side-settings')
    check(until(lambda: s.is_visible()) and 'Ctrl+Shift+X' in s.inner_text() and d.locator('#shortcut-missing').count() == 0, 'shortcuts listed; set: no warning')

    # the language: the page in Korean at once
    s.locator('#language-field button').click()
    d.get_by_role('menuitemradio', name='한국어').click()
    check(until(lambda: '설정' in s.inner_text() and d.inner_text('#btn-help') == '도움말'), 'Korean: the dialog and the page')
    check(until(lambda: look(d)['language'] == 'ko') and d.evaluate('document.documentElement.lang') == 'ko', 'kept; <html lang>')
    check(until(lambda: (sw.evaluate(VIEW) or {})['settings']['language'] == 'ko'), 'the extension told (its menus)')

    # reset
    s.locator('#btn-reset-settings').click()
    d.click('#confirm-ok')
    lk = until(lambda: (lambda l: l['language'] == 'auto' and l)(look(d)))
    check(lk and lk['theme'] == 'auto' and lk['columns'] == 5 and lk['closeOnSave'] is True and lk['groupTabs'] is True and lk['fontScale'] == 2 and lk['defaultGroupId'] == 'Reading',
          f'reset: every option back, the default group kept {lk}')
    check(until(lambda: d.inner_text('#btn-help') == 'Help'), 'the page in the browser\'s language again')
    d.keyboard.press('Escape')

    # a phone: the dialog fits
    d.set_viewport_size({'width': 390, 'height': 844})
    d.wait_for_timeout(400)
    d.click('[aria-label=Menu]')
    d.click('#side-settings')
    box = until(lambda: s.is_visible() and s.bounding_box())
    check(box and box['x'] >= 0 and box['x'] + box['width'] <= 390 and box['height'] <= 844, f'on a phone: the dialog fits the screen {box}')
    s.locator('#settings-done').scroll_into_view_if_needed()
    check(s.locator('#settings-done').is_visible(), 'and scrolls to its end')
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()

    # unset (another extension had its keys): a warning, and a button that opens chrome://extensions/shortcuts
    unset = pathlib.Path(tempfile.mkdtemp()) / 'ext'
    shutil.copytree(OUT, unset)
    m = json.loads((unset / 'manifest.json').read_text())
    m['commands']['open-dashboard'].pop('suggested_key', None)
    (unset / 'manifest.json').write_text(json.dumps(m))
    ctx = p.chromium.launch_persistent_context(tempfile.mkdtemp(), headless=False, executable_path=str(CHROMES[-1]) if CHROMES else None,
                                               args=['--headless=new', f'--disable-extensions-except={unset}', f'--load-extension={unset}'])
    sw = ctx.service_workers[0] if ctx.service_workers else ctx.wait_for_event('serviceworker')
    d = dashboard(ctx, sw, WS)
    d.click('#side-settings')
    check(until(lambda: d.locator('#shortcut-missing').is_visible()), "unset: Settings says Ctrl+Shift+X isn't set")
    d.click('#shortcut-set')
    check(until(lambda: sw.evaluate("chrome.tabs.query({}).then(ts => ts.some(t => (t.url || t.pendingUrl || '').startsWith('chrome://extensions/shortcuts')))")), 'its button opens chrome://extensions/shortcuts (through the extension)')
    check(not d.errors, f'no page errors {d.errors}')
done()
