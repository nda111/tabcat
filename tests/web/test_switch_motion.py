"""Another workspace or category, and the editor closing, as 1.x's (its app.js: switchBoard, switchCats, the dialogs' close), seen frame
by frame. Another workspace: the old cards leave (fading, shrinking to .92, 150ms) and only then the new ones arrive one after another
(from .94, springing a little past); the old category tabs fade out where they were as the new ones settle in from just above, one after
another; the old heading fades out where it was as the new one fades in. Another category: its cards the same. The editor closing:
it fades, shrinking a little (to .95), in about 120ms, the dimmed page behind lightening alongside; what was typed in it put back."""
from common import *

WS = [W('Home', [C('General', [G('A', [L('a1')], 0), G('B', [L('b1')], 1), G('Cc', [L('c1')], 0)]), C('Other', [G('O', [L('o1')])])]),
      W('Spare', [C('S1', [G('S', [L('s1')], 0), G('T', [L('t1')], 1)]), C('S2', [G('U', [L('u1')])]), C('S3', [G('V', [L('v1')])])])]

SAMPLER = """() => new Promise((ok) => {
  const out = [], t0 = performance.now()
  const look = (e) => { if (!e) return null; const s = getComputedStyle(e), m = new DOMMatrix(s.transform); return { o: +s.opacity, k: m.a, y: m.f } }
  const f = () => {
    out.push({ t: performance.now() - t0,
      copy: look(document.querySelector('.board[data-fading] .tc-group')),
      n1: look(document.querySelectorAll('#board .tc-group')[0]), n2: look(document.querySelectorAll('#board .tc-group')[1]),
      tabGhost: look(document.querySelector('.cat-bar-box > .cat-tab-leaving')), tab: look(document.querySelector('#cat-bar .cat-tab')),
      headGhost: look(document.querySelector('.swap-leaving[data-fading]')), headGhostText: document.querySelector('.swap-leaving[data-fading]')?.textContent ?? null,
      head: look(document.querySelector('#ws-head h1')),
      listy: document.querySelectorAll('[data-fading][data-pick], [data-fading] :is([data-pick], [data-key], [data-list])').length,
      dlg: look(document.querySelector('#editor')), veil: look(document.querySelector('[data-slot=dialog-overlay]')) })
    if (performance.now() - t0 < 800) requestAnimationFrame(f); else ok(out)
  }
  requestAnimationFrame(f)
})"""


def watch(d, act, start=('copy', 'tabGhost', 'headGhost')):
    """Each frame while `act` is done, timed from the first frame it shows in (the first with one of `start`)"""
    d.evaluate('() => { window.__p = (' + SAMPLER + ')() }')
    act()
    frames = d.evaluate('window.__p')
    at = next((i for i, f in enumerate(frames) if any(f[k] for k in start)), 0)
    return [{**f, 't': f['t'] - frames[at]['t']} for f in frames[at:]]


def edit(d, gid):
    d.click(f'.tc-group[data-id="{gid}"] .group-head', button='right'); d.get_by_role('menuitem', name='Edit…').click()
    d.wait_for_selector('#editor'); d.wait_for_timeout(500)


def first(frames, key, test):
    return next((f['t'] for f in frames if f[key] and test(f[key])), None)


def board(frames, where):
    """The old cards leave, then the new arrive, one after another, springing a little past"""
    copies = [f for f in frames if f['copy']]
    check(copies and any(.05 < f['copy']['o'] < .95 and .92 <= f['copy']['k'] < .995 for f in copies),
          f"{where}: the old cards fade, shrinking ({[(round(f['t']), round(f['copy']['o'], 2), round(f['copy']['k'], 3)) for f in copies[:8]]})")
    check(copies and copies[-1]['t'] < 260 and frames[-1]['copy'] is None, f"{where}: and are gone after about 150ms (last seen at {copies and round(copies[-1]['t'])}ms)")
    early = [f for f in frames if f['t'] < 90 and f['n1']]
    check(early and all(f['n1']['o'] < .05 for f in early), f"{where}: the new cards wait meanwhile ({[round(f['n1']['o'], 2) for f in early]})")
    a, b = first(frames, 'n1', lambda x: x['o'] > .1), first(frames, 'n2', lambda x: x['o'] > .1)
    check(a is not None and b is not None and 100 < a < 240 and b > a, f'{where}: then they arrive, one after another (the first at {a and round(a)}ms, the second at {b and round(b)}ms)')
    ks = [f['n1']['k'] for f in frames if f['n1'] and f['n1']['o'] > .05]
    check(any(.94 <= k < .99 for k in ks) and max(ks) > 1.002 and abs(frames[-1]['n1']['k'] - 1) < .002 and frames[-1]['n1']['o'] == 1,
          f'{where}: growing from .94, a little past, then still ({[round(k, 3) for k in ks[:14]]})')


serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, WS)
    d.wait_for_timeout(600)

    # ---- another workspace
    frames = watch(d, lambda: d.click('.ws-item[data-id="Spare"]'))
    check(until(lambda: d.inner_text('#ws-head h1') == 'Spare'), 'another workspace: it opens')
    board(frames, 'another workspace')
    check(not any(f['listy'] for f in frames), 'the leaving copies aren\'t taken for things of a list (no data-pick, data-key, data-list)')
    ghosts = [f for f in frames if f['tabGhost']]
    check(ghosts and any(.05 < f['tabGhost']['o'] < .95 for f in ghosts) and ghosts[-1]['t'] < 300 and frames[-1]['tabGhost'] is None,
          f"the old tabs fade out where they were ({[(round(f['t']), round(f['tabGhost']['o'], 2)) for f in ghosts[:8]]})")
    tabs = [f for f in frames if f['tab'] and f['t'] < 400]
    check(any(f['tab']['o'] < .9 and -10.5 <= f['tab']['y'] < -1 for f in tabs) and frames[-1]['tab']['o'] == 1 and abs(frames[-1]['tab']['y']) < .1,
          f"the new ones settle in from just above ({[(round(f['t']), round(f['tab']['o'], 2), round(f['tab']['y'], 1)) for f in tabs[:10]]})")
    a = first(frames, 'tab', lambda x: x['o'] > .05)
    check(a is not None and 20 < a < 180, f'after a moment ({a and round(a)}ms)')
    d.wait_for_timeout(300)
    order = d.evaluate("[...document.querySelectorAll('#cat-bar .cat-tab')].map((e) => e.getAnimations().length)")
    check(order == [0, 0, 0], f'and are still at the end ({order})')
    heads = [f for f in frames if f['headGhost']]
    check(heads and heads[0]['headGhostText'] == 'Home' and any(.05 < f['headGhost']['o'] < .95 for f in heads) and frames[-1]['headGhost'] is None,
          f"the old heading fades out where it was ({[(round(f['t']), round(f['headGhost']['o'], 2)) for f in heads[:8]]})")
    check(any(f['head'] and f['headGhost'] and .05 < f['head']['o'] < .95 for f in frames) and frames[-1]['head']['o'] == 1,
          f"as the new one fades in over it ({[(round(f['t']), round(f['head']['o'], 2)) for f in frames[:12]]})")
    check(d.locator('[data-fading]').count() == 0 and d.locator('#board .tc-group').count() == 2, 'nothing left over: the new board only')

    # ---- another category: the same for the cards; the tabs stay
    frames = watch(d, lambda: d.click('.cat-tab[data-id="S2"]'))
    check(until(lambda: d.locator('#board .tc-group[data-id="U"]').count() == 1), 'another category: it opens')
    copies = [f for f in frames if f['copy']]
    check(copies and any(.05 < f['copy']['o'] < .95 and f['copy']['k'] < .995 for f in copies) and not any(f['tabGhost'] or f['headGhost'] for f in frames),
          'another category: its old cards leave as they do, the tabs and the heading as they are')
    a = first(frames, 'n1', lambda x: x['o'] > .1)
    check(a is not None and 100 < a < 240, f'and the new arrive after them ({a and round(a)}ms)')
    d.wait_for_timeout(400)

    # back, quickly twice: it ends on the last, nothing left over
    d.click('.ws-item[data-id="Home"]'); d.wait_for_timeout(60); d.click('.ws-item[data-id="Spare"]')
    d.wait_for_timeout(900)
    check(d.inner_text('#ws-head h1') == 'Spare' and d.locator('[data-fading]').count() == 0 and d.locator('#board .tc-group[data-id="U"]').count() == 1
          and d.evaluate("[...document.querySelectorAll('#board .tc-group')].every((e) => getComputedStyle(e).opacity === '1')"), 'switched twice quickly: the last, as it is')

    # ---- the editor closing (Esc), what was typed put back
    edit(d, 'U')
    d.fill('#editor input[name=name]', 'U typed')
    check(until(lambda: d.inner_text('.tc-group[data-id="U"] .group-head .name') == 'U typed'), 'the editor: what is typed shows on the card')
    frames = watch(d, lambda: d.keyboard.press('Escape'), start=())
    open_ = [f for f in frames if f['dlg']]
    check(open_ and any(.05 < f['dlg']['o'] < .95 and .95 <= f['dlg']['k'] < .995 for f in open_),
          f"closed: it fades, shrinking a little ({[(round(f['t']), round(f['dlg']['o'], 2), round(f['dlg']['k'], 3)) for f in open_[:8]]})")
    check(open_ and min(f['dlg']['k'] for f in open_) >= .949, f"to .95 at most ({open_ and round(min(f['dlg']['k'] for f in open_), 3)})")
    gone = next((f['t'] for f in frames if not f['dlg']), None)
    check(gone is not None and 60 < gone < 220, f'in about 120ms (gone at {gone and round(gone)}ms)')
    veils = [f['veil']['o'] for f in frames if f['veil']]
    check(veils and any(.05 < o < .95 for o in veils) and frames[-1]['veil'] is None, f'the page behind lightens alongside ({[round(o, 2) for o in veils[:8]]})')
    check(until(lambda: d.inner_text('.tc-group[data-id="U"] .group-head .name') == 'U'), 'and what was typed is put back')
    check(find(d, 'U')['name'] == 'U', 'the doc untouched')

    # saved: it goes the same way, kept
    edit(d, 'U')
    d.fill('#editor input[name=name]', 'U kept')
    frames = watch(d, lambda: d.click('#editor button[type=submit]'), start=())
    check(any(f['dlg'] and .05 < f['dlg']['o'] < .95 for f in frames) and frames[-1]['dlg'] is None, 'saved: it goes the same way')
    check(until(lambda: find(d, 'U')['name'] == 'U kept') and d.inner_text('.tc-group[data-id="U"] .group-head .name') == 'U kept', 'and is kept')

    # opened again at once while closing: it stays open, its fields as they are now
    edit(d, 'U')
    d.keyboard.press('Escape'); d.wait_for_timeout(40)
    edit(d, 'U')
    check(d.locator('#editor').count() == 1 and d.locator('#editor').evaluate('e => getComputedStyle(e).opacity') == '1'
          and d.input_value('#editor input[name=name]') == 'U kept', 'opened again while closing: open, as it is')
    d.keyboard.press('Escape')
    check(until(lambda: d.locator('#editor').count() == 0), 'and closes again')
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()
done()
