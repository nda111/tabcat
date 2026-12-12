"""Loading (33_loading_rule.md): before the dashboard is ready, corecat's look for "on its way": index.html's copy of .corecat-loading
from the first paint (role=status, no words, tabcat's logo in the circle, by --app-logo), taken over by the app's Loading, which fades
out as the dashboard comes: none left after. Shown at once; the circle gone at once as the dashboard comes, corecat fading it in (38; going to another page: test_sync, test_pages)."""
from common import *

serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    d = ctx.new_page()
    errors = []
    d.on('pageerror', lambda e: errors.append(str(e)))
    # (the app's scripts kept away: the page as it is before they come)
    d.route('**/*.js', lambda route: route.abort())
    d.route('**/*.ts*', lambda route: route.abort())
    d.goto(URL)
    d.wait_for_selector('.corecat-loading', state='attached', timeout=10000)
    d.wait_for_timeout(600)
    look = d.evaluate("""(() => { const l = document.querySelector('.corecat-loading'), r = l.getBoundingClientRect(), logo = l.querySelector('.corecat-loading-logo')
      return { role: l.getAttribute('role'), text: l.innerText.trim(), op: +getComputedStyle(l).opacity, w: r.width, h: r.height,
               mask: getComputedStyle(logo).maskImage || getComputedStyle(logo).webkitMaskImage, circle: !!l.querySelector('svg.corecat-circle') } })()""")
    check(look['role'] == 'status' and look['text'] == '' and look['circle'], f'before the script: the loading look, a status with no words ({look})')
    check(d.evaluate("getComputedStyle(document.querySelector('.corecat-loading')).animationName") == 'none',
          'there at once: no wait, no fade in')
    check(look['op'] > 0.9 and look['w'] > 600 and look['h'] > 400, f'shown after its moment, filling the page ({look})')
    check(look['mask'] == f'url("{URL}icons/logo.svg")', f"tabcat's logo in the circle, from the page's own address ({look['mask']})")
    check(d.evaluate("fetch('icons/logo.svg').then(r => r.ok && r.headers.get('content-type').includes('svg'))"), 'and there')
    d.unroute('**/*.js'); d.unroute('**/*.ts*'); errors.clear()
    d.reload()
    d.wait_for_selector('[data-ready]', timeout=15000)
    # (38_pages_automatic_correction.md) The circle went at once as the dashboard came; corecat's page script (lib/pages) is in
    came = d.evaluate("({ circles: document.querySelectorAll('.corecat-loading').length, pages: document.documentElement.dataset.corecatPages !== undefined })")
    check(came['circles'] == 0, f"the circle gone at once ({came['circles']} left)")
    check(came['pages'], "corecat's fades between pages there")
    check(d.locator('.corecat-arrive').count() == 0, 'no fade of its own (corecat-arrive) on top: it would fade twice')
    check(not errors, f'no page errors {errors}')
    ctx.close()
done()
