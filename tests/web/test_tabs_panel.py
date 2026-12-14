"""The open tabs panel (D6): the browser's windows and tabs (this window first), kept up to date as tabs open and close; a tab clicked is
gone to; Ctrl-click, Shift-click and a box pick tabs; this window saved into the default group (closed, as the setting says) and Ctrl+Z
taking that back (the links out, the tabs open again); duplicates closed; tabs suspended; a tab dragged to another place; shut to a rail;
not there on a phone. (1.x's test_move_tabs.py, test_default_group.py, test_new_tab.py, test_tabs_panel parts)"""
from common import *

WS = [W('Home', [C('General', [G('Inbox', [L('h1')], 0), G('Reading', [], 1)])])]
ORDER = "(w)=>chrome.tabs.query({windowId:w}).then(ts=>ts.filter(t=>(t.url||t.pendingUrl).includes('?')).map(t=>(t.url||t.pendingUrl).split('?')[1]).join(','))"
GROUPED = "(w)=>chrome.tabs.query({windowId:w}).then(ts=>ts.filter(t=>t.groupId!==-1).map(t=>(t.url||t.pendingUrl).split('?')[1]).join(','))"


carried = []

FOLD_FRAMES = """([sel, ms]) => { window.__f = new Promise((ok) => {
  // (each frame for a while: each of `sel`'s first elements' box, its translate (a glide) and opacity; null: not shown)
  const out = [], t0 = performance.now()
  const f = () => {
    out.push(sel.map((s) => { const e = document.querySelector(s); if (!e || !e.getClientRects().length) return null
      const r = e.getBoundingClientRect(), c = getComputedStyle(e); return { x: r.x, y: r.y, w: r.width, tr: c.translate === 'none' ? '' : c.translate, o: +c.opacity } }))
    if (performance.now() - t0 < ms) requestAnimationFrame(f); else ok(out)
  }
  requestAnimationFrame(f)
}) }"""


def drag(d, src, dst, where=0.5):
    d.wait_for_timeout(500)  # (the rows settled)
    s, t = d.locator(src).bounding_box(), d.locator(dst).bounding_box()
    sx, sy, tx, ty = s['x'] + 30, s['y'] + s['height'] / 2, t['x'] + t['width'] / 2, t['y'] + t['height'] * where
    d.mouse.move(sx, sy); d.mouse.down()
    for i in range(1, 21): d.mouse.move(sx + (tx - sx) * i / 20, sy + (ty - sy) * i / 20); d.wait_for_timeout(16)
    for k in range(3): d.mouse.move(tx + k % 2, ty); d.wait_for_timeout(60)
    # (what's carried: the tabs themselves, see-through, hidden where they are)
    carried.append(d.evaluate("[document.querySelectorAll('.tab-row.corecat-lifted').length, document.querySelectorAll('.tab-row.corecat-carried').length]"))
    d.mouse.up()


serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False, bars=True)  # (the browser's own scrollbars drawn: none should show)
    d = dashboard(ctx, sw, WS, look={'defaultGroupId': 'Reading', 'closeOnSave': True, 'pinnedDashboard': False})  # (not pinned: it stays in its window as others are gone to)
    other = sw.evaluate(f"chrome.windows.create({{url: ['a','b','c','d','e'].map(x => '{page_url('')}' + x), focused: false}}).then(w => w.id)")
    row = lambda x: f'#windows .tab-row[data-url$="?{x}"]'
    check(until(lambda: d.locator(row('e')).count() == 1), 'the panel lists the tabs of the windows')
    wins = d.locator('#windows .win')
    check(wins.count() == 2 and 'This window' in wins.nth(0).inner_text() and 'The other window' in wins.nth(1).inner_text(), f'this window first, then the other ({[wins.nth(i).locator(".win-head").inner_text() for i in range(wins.count())]})')

    # more than fit (a short window): the list scrolls with give and tabcat's slim bar, not the browser's (1.x's scroll feel)
    d.set_viewport_size({'width': 1300, 'height': 300}); d.wait_for_timeout(500)
    sc = "document.querySelector('#windows')"
    thumb = d.locator('.windows-box > .corecat-thumb')
    check(d.evaluate(f'{sc}.scrollHeight > {sc}.clientHeight') and native_bars(d, '#tabs-panel') == [] and not thumb.is_hidden(),
          f"a short window: the tabs scroll, with tabcat's bar, no browser scrollbar ({native_bars(d, '#tabs-panel')})")
    wb = d.locator('#windows').bounding_box()
    d.mouse.move(wb['x'] + wb['width'] / 2, wb['y'] + wb['height'] / 2); d.wait_for_timeout(300)
    top0 = thumb.bounding_box()['y']
    d.mouse.wheel(0, 120); d.wait_for_timeout(600)
    check(d.evaluate(f'{sc}.scrollTop') > 20 and thumb.is_visible() and thumb.bounding_box()['y'] > top0 + 3,
          f"the wheel scrolls it, the slim bar showing and moving ({d.evaluate(f'{sc}.scrollTop')}, {top0:.0f} → {thumb.bounding_box()['y']:.0f})")
    d.evaluate(f'{sc}.scrollTop = 0')
    d.set_viewport_size({'width': 1300, 'height': 800}); d.wait_for_timeout(400)
    here = int(wins.nth(0).get_attribute('data-window'))
    check('2 windows' in d.inner_text('#tab-stats') and '5 tabs' in d.inner_text(f'.win[data-window="{other}"] .win-head'), f"how many ({d.inner_text('#tab-stats')!r})")

    # live: a tab opened and closed
    sw.evaluate(f"chrome.tabs.create({{windowId: {other}, url: '{page_url('new')}', active: false}})")
    check(until(lambda: d.locator(row('new')).count() == 1), 'a tab opened: listed')
    sw.evaluate("chrome.tabs.query({}).then(ts => chrome.tabs.remove(ts.find(t => (t.url || t.pendingUrl).endsWith('?new')).id))")
    check(until(lambda: d.locator(row('new')).count() == 0), 'closed: gone from the list')

    # clicking a tab goes to it
    d.click(row('c'))
    check(until(lambda: sw.evaluate(f"chrome.tabs.query({{windowId: {other}, active: true}}).then(t => t[0].url)").endswith('?c')), 'a tab clicked: made the active one')
    check(until(lambda: 'active' in d.locator(row('c')).get_attribute('class')), 'and shown in bold')

    # picking: Ctrl-click, Shift-click (a range), a click elsewhere lets go
    d.click(row('a'), modifiers=['Control']); d.click(row('c'), modifiers=['Control'])
    picked = lambda: d.evaluate("[...document.querySelectorAll('#windows .tab-row.picked')].map(r => r.dataset.url.split('?')[1]).join(',')")
    check(until(lambda: picked() == 'a,c'), f'Ctrl-click picks tabs ({picked()})')
    d.click(row('a'), modifiers=['Control'])
    check(until(lambda: picked() == 'c'), f'and again: not ({picked()})')
    d.click(row('c'), modifiers=['Control']); d.click(row('c'), modifiers=['Control'])
    d.click(row('e'), modifiers=['Shift'])
    check(until(lambda: picked() == 'c,d,e'), f'Shift-click: those from the last one clicked up to it ({picked()})')
    d.mouse.click(1000, 25)
    check(until(lambda: picked() == ''), 'a click elsewhere lets go of them')
    # a box dragged over empty space below the tabs
    last = d.locator(row('e')).bounding_box(); first = d.locator(row('b')).bounding_box()
    d.mouse.move(last['x'] + 100, last['y'] + last['height'] + 40); d.mouse.down()
    for i in range(1, 11): d.mouse.move(last['x'] + 100, last['y'] + last['height'] + 40 - (last['y'] + last['height'] + 40 - first['y'] - 5) * i / 10); d.wait_for_timeout(16)
    d.mouse.up()
    check(until(lambda: picked() == 'b,c,d,e'), f'a box picks the tabs it covers ({picked()})')
    d.keyboard.press('Escape')
    check(until(lambda: picked() == ''), 'Escape lets go')

    # dragged within the panel: moved there (in the browser too)
    drag(d, row('e'), row('a'), 0.2)
    check(until(lambda: sw.evaluate(ORDER, other) == 'e,a,b,c,d'), f'a tab dragged before another moves there ({sw.evaluate(ORDER, other)})')
    check(until(lambda: d.evaluate(f"[...document.querySelectorAll('.win[data-window=\"{other}\"] .tab-row')].map(r => r.dataset.url.split('?')[1]).join(',')") == 'e,a,b,c,d'), 'and shown there')
    drag(d, row('e'), row('d'), 0.8)
    check(until(lambda: sw.evaluate(ORDER, other) == 'a,b,c,d,e'), f'and after one ({sw.evaluate(ORDER, other)})')
    # picked tabs move together
    d.click(row('a'), modifiers=['Control']); d.click(row('c'), modifiers=['Control'])
    drag(d, row('a'), row('e'), 0.8)
    check(until(lambda: sw.evaluate(ORDER, other) == 'b,d,e,a,c'), f'picked tabs move together, in their order ({sw.evaluate(ORDER, other)})')
    check(carried[0] == [1, 1] and carried[-1] == [2, 2], f'dragged, the tabs themselves are carried (one, then the two picked) ({carried})')
    check(until(lambda: not d.locator('.corecat-lifted, .corecat-carried').count()), 'nothing left once dropped')
    d.mouse.click(1000, 25)
    # tab groups: dropped between two of one it joins it, outside it leaves it
    sw.evaluate("(w)=>chrome.tabs.query({windowId:w}).then(ts=>chrome.tabs.group({tabIds:[ts[1].id, ts[2].id], createProperties:{windowId:w}}))", other)
    check(until(lambda: sw.evaluate(GROUPED, other) == 'd,e' and d.locator(f'{row("d")}[data-tg]').count() == 1), 'set up: d and e in a tab group (shown by its colour)')
    drag(d, row('a'), row('e'), 0.2)
    check(until(lambda: sw.evaluate(ORDER, other) == 'b,d,a,e,c' and sw.evaluate(GROUPED, other) == 'd,a,e'), f'dropped inside a tab group, it joins it ({sw.evaluate(ORDER, other)}; {sw.evaluate(GROUPED, other)})')
    drag(d, row('a'), row('c'), 0.8)
    check(until(lambda: sw.evaluate(ORDER, other) == 'b,d,e,c,a' and sw.evaluate(GROUPED, other) == 'd,e'), f'dropped outside, it leaves it ({sw.evaluate(ORDER, other)}; {sw.evaluate(GROUPED, other)})')
    # onto another window's head: to its end
    drag(d, row('b'), f'.win[data-window="{here}"] .win-head')
    check(until(lambda: sw.evaluate(ORDER, here).endswith('b') and 'b' not in sw.evaluate(ORDER, other).split(',')), f'onto a window: to its end ({sw.evaluate(ORDER, here)})')

    # Save this window: into the default group, closed (the setting); Ctrl+Z: the links out, the tabs open again
    for x in ('s1', 's2'): sw.evaluate(f"chrome.tabs.create({{windowId: {here}, url: '{page_url(x)}', active: false}})")
    check(until(lambda: d.locator(row('s2')).count() == 1), 'set up: two tabs in this window')
    d.click('#btn-save-all')
    saved = lambda: [n['name'] for n in find(d, 'Reading')['items']]
    check(until(lambda: saved() == ['b', 's1', 's2']), f'Save this window: its tabs into the default group, as links ({saved()})')
    urls = lambda: [t['url'] for t in tabs(sw)]
    check(until(lambda: not any(u.endswith(('?s1', '?s2', '?b')) for u in urls())), 'and closed (closeOnSave)')
    check(until(lambda: d.locator(row('s1')).count() == 0), 'gone from the panel')
    check(until(lambda: d.locator('[data-sonner-toast]', has_text='Saved 3 tabs').count() > 0), 'a toast says so')
    check(find(d, 'Reading')['items'][0]['url'].endswith('?b'), 'each link its address')
    d.mouse.click(1000, 25); d.keyboard.press('Control+z')
    check(until(lambda: saved() == []), f'Ctrl+Z: the links out again ({saved()})')
    check(until(lambda: sum(u.endswith(('?s1', '?s2', '?b')) for u in urls()) == 3), 'and the tabs open again')
    check(until(lambda: d.locator(row('s1')).count() == 1 and d.locator(f'.win[data-window="{here}"] .tab-row[data-url$="?s2"]').count() == 1), f"in this window ({d.evaluate('[...document.querySelectorAll(`#windows .tab-row`)].map(r => r.closest(`.win`).dataset.window + r.dataset.url.slice(-3))')}, here {here})")
    d.keyboard.press('Control+Shift+z')
    check(until(lambda: saved() == ['b', 's1', 's2'] and not any(u.endswith(('?s1', '?s2')) for u in urls())), 'Ctrl+Shift+Z: saved and closed again')
    d.keyboard.press('Control+z')
    check(until(lambda: saved() == [] and d.locator(row('s1')).count() == 1), 'and back')

    # one tab saved from its row's button; closed from its menu (Ctrl+Z opens it again)
    d.hover(row('s1')); d.click(f'{row("s1")} [aria-label="Save tab"]')
    check(until(lambda: saved() == ['s1']), f"a tab's own Save: into the default group ({saved()})")
    d.click(row('s2'), button='right')
    d.get_by_role('menuitem', name='Close tab').click()
    check(until(lambda: not any(u.endswith('?s2') for u in urls())), 'its menu: closed')
    check(until(lambda: d.locator('[data-sonner-toast]', has_text='Closed a tab').count() > 0), f"a toast offers to undo ({d.locator('[data-sonner-toast]').all_inner_texts()})")
    d.mouse.click(1000, 25); d.keyboard.press('Control+z')
    check(until(lambda: any(u.endswith('?s2') for u in urls())), f"Ctrl+Z: open again ({d.locator('[data-sonner-toast]').all_inner_texts()})")

    # duplicates closed (Ctrl+Z: back)
    check(d.locator('#btn-dedupe').is_disabled(), 'no duplicates: Dedupe greyed out')
    sw.evaluate(f"chrome.tabs.create({{windowId: {other}, url: '{page_url('c')}', active: false}})")
    check(until(lambda: d.locator(row('c')).count() == 2 and d.locator('#btn-dedupe').is_enabled()), 'a duplicate: Dedupe can')
    check('1 duplicate' in d.inner_text('#tab-stats'), f"counted ({d.inner_text('#tab-stats')!r})")
    d.click('#btn-dedupe')
    check(until(lambda: sum(u.endswith('?c') for u in urls()) == 1), 'Dedupe: the duplicate closed')
    check(until(lambda: d.locator('[data-sonner-toast]', has_text='duplicate tab').count() > 0), f"a toast offers to undo ({d.locator('[data-sonner-toast]').all_inner_texts()})")
    d.mouse.click(1000, 25); d.keyboard.press('Control+z')
    check(until(lambda: sum(u.endswith('?c') for u in urls()) == 2), f"Ctrl+Z: open again ({[u[-4:] for u in urls()]})")

    # suspended
    check(until(lambda: d.locator('#btn-suspend').is_enabled()), 'Suspend can')
    d.click('#btn-suspend')
    asleep = lambda: sw.evaluate("chrome.tabs.query({discarded: true}).then(ts => ts.length)")
    check(until(lambda: asleep() >= 3), f'Suspend: other tabs unloaded ({asleep()})')
    check(until(lambda: d.locator('#windows .tab-row.discarded').count() >= 3), 'shown dimmed, with a moon')
    check(until(lambda: '3 suspended' in d.inner_text('#tab-stats') or 'suspended' in d.inner_text('#tab-stats')), f"counted ({d.inner_text('#tab-stats')!r})")
    d.click(f'{row("d")}', button='right')
    d.get_by_role('menuitem', name='Resume tab').click()
    check(until(lambda: 'discarded' not in (d.locator(row('d')).get_attribute('class') or '')), 'its menu: resumed')

    # shut to a rail and open again, as 1.x's (corecat's lib/fold): its words fade at once as it starts to narrow, then its buttons go into a
    # column and its tabs to squares of their icons, gliding there from where they were (a translate), each window's count fading in;
    # opened, they glide back and the words fade in
    d.mouse.move(1000, 790); d.wait_for_timeout(300)
    probe = ['#tabs-panel', '#btn-dedupe', f'{row("e")} .fav', '#tabs-panel .panel-title', f'.win[data-window="{other}"] .win-count', row('e')]
    d.evaluate(FOLD_FRAMES, [probe, 700]); d.click('#tabs-toggle'); seen = d.evaluate('window.__f')
    check(until(lambda: d.locator('#tabs-panel').bounding_box()['width'] == 56), 'shut: a narrow rail')
    check(d.locator('#tabs-panel .panel-title').is_hidden() and d.locator(f'.win[data-window="{other}"] .win-count').is_visible(), "just icons, each window's count")
    widths, btn, fav = [f[0]['w'] for f in seen], [f[1] for f in seen], [f[2] for f in seen]
    check(any(56 + 10 < x < 290 - 10 for x in widths), f'the panel narrows, gliding ({[round(x) for x in widths[:12]]})')
    titles = [f[3]['o'] for f in seen if f[3]]
    check(titles and min(titles) < 1 and len(titles) < 8, f'its words fade at once, then are gone ({[round(o, 2) for o in titles]})')
    check(btn[-1]['x'] < btn[0]['x'] - 50 and btn[-1]['y'] > btn[0]['y'] + 40 and any(b['tr'] for b in btn)
          and any(btn[-1]['x'] + 3 < b['x'] < btn[0]['x'] - 3 and btn[0]['y'] + 3 < b['y'] < btn[-1]['y'] - 3 for b in btn),
          f"its buttons glide from a row into a column ({[(round(b['x']), round(b['y'])) for b in btn[:14]]})")
    # (its rows are the rail's squares from the start of the glide, not as wide as the panel is just then (they'd jump hundreds of pixels
    # and be clipped): an icon goes down to its square's place, smoothly, and stays in the rail's middle across)
    ys = [f['y'] for f in fav if f]
    check(any(f[5] and f[5]['tr'] for f in seen) and any(ys[0] + 3 < y < ys[-1] - 3 for y in ys) and max(ys) <= ys[-1] + 8
          and abs(fav[-1]['x'] - fav[0]['x']) < 6,
          f"its tabs glide to squares, each icon to the rail's middle ({[(round(f['x']), round(f['y'])) for f in fav[:14] if f]})")
    counts = [f[4]['o'] for f in seen if f[4]]
    check(counts and counts[0] < .5 and counts[-1] == 1, f"each window's count fades in ({[round(o, 2) for o in counts[:10]]})")
    d.evaluate(FOLD_FRAMES, [probe, 700]); d.click('#tabs-toggle'); seen = d.evaluate('window.__f')
    check(until(lambda: d.locator('#tabs-panel').bounding_box()['width'] == 290), 'opened again')
    btn, titles = [f[1] for f in seen], [f[3]['o'] for f in seen if f[3]]
    check(any(b['tr'] for b in btn) and any(btn[0]['y'] - 3 > b['y'] > btn[-1]['y'] + 3 for b in btn), f"its buttons glide back into a row ({[(round(b['x']), round(b['y'])) for b in btn[:14]]})")
    check(titles and titles[0] < .5 and titles[-1] == 1, f'its words fade in ({[round(o, 2) for o in titles[:10]]})')

    # Korean
    d.evaluate("""new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const s = r.result.transaction('kv', 'readwrite').objectStore('kv'); const q = s.get('doc'); q.onsuccess = () => { q.result.look.language = 'ko'; s.put(q.result, 'doc').onsuccess = ok } } })""")
    d.reload(); d.wait_for_selector('[data-ready]')
    check(until(lambda: '열린 탭' in d.inner_text('#tabs-panel .panel-title') and '이 창' in d.inner_text('#windows')), 'in Korean')

    # a phone: no panel
    d.set_viewport_size({'width': 390, 'height': 844})
    check(until(lambda: d.locator('#tabs-panel').count() == 0), 'a phone: no open tabs panel')
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()

# without the extension: no panel
with sync_playwright() as p:
    ctx, _, _ = launch(p, dashboard=False, extension=False)
    d = dashboard(ctx, None, WS)
    check(d.locator('#tabs-panel').count() == 0, 'no extension: no open tabs panel')
    ctx.close()
done()
