"""Without the extension (D10, 05_v2_bridge.md section 6): the board works on its own, the open tabs panel isn't there, and on a
computer's Chrome a small card offers the extension (the Chrome Web Store's tabcat), until put away (remembered); at a phone's size,
none. (1.x's #no-ext screen, now a card over the board rather than a page of its own)"""
from common import *

SHOTS = pathlib.Path('/tmp/claude-1000/s/365343611059/scratchpad/pages')
SHOTS.mkdir(parents=True, exist_ok=True)
STORE = 'https://chromewebstore.google.com/detail/tabcat/ojkddimicblompbmfelkfocpgmeflaib'


def shot(page, name):
    try: page.screenshot(path=str(SHOTS / name), timeout=8000)
    except Exception as e: print(f'(no screenshot {name}: {str(e).splitlines()[0]})')


serve(site='web')
with sync_playwright() as p:
    ctx, _, _ = launch(p, dashboard=False, extension=False)
    d = dashboard(ctx, None, [])
    check(d.locator('.ws-item:not(.ws-trash)').count() >= 1 and d.locator('#board').count() == 1, 'no extension: the board, with the starter workspace')
    d.click('[aria-label="New workspace"]')
    check(until(lambda: d.locator('.ws-item:not(.ws-trash)').count() >= 2), 'and it works: a workspace added')
    check(d.locator('#tabs-panel').count() == 0, 'no open tabs panel')
    card = d.locator('#no-ext')
    check(until(lambda: card.is_visible(), 5), 'a computer: the card offering the extension')
    check(card.locator(f'a[href="{STORE}"]').count() == 1, "its link: tabcat in the Chrome Web Store")
    # (where it settles: it springs in, a little past its place first)
    def settled():
        a = card.bounding_box(); d.wait_for_timeout(120); b = card.bounding_box()
        return b if a == b else None
    box = until(settled, 5)
    check(box and box['x'] + box['width'] <= 1300 - 8 and box['y'] + box['height'] <= 800 - 8 and box['x'] > 1300 / 2, f'at the bottom-right corner ({box})')
    shot(d, 'no-extension.png')
    d.click('#no-ext >> text=Not now')
    check(until(lambda: card.count() == 0), 'put away')
    d.reload(); d.wait_for_selector('[data-ready]')
    d.wait_for_timeout(2500)
    check(card.count() == 0, 'and not offered again (remembered)')

    # Korean
    d.evaluate("localStorage.removeItem('tabcat:noExtension')")
    d.reload(); d.wait_for_selector('[data-ready]')
    d.evaluate("""new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const tx = r.result.transaction('kv', 'readwrite'), s = tx.objectStore('kv');
        const q = s.get('doc'); q.onsuccess = () => { const doc = q.result; doc.look = { ...doc.look, language: 'ko' }; s.put(doc, 'doc') }; tx.oncomplete = () => ok() } })""")
    d.reload(); d.wait_for_selector('[data-ready]')
    check(until(lambda: card.is_visible() and '확장 프로그램' in card.inner_text(), 5), 'in Korean')

    # a phone: none
    d.evaluate("localStorage.removeItem('tabcat:noExtension')")
    d.set_viewport_size({'width': 390, 'height': 844})
    d.reload(); d.wait_for_selector('[data-ready]')
    d.wait_for_timeout(2500)
    check(card.count() == 0, "a phone's size: no card")
    check(d.locator('#tabs-panel').count() == 0 and d.locator('#board').count() == 1, 'the board, no tabs panel')
    check(not d.errors, f'no errors ({d.errors[:3]})')
    ctx.close()
done()
