"""Where saved tabs go. Settings › Saving › Default group: the groups under their "Workspace › Category" headings (1.x's optgroups),
each with its symbol; a long name cut with an ellipsis inside the window, a long list scrolling, on a phone too; "The last one used"
first. What the extension saved (its outbox): into the group or folder it says (`to`: what its popup picked, else the default group,
else the last used), a window's tabs as a new group in that one's category; one gone since: the default group.
(TABCAT_SHOTS=<folder>: screenshots there)"""
import os
from common import *

LONG = 'A group with a very long name that would never fit in the menu of a phone or even of a wide window'
WS = [W('Home', [C('General', [G('Inbox', [L('h1')], 0, symbol='📥'), G('Reading', [F('Later', [L('r1')])], 1), G('Long', [], 2, name=LONG, symbol='B')])], symbol='🏠'),
      W('Spare', [C('Lots', [G(f'g{i}', [], i % 4, name=f'Group {i}') for i in range(30)])])]
SHOTS = os.environ.get('TABCAT_SHOTS')
MENU = "document.querySelector('[role=menu]')"
look = lambda d: doc(d)['look']


def shot(d, name):
    if SHOTS:
        d.screenshot(path=os.path.join(SHOTS, f'settings-{name}.png'))


def open_menu(d):
    d.locator('#default-group-field button').scroll_into_view_if_needed()
    d.locator('#default-group-field button').click()
    until(lambda: d.locator('[role=menu]').count() == 1)
    d.wait_for_timeout(400)


serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS)
    d.click('#side-settings')
    s = d.locator('#settings')
    until(lambda: s.is_visible())
    open_menu(d)
    heads = d.evaluate(f"[...{MENU}.querySelectorAll('[role=group] > :not([role])')].map(e => e.textContent)")
    check(heads == ['Home › General', 'Spare › Lots'], f'the groups under their workspace › category ({heads})')
    names = d.locator('[role=menuitemradio]').all_inner_texts()
    check(names[:4] == ['The last one used', '📥\nInbox', 'Reading', f'B\n{LONG}'], f'"The last one used" first, then each group ({names[:4]})')
    # (each group's symbol as the board draws it (an emoji, a letter badge), in a box of its own so the names line up)
    syms = d.evaluate(f"[...{MENU}.querySelectorAll('[role=menuitemradio]')].slice(1, 4).map(e => {{ const s = e.querySelector('.menu-sym'); const b = e.querySelector('[data-tip-cut]').getBoundingClientRect(); return [s ? s.className : null, Math.round(b.left)] }})")
    check(syms[0][0] == 'sym menu-sym' and syms[1][0] is None and 'sym-letter' in (syms[2][0] or '') and len({x[1] for x in syms}) == 1, f'each group with its symbol, the names lined up ({syms})')
    cut = d.evaluate(f"(() => {{ const e = [...{MENU}.querySelectorAll('[role=menuitemradio] [data-tip-cut]')].find(e => e.textContent.includes('very long')); return e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).textOverflow }})()")
    check(cut == 'ellipsis', f'a long name: cut with an ellipsis ({cut})')
    # (its whole name in the tooltip, only while it's cut)
    tips = lambda: d.evaluate("[...document.querySelectorAll('[role=tooltip]')].filter(e => e.matches(':popover-open') && +getComputedStyle(e).opacity > .5).map(e => e.textContent)")
    d.locator('[role=menuitemradio]', has_text='Inbox').hover(); d.wait_for_timeout(900)
    check(not tips(), f'a name not cut: no tooltip ({tips()})')
    d.locator('[role=menuitemradio]', has_text='very long').hover(); d.wait_for_timeout(900)
    check(tips() == [LONG], f'a name cut: its whole name in a tooltip ({tips()})')
    shot(d, 'light-en-tip')
    box = d.locator('[role=menu]').bounding_box()
    check(box['x'] >= 0 and box['x'] + box['width'] <= 1300 and box['width'] <= 26 * 16 + 1, f'and the menu no wider than it may be ({box})')
    SC = "document.querySelector('[role=menu] [data-scroller]')"  # (corecat 1.13: a menu scrolls in its ScrollArea, the slim bar)
    check(d.evaluate(f'{SC}.scrollHeight > {SC}.clientHeight'), 'many groups: the menu scrolls')
    shot(d, 'light-en')
    d.get_by_role('menuitemradio', name='Reading').click()
    check(until(lambda: look(d)['defaultGroupId'] == 'Reading'), 'picked: the default group')
    check(until(lambda: d.locator('[role=menu]').count() == 0) and 'Reading' in s.locator('#default-group-field button').inner_text(), 'and the field shows it')

    # a phone (390px), dark, Korean
    d.evaluate("document.documentElement.dataset.theme = 'dark'")
    d.set_viewport_size({'width': 390, 'height': 844}); d.wait_for_timeout(400)
    open_menu(d)
    box = d.locator('[role=menu]').bounding_box()
    check(box['x'] >= 0 and box['x'] + box['width'] <= 390, f'on a phone: the menu within the screen ({box})')
    shot(d, 'phone-dark-en')
    d.keyboard.press('Escape'); until(lambda: d.locator('[role=menu]').count() == 0)
    s.locator('#language-field button').click()
    d.get_by_role('menuitemradio', name='한국어').click()
    until(lambda: '설정' in s.inner_text())
    open_menu(d)
    check(d.locator('[role=menuitemradio]').first.inner_text() == '마지막에 쓴 그룹', 'in Korean: "The last one used" too')
    shot(d, 'phone-dark-ko')
    d.keyboard.press('Escape'); until(lambda: d.locator('[role=menu]').count() == 0)
    d.keyboard.press('Escape')

    # what the extension saved: where it says
    sw.evaluate("""chrome.storage.local.set({'tabcat:outbox': [
      {id: 'o1', at: 1, kind: 'save', to: 'Later', tabs: [{url: 'https://example.com/a', title: 'A', icon: ''}]},
      {id: 'o2', at: 2, kind: 'save', to: 'g7', newGroup: true, tabs: [{url: 'https://example.com/b', title: 'B', icon: ''}, {url: 'https://example.com/c', title: 'C', icon: ''}]},
      {id: 'o3', at: 3, kind: 'save', to: 'gone', tabs: [{url: 'https://example.com/d', title: 'D', icon: ''}]},
      {id: 'o4', at: 4, kind: 'save', to: null, tabs: [{url: 'https://example.com/e', title: 'E', icon: ''}]}]})""")
    check(until(lambda: sw.evaluate("chrome.storage.local.get('tabcat:outbox').then(r => r['tabcat:outbox'])") == []), 'the dashboard took them')
    urls = lambda n: [x.get('url') for x in n['items']]
    check(urls(find(d, 'Later')) == [f'http://localhost:{PORT}/page?r1', 'https://example.com/a'], f"into the folder it said ({urls(find(d, 'Later'))})")
    lots = doc(d)['workspaces'][1]['categories'][0]['groups']
    new = [g for g in lots if not g['name'].startswith('Group ')]
    check(len(lots) == 31 and len(new) == 1 and urls(new[0]) == ['https://example.com/b', 'https://example.com/c'], f"a window's tabs: a new group in the category of the one it said ({[g['name'] for g in new]})")
    check(urls(find(d, 'Reading'))[-2:] == ['https://example.com/d', 'https://example.com/e'], f"one gone, or none said: the default group ({urls(find(d, 'Reading'))})")
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()
done()
