"""A group's note, as 1.x's (27_v2_notes_result.md; 1.x's test_board.py and test_render.py, and its app.css / markdown.js): the markdown it
renders (and the HTML it doesn't), a task's box 1.x's size, centred on the first line of its text 7px from it; a box clicked ticks the task,
kept, one step to undo, the box filling and the strike sweeping in; written in place by a click on it, the card's note button or its menu's
Note, kept by Ctrl+Enter, Esc or a click elsewhere (one note written at a time); the note growing or shrinking from the other's height on
the swap, what is below just following it (no slide of its own); emptied, it closes up; in an empty group the body opens with the editor; a
long note grows with its lines (no scrollbar of its own: the board scrolls); on a phone (390px) the same."""
from common import *

NOTE = ('# Title\n**bold** *em* ~~gone~~ `code` [site](https://example.com) [bad](javascript:alert(1)) <b>raw</b>\n\n'
        '- [ ] first task\n- [x] done task\n[ ] a long task whose text wraps over more than one line in a narrow card for sure\n\n'
        '> a quote\n\n1. one\n2. two\n\n---\n\n```\ncode block\n```')
LONG = '\n'.join(f'line {i} of a long note' for i in range(40))
WS = [W('Home', [C('General', [
    G('A', [L('a1'), L('a2')], 0, note=NOTE), G('Below', [L('b1')], 0),
    G('B', [L('b2')], 1, note='short **note**'), G('E', [], 1),
    G('Long', [L('l1')], 2, note=LONG)])])]

Gs = lambda g: f'.tc-group[data-id="{g}"]'
EDIT = lambda g: f'{Gs(g)} textarea.note-edit'

TASKS = """(sel) => [...document.querySelectorAll(sel + ' .note li.task')].map((li) => {
  const b = li.querySelector('input').getBoundingClientRect(), t = li.querySelector('.task-text'), r = document.createRange()
  r.selectNodeContents(t)
  const first = r.getClientRects()[0], cs = getComputedStyle(li.querySelector('input'))
  return { w: b.width, h: b.height, gap: t.getBoundingClientRect().left - b.right, off: (b.top + b.height / 2) - (first.top + first.height / 2), radius: cs.borderTopLeftRadius, lines: r.getClientRects().length }
})"""

# each frame for a while: the height of `sel`, and how far the largest transform among `moving` moves it
SAMPLER = """([sel, moving]) => new Promise((ok) => {
  const hs = [], moved = [], t0 = performance.now()
  const f = () => {
    const el = document.querySelector(sel)
    hs.push(el ? el.getBoundingClientRect().height : -1)
    moved.push(Math.max(0, ...[...document.querySelectorAll(moving)].map((e) => { const m = new DOMMatrix(getComputedStyle(e).transform); return Math.hypot(m.e, m.f) })))
    if (performance.now() - t0 < 700) requestAnimationFrame(f); else ok({ hs, moved })
  }
  requestAnimationFrame(f)
})"""


def watch(d, sel, moving, act):
    d.evaluate("([s, m]) => { window.__n = (" + SAMPLER + ")([s, m]) }", [sel, moving])
    act()
    return d.evaluate('window.__n')


def on_way(hs):
    """Some frame's height strictly between the first real one and the last (on its way)"""
    hs = [h for h in hs if h >= 0]
    a, b = hs[0], hs[-1]
    lo, hi = min(a, b), max(a, b)
    return hi - lo > 10 and any(lo + 2 < h < hi - 2 for h in hs)


def settle(d):
    time.sleep(.05)
    until(lambda: d.evaluate("() => !document.getAnimations().some((a) => a.playState === 'running')"), 3, .03)


def check_boxes(d, where):
    ts = d.evaluate(TASKS, Gs('A'))
    check(len(ts) == 3 and all(t['w'] == 16 and t['h'] == 16 and t['radius'] == '4px' for t in ts), f"{where}: the tasks' boxes corecat's Checkbox's, 16px with 4px corners ({ts})")
    check(all(abs(t['gap'] - 7) < .5 for t in ts), f"{where}: 7px between box and text, as 1.x ({[t['gap'] for t in ts]})")
    check(all(abs(t['off']) < 1 for t in ts) and ts[2]['lines'] > 1, f"{where}: each box centred on its text's first line, a wrapped one's too ({[(round(t['off'], 2), t['lines']) for t in ts]})")


serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False, mouse=True)
    d = dashboard(ctx, sw, WS)
    note = lambda g: find(d, g)['note']
    settle(d)

    # ---------- what it renders ----------
    a = Gs('A') + ' .note'
    check(d.locator(a + ' h3').inner_text() == 'Title', 'a heading, a size down (# is h3, as 1.x)')
    check([d.locator(a + ' ' + t).first.inner_text() for t in ('strong', 'em', 'del', 'p > code')] == ['bold', 'em', 'gone', 'code'], 'bold, italic, struck, code')
    link = d.locator(a + ' a').first
    check(link.inner_text() == 'site' and link.get_attribute('href') == 'https://example.com' and link.get_attribute('target') == '_blank', 'a link, opening in a new tab')
    check(d.locator(a + ' a').count() == 1 and '[bad](javascript:alert(1))' in d.inner_text(a), 'a javascript: link stays text')
    check(d.locator(a + ' b').count() == 0 and '<b>raw</b>' in d.inner_text(a), 'HTML in it stays text')
    check(d.locator(a + ' blockquote').inner_text() == 'a quote' and d.locator(a + ' ol li').count() == 2 and d.locator(a + ' hr').count() == 1 and d.locator(a + ' pre code').inner_text() == 'code block',
          'a quote, a numbered list, a rule, a code block')
    check([d.get_attribute(f'{a} li.task:nth-child({i}) input', 'data-line') for i in (1, 2, 3)] == ['3', '4', '5'] and d.is_checked(f'{a} input[data-line="4"]'),
          'task boxes, each with its line, the done one ticked')
    check(d.get_attribute(a, 'title') == 'Click to edit note' and d.evaluate(f"getComputedStyle(document.querySelector('{a}')).cursor") == 'text', 'a text cursor and a tip: a click writes it')
    check_boxes(d, 'computer')

    # ---------- a box ticked ----------
    d.click(f'{a} input[data-line="3"]')
    seen = d.evaluate(f"""() => {{ const li = document.querySelector('{a} input[data-line="3"]').closest('li')
      return {{ cls: li.className, box: li.querySelector('input').getAnimations().length, tick: document.getAnimations().filter((x) => x.effect?.pseudoElement === '::before').length, strike: li.querySelector('.task-text').getAnimations().length }} }}""")
    check('ticking' in seen['cls'] and seen['box'] >= 1 and seen['strike'] >= 1, f'ticked: the box fills, the tick pops, the strike sweeps ({seen})')
    check(until(lambda: '- [x] first task' in note('A')), 'and kept')
    settle(d)
    check(d.is_checked(f'{a} input[data-line="3"]') and d.locator(f'{a} li.task.done').count() == 2 and d.locator(EDIT('A')).count() == 0, 'shown ticked, the note not opened for writing')
    d.keyboard.press('Control+z')
    check(until(lambda: '- [ ] first task' in note('A')) and note('A') == NOTE, 'one step to undo')
    settle(d)
    d.click(f'{a} input[data-line="4"]')
    check('unticking' in d.get_attribute(f'{a} input[data-line="4"] >> xpath=..', 'class'), 'unticked: the box empties, the strike goes back')
    check(until(lambda: '- [ ] done task' in note('A')), 'and kept')
    settle(d)

    # ---------- written in place ----------
    b = Gs('B') + ' .note'
    h0 = d.evaluate(f"document.querySelector('{b}').getBoundingClientRect().height")
    seen = watch(d, f"{Gs('B')} .group-body > :is(.note, .note-edit)", '.tc-group[data-id="E"], .tc-group[data-id="E"] *', lambda: d.click(b + ' strong'))
    check(d.evaluate(f"document.activeElement === document.querySelector('{EDIT('B')}')"), 'a click on the note writes it')
    check(d.evaluate(f"(() => {{ const t = document.querySelector('{EDIT('B')}'); return t.selectionStart === t.value.length && t.value === 'short **note**' }})()"), 'its text, the caret at the end')
    check(on_way([h0] + seen['hs']) and max(seen['moved']) < 1, f"the editor grows from the note's height, the card below just following ({[round(h) for h in seen['hs'][:10]]}, moved {max(seen['moved']):.1f})")
    ed = d.evaluate(f"(() => {{ const c = getComputedStyle(document.querySelector('{EDIT('B')}')); return [c.minHeight, c.resize, c.overflowY, c.fieldSizing, c.fontSize, c.lineHeight] }})()")
    check(ed == ['90px', 'none', 'hidden', 'content', '12px', '17.4px'], f"1.x's editor: at least 90px, as tall as its lines, 12px monospace ({ed})")
    check(d.get_attribute(EDIT('B'), 'placeholder') == 'Markdown note…  (Ctrl+Enter to save)', 'its placeholder')
    d.keyboard.type(' and more')
    h1 = d.evaluate(f"document.querySelector('{EDIT('B')}').getBoundingClientRect().height")
    seen = watch(d, f"{Gs('B')} .group-body > :is(.note, .note-edit)", '.tc-group[data-id="E"], .tc-group[data-id="E"] *', lambda: d.keyboard.press('Control+Enter'))
    check(until(lambda: note('B') == 'short **note** and more'), 'Ctrl+Enter keeps it')
    check(on_way([h1] + seen['hs']) and max(seen['moved']) < 1, f"the note shrinks from the editor's height, the card below just following ({[round(h) for h in seen['hs'][:10]]})")
    check(d.locator(b + ' strong').count() == 1 and d.locator(EDIT('B')).count() == 0, 'shown as markdown again')
    settle(d)

    d.click(b); d.keyboard.type('!'); d.keyboard.press('Escape')
    check(until(lambda: note('B') == 'short **note** and more!') and d.locator(EDIT('B')).count() == 0, 'Esc keeps it too, as 1.x')
    settle(d)
    d.click(b); d.keyboard.type('?'); d.mouse.click(5, 790)
    check(until(lambda: note('B') == 'short **note** and more!?') and d.locator(EDIT('B')).count() == 0, 'so does a click elsewhere')
    settle(d)

    d.click(f'{Gs("B")} [aria-label="Note"]')
    check(until(lambda: d.evaluate(f"document.activeElement === document.querySelector('{EDIT('B')}')")), "the card's note button writes it")
    d.keyboard.type('#')
    d.click(f'{Gs("A")} .note p')
    check(until(lambda: note('B').endswith('?#')) and d.locator(EDIT('B')).count() == 0 and d.locator(EDIT('A')).count() == 1, 'another note written: the first kept and closed (one at a time)')
    d.keyboard.press('Control+Enter'); settle(d)

    d.click(f'{Gs("B")} .group-head .name', button='right')
    d.get_by_role('menuitem', name='Note').click()
    check(until(lambda: d.evaluate(f"document.activeElement === document.querySelector('{EDIT('B')}')")), "the card's menu: Note")
    d.keyboard.press('Control+Enter'); settle(d)
    d.click(f'{Gs("B")} .group-head .name', button='right')
    d.get_by_role('menu').wait_for()
    d.keyboard.press('n')
    check(until(lambda: d.evaluate(f"document.activeElement === document.querySelector('{EDIT('B')}')")), '…or N in it')
    settle(d)

    # ---------- emptied: it closes up ----------
    d.fill(EDIT('B'), '')
    seen = watch(d, f"{Gs('B')} .group-body > :is(.note-edit, .note-spacer)", '.tc-group[data-id="E"], .tc-group[data-id="E"] *', lambda: d.keyboard.press('Control+Enter'))
    check(until(lambda: note('B') == ''), 'emptied, kept')
    check(on_way(seen['hs']) and max(seen['moved']) < 1, f"it closes up, the card below just following ({[round(h) for h in seen['hs'][:10]]})")
    settle(d)
    check(d.locator(f"{Gs('B')} :is(.note, .note-spacer, .note-edit)").count() == 0, 'and is gone')

    # ---------- an empty group: its body opens with the editor ----------
    check('empty-group' in d.get_attribute(Gs('E'), 'class'), 'an empty group: its head only')
    d.click(f'{Gs("E")} [aria-label="Note"]')
    check(until(lambda: d.evaluate(f"document.activeElement === document.querySelector('{EDIT('E')}')")) and 'empty-group' not in d.get_attribute(Gs('E'), 'class'), 'its note written: the body opens')
    d.keyboard.press('Control+Enter'); settle(d)
    check(until(lambda: 'empty-group' in d.get_attribute(Gs('E'), 'class')), 'nothing written: it closes again')

    # ---------- long: as tall as its lines ----------
    lg = Gs('Long') + ' .note'
    r = d.evaluate(f"(() => {{ const n = document.querySelector('{lg}'); return [n.scrollHeight - n.clientHeight, getComputedStyle(n).overflowY, n.querySelectorAll('p br').length] }})()")
    check(r == [0, 'visible', 39], f'a long note shown whole, no scrollbar of its own ({r})')
    d.click(lg); settle(d)
    r = d.evaluate(f"(() => {{ const n = document.querySelector('{EDIT('Long')}'); return [n.scrollHeight - n.clientHeight, n.offsetWidth - n.clientWidth, n.clientHeight > 600] }})()")
    check(r == [0, 0, True], f'written, it grows with its lines: no scrollbar of its own ({r})')
    d.keyboard.press('Control+Enter'); settle(d)

    check(not d.errors, f'no page errors ({d.errors})')

    # ---------- a phone ----------
    ph = d
    ph.set_viewport_size({'width': 390, 'height': 844})
    until(lambda: ph.locator('#app.narrow').count())
    settle(ph)
    check_boxes(ph, 'phone')
    ph.click(Gs('A') + ' .note p')
    check(until(lambda: ph.evaluate(f"document.activeElement === document.querySelector('{EDIT('A')}')")), 'phone: a tap on the note writes it')
    w = ph.evaluate(f"document.querySelector('{EDIT('A')}').getBoundingClientRect().right")
    check(w <= 390, f'phone: the editor within the screen ({w})')
    ph.keyboard.press('Control+Enter')
    check(until(lambda: ph.locator(EDIT('A')).count() == 0), 'phone: kept')
    check(not ph.errors, f'no page errors on the phone ({ph.errors})')
done()
