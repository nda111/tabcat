# The logo in the accent colour (page, tab icon, symbol), and a folder's guide line three quarters of the way
# across its chevron, with its items just past it.
from harness import *

ws = workspace('Look', [group('Nest', [link('a'), folder('f1', [link('b'), folder('f2', [link('c'), folder('f3', [link('d')], symbol=':tabcat:')], symbol='A')])])])
FAV = """new Promise(res=>{ const i=new Image(); i.onload=()=>{ const c=document.createElement('canvas'); c.width=c.height=64; const g=c.getContext('2d'); g.drawImage(i,0,0); res([...g.getImageData(20,40,1,1).data]) }; i.src=document.querySelector('#favicon').href; })"""
hue = lambda r, g, b: __import__('colorsys').rgb_to_hsv(r / 255, g / 255, b / 255)

serve()
errors = []
with sync_playwright() as p:
    ctx, sw = launch(p)
    d = dashboard(ctx, errors)
    for accent, lo, hi in (('purple', .70, .82), ('green', .33, .45)):
        settings(sw, accent=accent)
        until(lambda: (lambda h, s, _: lo < h < hi and s > .2)(*hue(*d.evaluate(FAV)[:3])))
        h, s, _ = hue(*d.evaluate(FAV)[:3])
        check(lo < h < hi and s > .2, f'{accent}: the tab icon takes its hue (h {h:.2f})')
    settings(sw, accent='mono')
    chroma = lambda px: (max(px[:3]) - min(px[:3])) / 255  # (mono is a near-black grey: little chroma, whatever its HSV saturation)
    until(lambda: chroma(d.evaluate(FAV)) < .03)
    c = chroma(d.evaluate(FAV))
    check(c < .03, f'mono: a grey tab icon (chroma {c:.3f})')
    logo = d.evaluate("(() => { const c = getComputedStyle(document.querySelector('#sidebar .logo')); return [c.backgroundColor, c.getPropertyValue('--accent') && getComputedStyle(document.documentElement).getPropertyValue('--accent'), c.maskImage || c.webkitMaskImage] })()")
    check(logo[0] == d.evaluate("(() => { const e = document.createElement('i'); e.style.color = 'var(--accent)'; document.body.append(e); const c = getComputedStyle(e).color; e.remove(); return c })()") and 'logo.svg' in logo[2], f'page logo: the accent, cut to the logo {logo}')
    # the favicon fades to a new accent over several frames
    d.evaluate("""window.__fav=[]; new MutationObserver(()=>window.__fav.push(performance.now())).observe(document.querySelector('#favicon'),{attributes:true})""")
    d.click('#btn-settings'); settle(d); d.click('#swatches .swatch[data-accent="blue"]'); time.sleep(.8)
    n = d.evaluate('window.__fav.length')
    check(n >= 5, f'tab icon fades to a new accent ({n} frames)')
    d.keyboard.press('Escape'); settle(d)

    seed(sw, d, ws)
    d.locator('#board .group .group-head .name').first.dblclick()
    until(lambda: d.locator('dialog[open] .emoji-grid button').first.get_attribute('data-emoji') == ':tabcat:')
    check(d.locator('dialog[open] .emoji-grid button').first.get_attribute('data-emoji') == ':tabcat:', 'symbol picker: the logo first')
    d.locator('dialog[open] .emoji-grid button').first.click(); settle(d)
    d.locator('dialog[open] .btn.primary').click()
    check(until(lambda: d.locator('#board .group .node-sym .sym-logo').count() == 1), 'the group shows the logo symbol')
    until(lambda: sw.evaluate("chrome.storage.local.get('tabcat').then(r=>r.tabcat.workspaces.find(w=>w.id==='Look').categories[0].groups[0].symbol)") == ':tabcat:')
    stored = sw.evaluate("chrome.storage.local.get('tabcat').then(r=>r.tabcat.workspaces.find(w=>w.id==='Look').categories[0].groups[0].symbol)")
    check(stored == ':tabcat:', f'the extension stores it ({stored!r})')

    SYM = "chrome.storage.local.get('tabcat').then(r=>r.tabcat.workspaces.find(w=>w.id==='Look').categories[0].groups[0].symbol)"
    # Enter after picking a symbol saves the editor
    d.locator('#board .group .group-head .name').first.dblclick()
    until(lambda: d.locator('dialog[open] .emoji-grid button').count() > 1); settle(d)
    pick = d.locator('dialog[open] .emoji-grid button').nth(1)
    em = pick.get_attribute('data-emoji'); pick.click()
    until(lambda: d.eval_on_selector('dialog[open] input.sym-box', 'e => e.value') == em); d.keyboard.press('Enter')
    until(lambda: not d.locator('dialog[open]').count() and sw.evaluate(SYM) == em)
    check(not d.locator('dialog[open]').count() and sw.evaluate(SYM) == em, f'click a symbol, Enter: saved ({em})')
    # in the search box: Enter picks the first match, a second Enter saves
    d.locator('#board .group .group-head .name').first.dblclick()
    until(lambda: d.locator('dialog[open] .emoji-grid button').count() > 1); settle(d)
    d.locator('dialog[open] .emoji-search').fill('k')
    until(lambda: d.locator('dialog[open] .emoji-grid button').first.get_attribute('data-emoji') == 'K'); d.keyboard.press('Enter')
    until(lambda: d.eval_on_selector('dialog[open] input.sym-box', 'e => e.value') == 'K')
    check(d.locator('dialog[open]').count() == 1 and d.eval_on_selector('dialog[open] input.sym-box', 'e => e.value') == 'K', 'search, Enter: picks the first match')
    d.keyboard.press('Enter')
    until(lambda: not d.locator('dialog[open]').count() and sw.evaluate(SYM) == 'K')
    check(not d.locator('dialog[open]').count() and sw.evaluate(SYM) == 'K', 'Enter again: saved')
    # flags: "국기" (or "flag") lists every flag; where flags aren't drawn (Windows, and this browser: two letters for
    # one), a font of them comes in, and the flag is drawn from it
    d.locator('#board .group .group-head .name').first.dblclick()
    until(lambda: d.locator('dialog[open] .emoji-grid button').count() > 1); settle(d)
    d.locator('dialog[open] .emoji-search').fill('국기')
    n = until(lambda: (c := d.locator('dialog[open] .emoji-grid button').count()) > 200 and c, 15)
    kr = d.locator('dialog[open] .emoji-grid button[data-emoji="\U0001F1F0\U0001F1F7"]').count()
    check(n and kr == 1, f'"국기": every flag to pick from ({n}, South Korea among them: {kr})')
    # (whether this browser draws a flag in colour itself: Windows doesn't, nor a Linux without a colour emoji font)
    drawn = d.evaluate("""() => { const c = document.createElement('canvas'); c.width = c.height = 24; const g = c.getContext('2d', { willReadFrequently: true });
        g.font = '20px sans-serif'; g.textBaseline = 'top'; g.fillText('\\u{1F1F0}\\u{1F1F7}', 0, 0); const px = g.getImageData(0, 0, 24, 24).data;
        for (let i = 0; i < px.length; i += 4) if (px[i + 3] && (px[i] !== px[i + 1] || px[i + 1] !== px[i + 2])) return true; return false; }""")
    if drawn:
        check(not d.evaluate("document.documentElement.classList.contains('flag-font')"), 'flags drawn here: no font of them comes in')
    else:
        font = d.evaluate("document.fonts.load('20px \"Country Flags\"', '\\u{1F1F0}\\u{1F1F7}').then(f => [document.documentElement.classList.contains('flag-font'), f.length])")
        check(font[0] and font[1] >= 1, f'flags not drawn here: their font comes in ({font})')
    # in other languages: "고양이" (Korean, whatever the dashboard's language)
    d.locator('dialog[open] .emoji-search').fill('고양이')
    cat = until(lambda: d.locator('dialog[open] .emoji-grid button[data-emoji="\U0001F431"]').count(), 20)
    check(cat, 'an emoji found by its Korean name ("고양이": 🐱)')
    # countries as people call them: "한국" (the data says 대한민국), "미국"
    d.locator('dialog[open] .emoji-search').fill('한국')
    kr = until(lambda: d.locator('dialog[open] .emoji-grid button').first.get_attribute('data-emoji') == '\U0001F1F0\U0001F1F7', 15)
    check(kr, f"\"한국\": 🇰🇷 first ({d.locator('dialog[open] .emoji-grid button').first.get_attribute('data-emoji')!r})")
    d.locator('dialog[open] .emoji-search').fill('미국')
    check(until(lambda: d.locator('dialog[open] .emoji-grid button').first.get_attribute('data-emoji') == '\U0001F1FA\U0001F1F8', 15), '"미국": 🇺🇸')
    # the grid moves as a search changes it: new symbols pop in, those gone fade out where they were
    d.locator('dialog[open] .emoji-search').fill('')
    until(lambda: d.locator('dialog[open] .emoji-grid button').count() > 10, 10); settle(d)
    d.evaluate("window.__moving = 0; requestAnimationFrame(function f() { window.__moving = Math.max(window.__moving, document.querySelectorAll('dialog[open] .emoji-grid button').length && [...document.querySelectorAll('dialog[open] .emoji-area *')].filter((e) => e.getAnimations().length).length); requestAnimationFrame(f); })")
    d.locator('dialog[open] .emoji-search').fill('cat')
    check(until(lambda: d.evaluate('window.__moving') > 3, 8), f"searched: the symbols move (pop in, fade out) ({d.evaluate('window.__moving')})")
    check(until(lambda: d.locator('dialog[open] .emoji-leaving').count() == 0, 3), "and those gone, gone once they've faded")
    bars = d.evaluate("(() => { const g = document.querySelector('dialog[open] .emoji-grid'); return [g.classList.contains('sf-nobar'), !!g.parentElement.querySelector('.sf-thumb'), getComputedStyle(g).overflowX, g.scrollWidth <= g.clientWidth]; })()")
    check(bars == [True, True, 'hidden', True], f"the symbols' scrollbar: tabcat's own (the browser's hidden), nothing sideways ({bars})")
    # the picker keeps its size, whatever a search finds: many, a few, none
    box = lambda: d.evaluate("(() => { const r = document.querySelector('dialog[open]').getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })()")
    sizes = [box()]
    for q, ok in (('zzqxjv', lambda: 'No' in d.inner_text('dialog[open] .emoji-status') or d.locator('dialog[open] .emoji-grid button').count() == 0), ('k', lambda: d.locator('dialog[open] .emoji-grid button').count() >= 1), ('', lambda: d.locator('dialog[open] .emoji-grid button').count() > 10)):
        d.locator('dialog[open] .emoji-search').fill(q); until(ok, 10); time.sleep(.3); sizes.append(box())
    check(len(set(map(tuple, sizes))) == 1, f'the symbol picker stays the same size, whatever is found ({sizes})')
    check(d.evaluate("(() => { const a = document.querySelector('dialog[open] .emoji-area'), s = a.querySelector('.emoji-status'); return !s.textContent || a.contains(s); })()"), '(what it says, in its area)')
    d.keyboard.press('Escape'); settle(d); d.keyboard.press('Escape'); settle(d)

    geo = d.evaluate("""() => [...document.querySelectorAll('#board .folder')].map(f => { const tw=f.querySelector(':scope>.folder-head>.twisty').getBoundingClientRect();
        const line=f.querySelector(':scope>.items').getBoundingClientRect(); return [f.dataset.id, tw.left + tw.width * .75, line.left + .5]; })""")
    check(len(geo) == 3 and all(abs(at - line) <= 1 for _, at, line in geo), f"a folder's guide line is 3/4 across its chevron {geo}")
    sib = d.evaluate("""() => { const f = document.querySelector('#board .folder'); const l = [...f.parentElement.children].find((x) => x.matches('.link'));
        const icon = (el) => el.querySelector(':scope>:is(.link-row,.folder-head)>:is(img,.sym)').getBoundingClientRect().left; return l ? [icon(f), icon(l)] : null; }""")
    check(sib is None or abs(sib[0] - sib[1]) <= .5, f"a folder's symbol lines up with the links beside it {sib}")
    # following the system: its switch to dark cross-fades (a view transition from the old look), and
    # the page then follows the system again (no theme of its own left set)
    settings(sw, theme='auto'); time.sleep(1)
    d.emulate_media(color_scheme='light'); time.sleep(.5)
    d.evaluate("window.__olds = []; const o = document.startViewTransition.bind(document); document.startViewTransition = (f) => { __olds.push(document.documentElement.dataset.theme || null); return o(f); }; 0")  # (the 0: an expression ending in a function, Playwright calls it)
    d.emulate_media(color_scheme='dark')
    until(lambda: (lambda vt: 'light' in vt[0] and vt[1] is None and vt[2] == 'rgb(24, 23, 26)')(d.evaluate("[__olds, document.documentElement.dataset.theme || null, getComputedStyle(document.body).backgroundColor]")))
    vt = d.evaluate("[__olds, document.documentElement.dataset.theme || null, getComputedStyle(document.body).backgroundColor]")
    check('light' in vt[0] and vt[1] is None and vt[2] == 'rgb(24, 23, 26)', f'the system turning dark cross-fades from the light look {vt}')
    # the accent's buttons answer the pointer too: a shade deeper, a glow under them
    d.click('#btn-settings'); settle(d)
    ok_btn = d.locator('#settings menu .btn.primary')
    bg = lambda: ok_btn.evaluate("e => [getComputedStyle(e).backgroundColor, getComputedStyle(e).boxShadow]")
    d.mouse.move(5, 5); time.sleep(.3); before = bg()
    ok_btn.hover(); time.sleep(.4); after = bg()
    check(before[0] != after[0] and after[1] != 'none', f'a primary button hovered: deeper, with a glow ({before} → {after})')
    d.keyboard.press('Escape'); settle(d)
    check(not errors, f'no page errors {errors}')
    ctx.close()
done()
