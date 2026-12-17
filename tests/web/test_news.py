"""What's new (corecat 1.7.0's bulb; news.ts): a row right under Install the app, before Help. A first visit: not lit. Someone who used
tabcat before (its data here) and hasn't seen this news: lit, and out once opened, for good. Its window: 2.1.0's five pages, each with its
picture (800×500, there) or a large icon, ‹ › and the arrows, then Earlier (2.0.5 to 2.0.0) and the releases' link; in Korean; folded,
the bulb alone; a phone."""
from common import *

WS21 = [W('W21', [C('C21', [G('G21', [L('l21')])])])]
at = lambda d: d.locator('[data-slot=dialog-content][data-page]').get_attribute('data-page')  # (the page shown: every page is in it, only one in sight)
PAGES = ['Every save reaches your server', 'Exports in dbcat', 'Your board, at once', 'Days left in the Trash', 'Drop on + for a category']
order = lambda d: d.evaluate("[...document.querySelectorAll('#side-install, #side-news, #btn-help')].map((e) => e.id)")
lit = lambda d: d.locator('#side-news').get_attribute('data-news-lit') is not None
title = lambda d: d.locator('[role=dialog] h3, [role=dialog] [data-news-title]').first.inner_text() if d.locator('[role=dialog] [data-news-title]').count() else d.locator('[role=dialog]').inner_text()

serve(site='web')
with sync_playwright() as p:
    ctx, _, _ = launch(p, dashboard=False, extension=False)
    d = ctx.new_page(); d.errors = []; d.on('pageerror', lambda e: d.errors.append(str(e))); d.set_viewport_size({'width': 1400, 'height': 900})
    d.goto(URL); d.wait_for_selector('[data-ready]')
    check(until(lambda: d.locator('#side-news').is_visible()), "What's new in the sidebar")
    got = order(d); check(got[-2:] == ['side-news', 'btn-help'] and (got[0] in ('side-install', 'side-news')), f'under Install the app, before Help ({got})')
    d.wait_for_timeout(3000); check(not lit(d), 'a first visit: not lit')
    # (the tour's offer, a toast above everything, gives way to the window opened by hand, and comes back as it closes)
    offer = d.locator('[data-sonner-toast]:has-text("Take a quick tour")'); op = lambda: float(offer.evaluate('(e) => getComputedStyle(e).opacity'))
    check(until(lambda: offer.count() == 1 and op() > .9, 5), 'a first visit: the tour offered')
    d.click('#side-news'); until(lambda: d.locator('[data-slot=dialog-content]').is_visible())
    check(until(lambda: op() < .05, 3), "What's new opened by hand: the offer gives way")
    d.keyboard.press('Escape'); check(until(lambda: d.locator('[data-slot=dialog-content]').count() == 0 and op() > .9, 4), 'closed: the offer is back')
    d.evaluate("Object.keys(localStorage).filter((k) => /news/i.test(k)).forEach((k) => localStorage.removeItem(k))")  # (that opening forgotten)
    ctx2, _, _ = launch(p, dashboard=False, extension=False); f = ctx2.new_page(); f.set_viewport_size({'width': 1400, 'height': 900}); f.goto(URL); f.wait_for_selector('[data-ready]')
    f.wait_for_timeout(3000); first = lit(f); f.reload(); f.wait_for_selector('[data-ready]'); f.wait_for_timeout(1500)
    check(not first and not lit(f), f'a fresh profile: out, and after a reload ({first}, {lit(f)})'); ctx2.close()
    # a browser that had tabcat 2.1 (its data, written before this page runs: no news record): lit at its first look
    ctx2, _, _ = launch(p, dashboard=False, extension=False); f = ctx2.new_page(); f.set_viewport_size({'width': 1400, 'height': 900})
    f.goto(URL + 'manifest.webmanifest'); f.evaluate("""(doc) => new Promise((ok) => { const r = indexedDB.open('tabcat', 1); r.onupgradeneeded = () => r.result.createObjectStore('kv')
      r.onsuccess = () => { const t = r.result.transaction('kv', 'readwrite'); t.objectStore('kv').put(doc, 'doc'); t.oncomplete = () => { r.result.close(); ok() } } })""", {'workspaces': WS21, 'trash': [], 'look': {}})
    f.goto(URL); f.wait_for_selector('[data-ready]')
    check(until(lambda: lit(f), 5) and f.locator('.tc-group[data-id="G21"]').count() == 1, 'a browser with 2.1\'s data, no news record: lit (its board there)'); ctx2.close()
    # used before (tabcat's data here), this news not seen: lit
    d.evaluate("Object.keys(localStorage).filter((k) => /news/i.test(k)).forEach((k) => localStorage.removeItem(k))"); d.reload(); d.wait_for_selector('[data-ready]')
    check(until(lambda: lit(d), 5), 'used before, this news not seen: lit')
    d.click('#side-news')
    dlg = d.locator('[data-slot=dialog-content]')
    check(until(lambda: dlg.is_visible()) and not lit(d), 'opened: its window, and out')
    seen = []
    for i, name in enumerate(PAGES):
        until(lambda: at(d) == str(i), 4); page = dlg.locator('.corecat-news-page').nth(i); seen.append(at(d) == str(i) and name in page.inner_text())
        pic = page.locator('img, video')
        if i < 4:
            size = until(lambda: pic.count() and pic.first.evaluate("(e) => e.tagName === 'IMG' ? (e.complete && e.naturalWidth ? [e.naturalWidth, e.naturalHeight] : null) : [e.videoWidth, e.videoHeight]"), 5)
            check(size == [800, 500], f'page {i + 1}, {name}: its picture, 800×500 ({size})')
        else:
            check(page.locator('svg.lucide-folder-plus').count() >= 1, f'page {i + 1}, {name}: a large icon')
        d.keyboard.press('ArrowRight'); d.wait_for_timeout(500)
    check(all(seen), f'2.1.0: five pages, one a feature ({seen})')
    text = until(lambda: (lambda t: 'Earlier' in t and t)(dlg.inner_text()), 4)
    check(text and all(v in text for v in ('2.0.5', '2.0.4', '2.0.3', '2.0.2', '2.0.1', '2.0.0')) and 'Without the extension' in text, 'then Earlier: 2.0.5 to 2.0.0')
    link = dlg.locator('a[href="https://github.com/nda111/tabcat/releases"]')
    check(link.count() == 1, "and every release's link")
    d.keyboard.press('Escape'); until(lambda: not dlg.count())
    # (corecat 1.7.0-dev.5) the wheel turns its pages too: a notch a page
    d.click('#side-news'); until(lambda: at(d) == '0', 4); d.wait_for_timeout(500)
    b = dlg.bounding_box(); d.mouse.move(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2); d.mouse.wheel(0, 100)
    check(until(lambda: at(d) == '1', 3), f'the wheel: a notch, the next page ({at(d)})')
    d.wait_for_timeout(700); d.mouse.wheel(0, -100); check(until(lambda: at(d) == '0', 3), f'and back ({at(d)})')
    d.keyboard.press('Escape'); until(lambda: not dlg.count())
    d.reload(); d.wait_for_selector('[data-ready]'); d.wait_for_timeout(800)
    check(not lit(d), 'opened once: out for good')
    # Korean
    d.evaluate("""new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const s = r.result.transaction('kv', 'readwrite').objectStore('kv'); const q = s.get('doc'); q.onsuccess = () => { q.result.look = { ...q.result.look, language: 'ko' }; s.put(q.result, 'doc').onsuccess = ok } } })""")
    d.reload(); d.wait_for_selector('[data-ready]')
    check(until(lambda: '새 소식' in d.inner_text('#side-news')), 'in Korean: 새 소식')
    d.click('#side-news'); check(until(lambda: '저장한 건 모두 서버로' in dlg.inner_text()), 'its first page in Korean')
    d.keyboard.press('Escape'); until(lambda: not dlg.count())
    # folded: the bulb alone
    d.click('.panel-toggle'); d.wait_for_timeout(700)
    box = d.locator('#side-news').bounding_box()
    check(box and box['width'] < 70 and d.locator('#side-news .corecat-bulb').is_visible(), f'folded: the bulb alone ({box})')
    # a phone
    d.set_viewport_size({'width': 390, 'height': 844}); d.reload(); d.wait_for_selector('[data-ready]')
    d.click('[aria-label=메뉴], [aria-label=Menu]'); until(lambda: d.locator('[data-drawer] #side-news').is_visible())
    d.click('[data-drawer] #side-news'); box = until(lambda: dlg.is_visible() and dlg.bounding_box())
    check(box and box['x'] >= 0 and box['x'] + box['width'] <= 390, f'a phone: its window fits ({box})')
    check(not d.errors, f'no page errors {d.errors}')
done()
