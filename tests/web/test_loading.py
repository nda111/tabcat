"""Loading (33_loading_rule.md): before the dashboard is ready, corecat's look for "on its way": index.html's copy of .corecat-loading
from the first paint (role=status, no words, tabcat's logo in the circle, by --app-logo), taken over by the app's Loading, which fades
out as the dashboard comes: none left after. Since corecat 1.2.3 its first style is corecat's own (corecatUi() puts it first in the
head; tabcat's copy is gone): in the middle of the screen, fading in from the first drawing with no wait, and fading out as the dashboard
comes, quickly (38; going to another page: test_sync, test_pages)."""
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
    anim = d.evaluate("(() => { const s = getComputedStyle(document.querySelector('.corecat-loading')); return [s.animationName, s.animationDelay, s.animationDuration] })()")
    check(anim[0] == 'corecat-first-in' and anim[1] == '0s' and float(anim[2].rstrip('s')) <= .3, f'corecat fades it in from the first drawing, no wait ({anim})')
    mid = d.evaluate("(() => { const r = document.querySelector('.corecat-loading-mark').getBoundingClientRect(); return [r.x + r.width / 2 - innerWidth / 2, r.y + r.height / 2 - innerHeight / 2] })()")
    check(abs(mid[0]) < 2 and abs(mid[1]) < 2, f'in the middle of the screen ({mid})')
    check(d.locator('head style[data-corecat=first]').count() == 1, "corecat's first style, in the head")
    check(look['op'] > 0.9 and look['w'] > 600 and look['h'] > 400, f'shown after its moment, filling the page ({look})')
    check(look['mask'] == f'url("{URL}icons/logo.svg")', f"tabcat's logo in the circle, from the page's own address ({look['mask']})")
    check(d.evaluate("fetch('icons/logo.svg').then(r => r.ok && r.headers.get('content-type').includes('svg'))"), 'and there')
    d.unroute('**/*.js'); d.unroute('**/*.ts*'); errors.clear()
    d.reload()
    d.wait_for_selector('[data-ready]', timeout=15000)
    # (38_pages_automatic_correction.md) The circle fades out as the dashboard comes (corecat 1.2.3: under 0.4s in all); corecat's page
    # script (lib/pages) is in
    check(until(lambda: d.locator('.corecat-loading').count() == 0, 1), f"the circle gone soon after ({d.locator('.corecat-loading').count()} left)")
    came = d.evaluate("({ pages: document.documentElement.dataset.corecatPages !== undefined })")
    check(came['pages'], "corecat's fades between pages there")
    check(d.locator('.corecat-arrive').count() == 0, 'no fade of its own (corecat-arrive) on top: it would fade twice')
    check(not errors, f'no page errors {errors}')
    ctx.close()
done()
