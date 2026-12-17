"""A box drawn to pick, the cursor wandering in and out of things, over none, one and many (corecat's 82_drag_selection_flicker.md): while
it's drawn, only the box and what it covers change; what depends on something being picked (1.x's select mode, its dimming) settles once,
on letting go; Escape puts back what was picked before. Every element is looked at in every frame: its colours, how see-through it is, and
where it is."""
from common import *

# (every element's look and place, against the first frame the box was there in; the things a box picks (data-pick, a tab) are left out, not
# what's in them)
WATCH = """() => {
  const look = (e) => { const s = getComputedStyle(e), b = e.getBoundingClientRect()
    return [s.opacity, s.backgroundColor, s.color, s.borderTopColor, s.outlineColor, s.display, s.visibility, getComputedStyle(e, '::after').opacity, Math.round(b.x), Math.round(b.y), Math.round(b.width), Math.round(b.height)].join(' ') }
  const w = window.watched = { first: null, off: {}, frames: 0, slow: [], on: true }
  const was = new Map()
  const tick = () => {
    if (!w.on) return
    if (document.querySelector('.corecat-marquee')) {
      const all = [...document.body.querySelectorAll('*')].filter((e) => !e.matches('.corecat-marquee, [data-pick], .tab-row, script, style') && !e.closest('svg'))
      const now = new Map(all.map((e) => [e, look(e)]))
      w.frames++
      if (!w.first) w.first = now
      else {
        for (const [e, l] of now) if (w.first.get(e) !== l) { const k = `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}.${[...e.classList].slice(0, 2).join('.')}`; w.off[k] = `${w.first.get(e)} -> ${l}` }
        for (const a of document.getAnimations()) { const e = a.effect?.target, ms = a.effect?.getTiming().duration; if (e?.matches?.('[data-pick], .tab-row') && ms > 80) w.slow.push(`${e.className}:${a.transitionProperty}:${ms}`) }
      }
    }
    requestAnimationFrame(tick)
  }
  requestAnimationFrame(tick)
}"""

WS = [W('Home', [C('General', [G('A', [L('a1'), L('a2')], 0), G('B', [L('b1'), L('b2')], 1), G('Cc', [L('c1')], 0), G('D', [L('d1')], 1)])]), W('Spare', [C('S', [G('Sg', [L('s1')])])])]
serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False, mouse=True)
    for i in range(3): ctx.new_page().goto(page_url(f'open{i}'))
    d = dashboard(ctx, sw, WS, size=(1500, 900)); d.bring_to_front(); d.wait_for_timeout(1200)
    box = lambda sel: d.locator(sel).first.bounding_box()
    picked = lambda kind='groups': sorted(d.evaluate("(k) => [...document.querySelectorAll(`[data-pick=${k}][data-picked]`)].map((e) => e.dataset.key)", kind))
    mode = lambda: d.evaluate("document.body.classList.contains('select-mode')")

    def wander(start, spots, what, keys=(), end='up'):
        """A box from `start`, the cursor going round `spots` twice; what changed meanwhile that shouldn't have"""
        d.mouse.move(*start); d.wait_for_timeout(350)
        d.evaluate(WATCH)
        for k in keys: d.keyboard.down(k)
        d.mouse.down(); d.mouse.move(start[0] + 5, start[1] - 5); d.wait_for_timeout(250)
        counts = set()
        for _ in range(2):
            for s in spots:
                d.mouse.move(*s, steps=6); d.wait_for_timeout(110)
                counts.add(d.locator('#board [data-pick][data-picked], .tab-row.picked, #ws-list [data-picked]').count())
        seen = d.evaluate('() => { const w = window.watched; w.on = false; return { off: w.off, frames: w.frames, slow: [...new Set(w.slow)] } }')
        if end == 'Escape': d.keyboard.press('Escape'); d.wait_for_timeout(100)
        d.mouse.up()
        for k in keys: d.keyboard.up(k)
        check(seen['frames'] > 20 and len(counts) > 1, f"{what}: drawn over more and fewer ({seen['frames']} frames, {sorted(counts)} picked)")
        check(not seen['off'], f"{what}: nothing else changes meanwhile ({len(seen['off'])}: {list(seen['off'].items())[:4]})")
        check(not seen['slow'], f"{what}: what it covers shows it at once ({seen['slow'][:4]})")
        d.wait_for_timeout(500)

    a, b, c, e = (box(f'.tc-group[data-id="{k}"]') for k in ('A', 'B', 'Cc', 'D'))
    low = max(c['y'] + c['height'], e['y'] + e['height']) + 100
    start = (b['x'] - 7, low)  # (empty space between the columns, below the cards)
    over = [(c['x'] + 40, c['y'] + 30), (b['x'] - 7, low - 12), (e['x'] + 60, e['y'] + 30), (a['x'] + 30, a['y'] + 30), (b['x'] - 7, low - 12), (b['x'] + 50, b['y'] + 60), (b['x'] + 30, low + 20)]

    wander(start, over + [(c['x'] + 40, c['y'] + 30)], 'cards')
    check(picked() == ['Cc'] and mode(), f'let go: what it covers picked, and only then the select mode ({picked()}, {mode()})')
    d.keyboard.press('Escape'); d.wait_for_timeout(300)
    wander(start, over, 'cards, let go over none')
    check(picked() == [] and not mode(), f'let go over none: nothing picked, no select mode ({picked()}, {mode()})')

    # with rows picked before: kept till it's let go; Escape: back as it was
    d.locator('.item[data-id="b1"] .link-row').click(modifiers=['Shift']); d.wait_for_timeout(200)
    check(picked('items') == ['b1'], f"a row picked ({picked('items')})")
    wander(start, over, 'cards, a row picked before, Escape', end='Escape')
    check(picked('items') == ['b1'] and picked() == [] and not mode(), f"Escape: the row still picked, no card ({picked('items')}, {picked()}, {mode()})")
    wander(start, over + [(c['x'] + 40, c['y'] + 30)], 'cards, a row picked before')
    check(picked('items') == [] and picked() == ['Cc'] and mode(), f"let go: the card instead of the row ({picked('items')}, {picked()})")
    wander(start, over, 'cards, one picked before, Escape', end='Escape')
    check(picked() == ['Cc'] and mode(), f'Escape: the card still picked ({picked()}, {mode()})')
    d.keyboard.press('Escape'); d.wait_for_timeout(300)

    # a card's rows, with Shift
    r1, r2 = box('.item[data-id="a1"]'), box('.item[data-id="a2"]')
    right = r1['x'] + r1['width'] - 6
    wander((right, r1['y'] - 2), [(right - 40, r1['y'] + 10), (right - 60, r1['y'] - 2), (right - 80, r2['y'] + 10), (right + 60, r1['y'] - 20)], "a card's rows", keys=['Shift'])
    d.keyboard.press('Escape')

    # the open tabs, and the workspaces
    if d.locator('#windows .tab-row').count():
        t1, tn = box('#windows .tab-row'), d.locator('#windows .tab-row').last.bounding_box()
        wander((t1['x'] + 60, tn['y'] + tn['height'] + 60), [(t1['x'] + 100, tn['y'] + 5), (t1['x'] + 90, tn['y'] + tn['height'] + 40), (t1['x'] + 120, t1['y'] + 5), (b['x'] + 50, b['y'] + 60)], 'the open tabs')
    else: check(False, 'the open tabs are there')
    d.keyboard.press('Escape'); d.wait_for_timeout(400) # (the tabs picked: a press elsewhere would let go of them, fading, once)
    w = d.locator('#ws-list .ws-item').last.bounding_box()
    wander((w['x'] + 60, w['y'] + w['height'] + 90), [(w['x'] + 90, w['y'] + 5), (w['x'] + 70, w['y'] + w['height'] + 70), (w['x'] + 40, box('#ws-list .ws-item')['y'] + 5), (b['x'] + 50, b['y'] + 60)], 'the workspaces')
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()
done()
