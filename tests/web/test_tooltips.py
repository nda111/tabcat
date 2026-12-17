"""Tooltips (15_v2_tooltips.md): corecat's, as 1.x's #tip, never the browser's own. A link: its name bold, its address and description
below; a tab in the open tabs panel: its site icon before its title, beside the panel; the default group's mark: by the pointer (1.x
test_default_group); a group's or folder's name: whole, only while it's cut short; a tab's close button: none (not the tab's either);
the shut panel's buttons: beside the rail. (1.x's checks were in test_default_group, test_mailbox and test_device_tabs)"""
from common import *

LONG = 'A group name far too long to be shown whole in a narrow column'
WS = [W('Home', [C('General', [G('Inbox', [{**L('h1', name='Home page'), 'description': 'Where it starts'}, F('Folder', [L('f1')])], 0),
                               G('Reading', [], 1), G('Long', [L('l1')], 2, name=LONG)])])]
TIP = '[data-tooltip]'


def away(d):
    d.mouse.move(700, 790); d.wait_for_timeout(450)


def tip_on(d, sel=None, at=None):
    """What the tooltip says (its lines' texts) with the pointer on `sel` (or at `at`), and where it is; None: none shown"""
    away(d)
    if sel:
        b = d.locator(sel).first.bounding_box()
        at = (b['x'] + b['width'] / 2, b['y'] + b['height'] / 2)
    d.mouse.move(at[0] - 3, at[1]); d.mouse.move(*at)
    if not until(lambda: d.evaluate(f"!!document.querySelector('{TIP}')?.matches(':popover-open')"), 1.2):
        return None, None, at
    d.wait_for_timeout(150)
    lines = d.evaluate(f"[...document.querySelector('{TIP}').children].map(e => e.textContent)")
    return lines, d.locator(TIP).bounding_box(), at


serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS, look={'defaultGroupId': 'Reading', 'columns': 4})
    sw.evaluate(f"chrome.tabs.create({{url: '{page_url('tipped')}', active: false}})")
    check(until(lambda: d.locator('.tab-row[data-url$="?tipped"]').count() == 1), 'a tab in the panel')

    # a link: name, then address, then description
    lines, box, _ = tip_on(d, '.item[data-id="h1"] .link-row')
    check(lines and lines[0] == 'Home page' and lines[1].endswith('/page?h1') and lines[2] == 'Where it starts', f"a link: its name, address, description ({lines})")
    check(d.locator('.item[data-id="h1"] .link-row').get_attribute('title') is None, "the browser's own isn't shown (its title put aside meanwhile)")
    style = d.evaluate(f"(() => {{ const s = getComputedStyle(document.querySelector('{TIP} .corecat-tip-head')); return s.fontWeight }})()")
    check(int(style) >= 600, f'its first line bold ({style})')
    away(d)
    check(d.locator('.item[data-id="h1"] .link-row').get_attribute('title') is not None, 'the title given back once the pointer leaves')

    # a tab: its site icon, beside the panel
    lines, box, _ = tip_on(d, '.tab-row[data-url$="?tipped"] .name')
    panel = d.locator('#tabs-panel').bounding_box()
    check(lines and lines[0] == 'tipped', f'a tab: its title ({lines})')
    check(d.locator(f'{TIP} .corecat-tip-icon img').count() == 1, 'with its site icon')
    check(box and abs(box['x'] - (panel['x'] + panel['width'] + 6)) <= 2, f"beside the panel ({box and box['x']}, the panel's right {panel['x'] + panel['width']})")
    # its close button: none, not the tab's either
    away(d)
    d.hover('.tab-row[data-url$="?tipped"] .name'); d.wait_for_timeout(450)
    d.hover('.tab-row[data-url$="?tipped"] [aria-label="Close tab"]')
    d.wait_for_timeout(700)
    lines = d.evaluate(f"document.querySelector('{TIP}')?.matches(':popover-open') ? [...document.querySelector('{TIP}').children].map(e => e.textContent) : null")
    check(lines is None, f"a tab's close button: no tooltip, not the tab's either ({lines})")

    # the default group's mark: by the pointer, just below it (1.x test_default_group)
    lines, box, at = tip_on(d, '.tc-group[data-id="Reading"] .default-mark')
    check(lines == ['Save tabs here by default'], f'the default mark ({lines})')
    check(box and abs(box['y'] - (at[1] + 18)) <= 2 and box['x'] >= at[0] + 10, f"by the pointer, 18px below ({box}, pointer {at})")

    # names: whole, only while cut short
    lines, _, _ = tip_on(d, '.tc-group[data-id="Long"] .group-head .name')
    check(lines == [LONG], f"a group's name cut short: whole ({lines})")
    lines, _, _ = tip_on(d, '.tc-group[data-id="Inbox"] .group-head .name')
    check(lines is None, f"a name shown whole: none ({lines})")
    lines, _, _ = tip_on(d, '.item[data-id="Folder"] .folder-head .name')
    check(lines is None, f"a folder's name shown whole: none ({lines})")

    # the shut panel: its buttons' tooltips beside the rail
    d.click('#tabs-toggle')
    until(lambda: d.locator('#tabs-panel.rail').count() == 1)
    d.wait_for_timeout(500)
    lines, box, _ = tip_on(d, '#btn-save-all')
    panel = d.locator('#tabs-panel').bounding_box()
    check(lines == ['Save this window'], f'the rail: a button ({lines})')
    check(box and abs(box['x'] - (panel['x'] + panel['width'] + 6)) <= 2, f"beside the rail ({box and box['x']}, the rail's right {panel['x'] + panel['width']})")
    d.click('#tabs-toggle')

    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()
done()
