"""The dashboard as an app (D10, 04_v2_decisions.md section 3): the manifest keeps 1.x's start_url, scope and id (so an app installed from
1.x opens 2.0), with its icons there; Chrome's offer to install (beforeinstallprompt) shows "Install app" in the sidebar, which asks
Chrome; Settings hides it from there (remembered); installed, it goes. On a phone, in the sidebar's panel too. (1.x's test_install.py)"""
import json
from common import *

serve(site='web')
# (1.x's, as deployed: the pages branch at 70b24df, the dashboard 1.x last was)
old = json.loads(subprocess.run(['git', 'show', '70b24df:manifest.webmanifest'], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
new = json.loads((WEB_OUT / 'manifest.webmanifest').read_text())
for k in ('id', 'start_url', 'scope'):
    check(new.get(k) == old.get(k), f'manifest {k}: as 1.x ({new.get(k)!r})')
check(new.get('display') == 'standalone' and new.get('name') == 'tabcat', 'its name, in a window of its own')
icons = {i['src']: i for i in new['icons']}
check(all((WEB_OUT / src).exists() for src in icons), f'its icons there ({list(icons)})')
check(any(i.get('purpose') == 'maskable' for i in icons.values()) and {'192x192', '512x512'} <= {i['sizes'] for i in icons.values()}, '192, 512 and a maskable one')

# (Chromium's own offers counted and kept from the page: the manifest is good enough to install; the test's offers, made below, go through)
KEEP_REAL = """window.realOffers = 0; addEventListener('beforeinstallprompt', (e) => { if (!e.fake) { window.realOffers++; e.preventDefault(); e.stopImmediatePropagation() } }, true)"""
OFFER = """(() => { const e = new Event('beforeinstallprompt', { cancelable: true }); e.fake = true; window.prompted = 0;
  e.prompt = async () => { window.prompted++; return { outcome: 'dismissed' } }; e.userChoice = Promise.resolve({ outcome: 'dismissed' }); dispatchEvent(e) })()"""
with sync_playwright() as p:
    ctx, _, _ = launch(p, dashboard=False, extension=False)
    ctx.add_init_script(KEEP_REAL)
    d = dashboard(ctx, None, [])
    button = d.locator('#side-install')
    check(until(lambda: d.evaluate('window.realOffers') > 0, 10), "Chromium offers to install it (the manifest and icons will do)")
    check(button.count() == 0, 'no offer (Chromium\'s kept from it): no button')
    d.evaluate(OFFER)
    check(until(lambda: button.is_visible()), 'Chrome offers: "Install the app" in the sidebar\'s foot')
    check(button.inner_text().strip() == 'Install the app', f'its words, every app\'s ({button.inner_text()!r})')
    check(d.evaluate("localStorage.getItem('tabcat:installable')") == '1', 'the offer remembered')
    button.click()
    check(until(lambda: d.evaluate('window.prompted') == 1), "pressed: Chrome's question")
    d.reload(); d.wait_for_selector('[data-ready]')
    check(until(lambda: button.is_visible(), 2), 'opened again: there from the start (an offer made before)')
    # (hidden from the sidebar in Settings: every app's foot has no × of its own)
    d.click('#side-settings'); d.wait_for_selector('#install-row')
    d.click('#install-row label.check'); d.keyboard.press('Escape')
    check(until(lambda: button.count() == 0), 'Settings: not shown in the sidebar')
    check(d.evaluate("localStorage.getItem('tabcat:installHidden')") == '1', 'remembered')
    d.evaluate(OFFER)
    d.wait_for_timeout(500)
    check(button.count() == 0, 'offered again: still hidden')

    # a phone: in the sidebar's panel
    d.evaluate("localStorage.removeItem('tabcat:installHidden')")
    d.set_viewport_size({'width': 390, 'height': 844})
    d.reload(); d.wait_for_selector('[data-ready]')
    d.evaluate(OFFER)
    d.click('[aria-label="Menu"]')
    check(until(lambda: d.locator('[data-drawer] #side-install').is_visible()), 'a phone: in the panel that slides in')
    d.evaluate("dispatchEvent(new Event('appinstalled'))")
    check(until(lambda: d.locator('#side-install').count() == 0), 'installed: gone')
    check(until(lambda: d.locator('[data-sonner-toast]').count() >= 1), 'and a toast says so')
    check(d.evaluate("localStorage.getItem('tabcat:installable')") is None, 'the offer forgotten')
    check(not d.errors, f'no errors ({d.errors[:3]})')
    ctx.close()
done()
