"""The board's columns control (31_v2_numbers_rule.md): corecat's stepper NumberInput: − and + step the count (aria-valuenow, kept as
the look's columns), the number rolls; − is greyed out at 1 and + at the most; a held + steps on and on; ←→ on the number step it."""
from common import *

WS = [W('Home', [C('General', [G('A', [L('a1')], 0), G('B', [L('b1')], 1)])])]
serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS)
    num = d.locator('.col-ctl [role=spinbutton]')
    less, more = d.locator('.col-ctl [aria-label="Fewer columns"]'), d.locator('.col-ctl [aria-label="More columns"]')
    n = lambda: int(num.get_attribute('aria-valuenow'))
    start = n()
    check(num.get_attribute('aria-label') == 'Columns' and start == doc(d)['look']['columns'], f'the count, named ({start})')

    more.click()
    check(until(lambda: n() == start + 1 and doc(d)['look']['columns'] == start + 1), f'+ steps it up, kept ({n()})')
    less.click()
    check(until(lambda: n() == start and doc(d)['look']['columns'] == start), f'− steps it down ({n()})')

    # to 1: − greyed out
    while n() > 1:
        less.click(); d.wait_for_timeout(60)
    check(until(lambda: less.is_disabled() and not more.is_disabled()), 'at 1: − greyed out')

    # held: on and on, to the most, + greyed out there
    box = more.bounding_box()
    d.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2); d.mouse.down()
    d.wait_for_timeout(1500); d.mouse.up()
    most = n()
    check(most >= 4 and more.is_disabled(), f'held, + steps on and on to the most, then greyed out ({most})')
    check(until(lambda: doc(d)['look']['columns'] == most), 'kept')

    # keys on the number
    num.focus(); d.keyboard.press('ArrowLeft')
    check(until(lambda: n() == most - 1), f'← steps it down ({n()})')
    d.keyboard.press('ArrowRight')
    check(until(lambda: n() == most), f'→ up ({n()})')

    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()
done()
