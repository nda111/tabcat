"""Search (D7): the round button at the bottom of the board, Ctrl+F or '/' opens it; links and groups found by name, address or note,
what matched marked; Korean by its initial consonants; arrows and Enter open a link (Ctrl+Enter in the background) or reveal a group in
another workspace (folded ones unfolded); Esc closes; on a phone too. (1.x's test_search.py)"""
import pathlib
from common import *

SHOTS = pathlib.Path('/tmp/claude-1000/s/365343611059/scratchpad/search')
SHOTS.mkdir(parents=True, exist_ok=True)

WS = [W('Home', [C('General', [G('Inbox', [L('gh', name='GitHub'), L('kr', name='깃허브'), L('h1', name='Hello')]),
                               G('Start', [L('gl', name='GitLab'), F('Sub', [L('dg', name='Digital garden')])], 1, collapsed=True)])]),
      W('Research', [C('Papers', [G('Vision', [L('a1')]), G('Later', [], 1)]),
                     C('Projects', [G('Gizmo', [L('e1', name='Notes')], 0, collapsed=True, note='tools for git')])])]
serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False, bars=True)  # (the browser's own scrollbars drawn: none should show)
    d = dashboard(ctx, sw, WS)
    d.bring_to_front()  # (a page the extension opened on install may be in front: this one's frames would wait)
    dock = d.locator('.search-dock')
    field = d.locator('.search-input')
    width = lambda: dock.bounding_box()['width']
    check(width() < 60, f'closed: a round button ({width()})')

    d.click('.search-field')
    check(until(lambda: 'open' in dock.get_attribute('class') and width() > 500), 'the button: it grows into a field')
    check(d.evaluate('document.activeElement.classList.contains("search-input")'), 'focused')
    field.press('Escape')
    check(until(lambda: 'open' not in dock.get_attribute('class') and width() < 60), 'Esc: back to the button')

    d.locator('#board').click(position={'x': 5, 'y': 5})
    d.keyboard.press('Control+f')
    check(until(lambda: 'open' in dock.get_attribute('class')), 'Ctrl+F opens it')
    field.press('Escape')
    d.locator('#board').click(position={'x': 5, 'y': 5})
    d.keyboard.press('/')
    check(until(lambda: 'open' in dock.get_attribute('class')), "'/' opens it")
    check(field.input_value() == '', "(the '/' not typed into it)")

    field.fill('git')
    res = d.locator('.search-results')
    check(until(lambda: res.is_visible()), 'typing: the results above the field')
    names = lambda: d.locator('.search-hit .name').all_inner_texts()
    check(until(lambda: names()[:2] == ['GitHub', 'GitLab']), f'links whose name has it first ({names()})')
    check(d.locator('.search-hit[data-id="gh"] .name mark').inner_text() == 'Git', 'what matched: marked')
    check(d.locator('.search-results h4').first.inner_text().startswith('Links'), 'under Links')
    check(d.locator('.search-hit[data-id="Gizmo"]').count() == 1, 'a group whose note has it: under the rest')
    check('Home › General › Inbox' in d.locator('.search-hit[data-id="gh"] .path').inner_text(), 'the trail: workspace › category › group')
    check('Ctrl+Enter' in d.locator('.search-foot').inner_text(), 'the keys, at the foot')
    d.wait_for_timeout(800)  # (the card in and settled)
    d.screenshot(path=str(SHOTS / 'search.png'))
    # more than fit (a short window): they scroll with give and tabcat's slim bar, not the browser's
    d.set_viewport_size({'width': 1300, 'height': 380}); d.wait_for_timeout(500)
    sc = "document.querySelector('.search-results [data-scroller]')"
    thumb = d.locator('.search-scroll > [data-scroll-thumb]')
    check(d.evaluate(f'{sc}.scrollHeight > {sc}.clientHeight') and native_bars(d, '.search-dock') == [], f"a short window: the results scroll, with no browser scrollbar ({native_bars(d, '.search-dock')})")
    rb = res.bounding_box()
    d.mouse.move(rb['x'] + rb['width'] / 2, rb['y'] + rb['height'] / 2); d.wait_for_timeout(300)
    top0 = thumb.bounding_box()['y']
    d.mouse.wheel(0, 200); d.wait_for_timeout(600)
    check(d.evaluate(f'{sc}.scrollTop') > 20 and thumb.is_visible() and thumb.bounding_box()['y'] > top0 + 3,
          f"the wheel scrolls them, the slim bar showing and moving ({d.evaluate(f'{sc}.scrollTop')}, {top0:.0f} → {thumb.bounding_box()['y']:.0f})")
    d.set_viewport_size({'width': 1300, 'height': 800}); d.wait_for_timeout(400)

    # Korean by its initial consonants
    field.fill('ㄱㅎㅂ')
    check(until(lambda: names() == ['깃허브']), f'ㄱㅎㅂ: 깃허브 ({names()})')
    check(d.locator('.search-hit[data-id="kr"] .name mark').count() >= 1, 'marked')
    field.fill('깋')
    check(until(lambda: '깃허브' in names()), f'a syllable being typed (깋: 기 then ㅎ of 깃허…) finds it, its letters in order ({names()})')
    field.fill('zzzzqq')
    check(until(lambda: d.locator('.search-empty').count() == 1), 'nothing: says so')

    # arrows (wrapping) and Enter
    field.fill('git')
    until(lambda: d.locator('.search-hit').count() >= 3)
    n = d.locator('.search-hit').count()
    active = lambda: d.locator('.search-hit.active').get_attribute('data-id')
    check(active() == 'gh', 'the first one current')
    field.press('ArrowUp')
    check(until(lambda: active() == d.locator('.search-hit').nth(n - 1).get_attribute('data-id')), 'up from the first: the last')
    field.press('ArrowDown'); field.press('ArrowDown')
    check(until(lambda: active() == 'gl'), 'down: the next')
    d.locator('.search-hit[data-id="gh"]').hover()
    check(until(lambda: active() == 'gh'), 'the mouse over one: current')
    field.press('ArrowDown')
    field.press('Enter')
    check(until(lambda: any(t['url'].endswith('?gl') and t['active'] for t in tabs(sw))), 'Enter: the link opened (the extension)')
    check(until(lambda: 'open' not in dock.get_attribute('class')), 'and the search closed')
    d.bring_to_front()

    d.keyboard.press('Control+f')
    field.fill('hello')
    until(lambda: active() == 'h1')
    field.press('Control+Enter')
    check(until(lambda: any(t['url'].endswith('?h1') and not t['active'] for t in tabs(sw))), 'Ctrl+Enter: in a background tab')

    # a group in another workspace, folded: revealed
    d.click('.search-field')
    field.fill('gizmo')
    until(lambda: active() == 'Gizmo')
    check(d.locator('.search-hit[data-id="Gizmo"] .path').inner_text() == 'Group · Research › Projects', 'a group: its kind and trail')
    d.locator('.search-hit[data-id="Gizmo"]').click()
    check(until(lambda: d.inner_text('#ws-head h1') == 'Research'), 'revealed: its workspace opens')
    check(until(lambda: d.locator('.cat-tab.active').inner_text().startswith('Projects')), 'and its category')
    check(until(lambda: d.locator('.group[data-id="Gizmo"]').is_visible()), 'the card shown')
    check(until(lambda: d.locator('.group[data-id="Gizmo"].corecat-flash').count() == 1, wait=2), 'and flashed')
    # a folder inside a folded group: unfolded to show it
    d.click('.search-field')
    field.fill('sub')
    until(lambda: d.locator('.search-hit[data-id="Sub"]').count() == 1)
    d.locator('.search-hit[data-id="Sub"]').click()
    check(until(lambda: d.inner_text('#ws-head h1') == 'Home' and d.locator('.item[data-id="Sub"]').is_visible()), 'a folder: revealed in its group')

    # clicking elsewhere closes
    d.click('.search-field')
    field.fill('git')
    until(lambda: res.is_visible())
    d.mouse.click(30, 300)
    check(until(lambda: 'open' not in dock.get_attribute('class') and res.count() == 0), 'a click elsewhere: closed')
    check(field.input_value() == '', 'and emptied')

    # a phone: the field across the bottom, the results above it
    d.set_viewport_size({'width': 390, 'height': 844})
    d.click('.search-field')
    field.fill('git')
    check(until(lambda: width() > 340), f'a phone: the field across the screen ({width()})')
    check(until(lambda: res.is_visible() and res.bounding_box()['y'] + res.bounding_box()['height'] <= dock.bounding_box()['y'] + 1), 'the results above it')
    d.wait_for_timeout(800)
    d.screenshot(path=str(SHOTS / 'phone.png'))
    # the on-screen keyboard up (its 340px of the screen's bottom, as the browser tells it): the field stands on it, the results above,
    # all of them in what's left to see, nothing to scroll for
    d.evaluate("""() => { const vv = window.visualViewport; Object.defineProperty(vv, 'height', { configurable: true, get: () => innerHeight - 340 })
      Object.defineProperty(vv, 'offsetTop', { configurable: true, get: () => 0 }); vv.dispatchEvent(new Event('resize')) }""")
    seen = 844 - 340
    check(until(lambda: abs(dock.bounding_box()['y'] + dock.bounding_box()['height'] - (seen - 12)) <= 2, 4),
          f"keyboard up: the field just above it ({dock.bounding_box()['y'] + dock.bounding_box()['height']} / {seen - 12})")
    check(until(lambda: res.bounding_box()['y'] >= 0 and res.bounding_box()['y'] + res.bounding_box()['height'] <= dock.bounding_box()['y'] + 1, 4),
          f"and the results above it, on the screen ({res.bounding_box()})")
    d.screenshot(path=str(SHOTS / 'phone-keyboard.png'))
    d.evaluate("""() => { const vv = window.visualViewport; delete vv.height; delete vv.offsetTop; vv.dispatchEvent(new Event('resize')) }""")
    check(until(lambda: abs(dock.bounding_box()['y'] + dock.bounding_box()['height'] - (844 - 12)) <= 2, 4), 'keyboard down: back at the bottom')
    field.press('Enter')
    check(until(lambda: any(t['url'].endswith('?gh') for t in tabs(sw))), 'and Enter opens')
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()
done()
