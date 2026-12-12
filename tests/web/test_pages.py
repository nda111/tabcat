"""The dashboard's other pages (D10, G): the built site has the privacy page, the 404, the welcome page, the app's manifest and icons (a dark
browser's tab icon too), and a link preview (og:image) that's there; each page loads without errors in English and Korean (?lang=, else the dashboard's language), its
language picked on the page; the 404 works at any address (its files from the site's root); on a phone, nothing wider than the screen.
(1.x's test_privacy.py, test_welcome.py, test_404.py)"""
import re, struct
import time
from common import *

SHOTS = pathlib.Path('/tmp/claude-1000/s/365343611059/scratchpad/pages')
SHOTS.mkdir(parents=True, exist_ok=True)
serve(site='web')
site = WEB_OUT


def shot(page, name):
    try: page.screenshot(path=str(SHOTS / name), timeout=8000)
    except Exception as e: print(f'(no screenshot {name}: {str(e).splitlines()[0]})')


def png_size(f):
    head = f.read_bytes()[:24]
    return struct.unpack('>II', head[16:24])


for name in ('index.html', 'privacy.html', '404.html', 'welcome.html', 'manifest.webmanifest', 'preview.png',
             'icons/icon32.png', 'icons/icon32-dark.png', 'icons/app-192.png', 'icons/app-512.png', 'icons/app-maskable-512.png', 'icons/logo.svg'):
    check((site / name).exists(), f'built: {name}')
check(png_size(site / 'icons/app-192.png') == (192, 192) and png_size(site / 'icons/app-512.png') == (512, 512)
      and png_size(site / 'icons/app-maskable-512.png') == (512, 512) and png_size(site / 'icons/icon32.png') == (32, 32) and png_size(site / 'icons/icon32-dark.png') == (32, 32), 'the icons their sizes')
index = (site / 'index.html').read_text()
meta = dict(re.findall(r'<meta (?:property|name)="([^"]+)" content="([^"]*)"', index))
image = meta.get('og:image', '')
check(image.startswith('https://tabcat.ghyeok.com/') and (site / image.removeprefix('https://tabcat.ghyeok.com/')).exists(), f'og:image, in full, a file that is there ({image})')
check(png_size(site / 'preview.png') == (int(meta.get('og:image:width', 0)), int(meta.get('og:image:height', 0))) == (1200, 630), 'og:image its size, as said')
check(meta.get('og:title') == 'tabcat' and meta.get('og:url') == 'https://tabcat.ghyeok.com/' and meta.get('twitter:card') == 'summary_large_image' and meta.get('og:description'),
      'og:title, og:url, og:description, twitter:card')
check('rel="manifest"' in index and 'rel="apple-touch-icon"' in index, 'the manifest and the touch icon linked')
for name in ('index.html', 'privacy.html', '404.html', 'welcome.html'):
    html = (site / name).read_text()
    check(re.search(r'<link rel="icon" href="[^"]*icons/icon32\.png">', html) and re.search(r'<link rel="icon" href="[^"]*icons/icon32-dark\.png" media="\(prefers-color-scheme: dark\)">', html),
          f'{name}: the tab icon, and its own for a dark browser')

with sync_playwright() as p:
    ctx, _, _ = launch(p, dashboard=False, extension=False)
    d = ctx.new_page()
    errors, failed_files = [], []
    d.on('pageerror', lambda e: errors.append(str(e)))
    d.on('response', lambda r: r.status >= 400 and not r.url.rstrip('/').endswith(('/no/such/page', 'favicon.ico')) and failed_files.append(r.url))
    d.set_viewport_size({'width': 1100, 'height': 800})

    def visit(path, ready):
        d.goto(URL + path)
        d.wait_for_selector(ready, timeout=15000)
        d.wait_for_timeout(500)

    for lang, title, h in (('en', 'Privacy Policy', 'Summary'), ('ko', '개인정보처리방침', '요약')):
        visit(f'privacy.html?lang={lang}', '.doc-card h1')
        check(d.inner_text('.doc-card h1') == title and h in d.inner_text('.doc-summary') and d.evaluate('document.documentElement.lang') == lang, f'privacy, {lang}')
        check(d.locator('.doc-card h2').count() >= 8 and 'IndexedDB' in d.inner_text('.doc-card') and 'hubcat.ghyeok.com' in d.inner_text('.doc-card'),
              f'its sections: the browser, the hub ({lang})')
        if lang == 'en':
            shot(d, 'privacy.png')
    for lang, hello in (('en', 'tabcat is ready'), ('ko', 'tabcat이 준비됐어요')):
        visit(f'welcome.html?lang={lang}', '.welcome-hero h1')
        check(d.inner_text('.welcome-hero h1') == hello and d.locator('.way').count() == 3, f'welcome, {lang}')
        check('Ctrl+Shift+X' in d.inner_text('.welcome-hero') and d.locator('.way a[href="./"]').count() == 1
              and d.locator('.way a[href="https://hubcat.ghyeok.com/"]').count() == 1, f'its shortcut, the dashboard, the server through the hub ({lang})')
        if lang == 'en':
            shot(d, 'welcome.png')
    for lang, text in (('en', "There's nothing here."), ('ko', '여기엔 아무것도 없어요.')):
        visit(f'404.html?lang={lang}', '.nf-card h1')
        check(d.inner_text('.nf-card h1') == text and d.inner_text('.nf-code') == '404', f'404, {lang}')
    shot(d, '404.png')

    # the language of the dashboard (its doc's look), without ?lang
    d.evaluate("""new Promise((ok) => { const r = indexedDB.open('tabcat', 1); r.onupgradeneeded = () => r.result.createObjectStore('kv');
        r.onsuccess = () => { const tx = r.result.transaction('kv', 'readwrite'); tx.objectStore('kv').put({ look: { language: 'ko', theme: 'dark' } }, 'doc'); tx.oncomplete = () => { r.result.close(); ok() } } })""")
    visit('privacy.html', '.doc-card h1')
    check(d.inner_text('.doc-card h1') == '개인정보처리방침' and d.evaluate('document.documentElement.dataset.theme') == 'dark', "no ?lang: the dashboard's language and theme")
    shot(d, 'privacy-ko-dark.png')
    d.evaluate("new Promise((ok) => { const r = indexedDB.deleteDatabase('tabcat'); r.onsuccess = r.onerror = () => ok() })")

    # the language picked on the page
    visit('privacy.html?lang=en', '.doc-card h1')
    d.click('[aria-label="Language"]')
    d.click('[role="menuitemradio"]:has-text("한국어"), [role="option"]:has-text("한국어"), [role="menuitem"]:has-text("한국어")')
    check(until(lambda: d.inner_text('.doc-card h1') == '개인정보처리방침'), 'another language picked: the page in it')
    check('lang=ko' in d.url, f'and the address says so ({d.url})')

    # the 404 at any address (GitHub Pages serves it there): its files from the site's root, the way back to it
    d.route('**/no/such/page', lambda r: r.fulfill(status=404, content_type='text/html', body=(site / '404.html').read_text()))
    visit('no/such/page', '.nf-card h1')
    check(d.inner_text('.nf-card h1') == "There's nothing here.", 'the 404 at /no/such/page: shown')
    home = d.evaluate("document.querySelector('.nf-card a').href")
    check(home == URL, f'its way back: the dashboard ({home})')
    logo = d.evaluate("getComputedStyle(document.querySelector('.nf-brand .logo')).maskImage")
    check('/icons/logo.svg' in logo, f'its logo ({logo})')

    # a phone: the pages fit
    d.set_viewport_size({'width': 390, 'height': 844})
    for path, ready in (('privacy.html?lang=ko', '.doc-card h1'), ('welcome.html?lang=en', '.welcome-hero h1'), ('404.html', '.nf-card h1')):
        visit(path, ready)
        wide = d.evaluate('Math.max(...[...document.querySelectorAll("body *")].map(e => e.getBoundingClientRect().right))')
        check(wide <= 391, f'a phone: {path.split("?")[0]} fits ({wide:.0f}px)')
    shot(d, 'welcome-phone.png')
    # (38_pages_automatic_correction.md: corecat's, by itself) A plain click on a link to another page in this tab: the circle over the page as it goes; a
    # Ctrl-click (a new tab) or a link opening a new tab: none
    d.set_viewport_size({'width': 1280, 'height': 800})
    d.goto(URL + 'privacy.html')
    d.wait_for_selector('.doc-brand')
    d.evaluate("addEventListener('pagehide', () => localStorage.leftWith = String(!!document.querySelector('.corecat-loading-leaving')))")
    ctx.route('https://github.com/**', lambda route: route.fulfill(status=200, content_type='text/html', body='<p>elsewhere</p>'))
    with ctx.expect_page() as other: d.click('a[href*=github]')
    other.value.close()
    check(d.locator('.corecat-loading-leaving').count() == 0, 'a link to a new tab: no circle')
    d.route(URL, lambda route: (time.sleep(.6), route.continue_()))  # (the dashboard a moment coming: past the browser's own fade's 150ms)
    d.click('.doc-brand')
    d.wait_for_url(lambda u: 'privacy' not in u, timeout=10000)
    check(d.evaluate("localStorage.leftWith") == 'true', 'the brand link to the dashboard: the circle as it went')
    # (corecat's lib/pages: the browser's fade between pages aborted (the next page slow, or the page in a background tab) is left an
    # uncaught error; corecat .claude/tasks/27_pages_aborted_fade.md. Not counted until corecat catches it)
    errors[:] = [e for e in errors if 'Transition was aborted' not in e]
    check(not errors, f'no errors ({errors[:3]})')
    check(not failed_files, f'no files missing ({failed_files[:3]})')
    ctx.close()
done()
