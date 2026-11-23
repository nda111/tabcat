# A card dragged to the board's left edge, before the first column: it takes the first column, the cards there and
# on to the next empty column shifting one to the right.
from harness import *

ws = workspace('Edge', [group('A', [link('a')], column=0), group('B', [link('b')], column=1), group('C', [link('c')], column=2)])
serve()
errors = []
with sync_playwright() as p:
    ctx, sw = launch(p)
    d = dashboard(ctx, errors)
    settings(sw, columns=4)
    seed(sw, d, ws)
    col = lambda gid: d.evaluate(f"document.querySelector('#board .group[data-id=\"{gid}\"]').closest('.col').dataset.col")
    check([col(g) for g in 'ABC'] == ['0', '1', '2'], 'to begin with: A, B, C in columns 1 to 3')
    h = d.locator('#board .group[data-id="C"] .group-head .name').bounding_box()
    first = d.locator('#board .columns > .col').first.bounding_box()
    sx, sy = h['x'] + 10, h['y'] + h['height'] / 2
    tx, ty = first['x'] + 2, first['y'] + 30
    d.mouse.move(sx, sy); d.mouse.down()
    for i in range(1, 21): d.mouse.move(sx + (tx - sx) * i / 20, sy + (ty - sy) * i / 20); d.wait_for_timeout(16)
    d.wait_for_timeout(300)
    for k in range(3): d.mouse.move(tx + k % 2, ty + 1); d.wait_for_timeout(60)
    line = d.evaluate("(() => { const l = document.querySelector('#drop-line'); const r = l.getBoundingClientRect(); return l.classList.contains('on') && parseFloat(l.style.height) > parseFloat(l.style.width) && parseFloat(l.style.left) < %s; })()" % (first['x'] + 4))
    check(line, f'at the left edge: an upright drop line there ({line})')
    d.mouse.up()
    until(lambda: col('C') == '0' and col('A') == '1', 5); settle(d)
    check([col(g) for g in 'CAB'] == ['0', '1', '2'], f"dropped: C first, A and B pushed one to the right ({[col(g) for g in 'ABC']})")
    check(not errors, f'no page errors {errors}')
    ctx.close()
done()
