"""A server's own site (13_v2_own_site.md; corecat's 18_own_site.md): the server serves the hub and the dashboard at addresses of its own
(tests/web/server.py, Server(own_site=True): hub.own.localhost and tabcat.own.localhost at its port). The dashboard there finds its hub
from /_corecat/site.json, connects and syncs. The extension (the test build, whose own dashboard is localhost) can't be reached there
straight: the card offers allowing it ('needs-allow'); its allow page (the browser's prompt: the test build has that site's permission
already, as corecat's tests do) → the page loads again, the connection script in it, the open tabs panel working through it; the
toolbar's Open dashboard opens that site now; taken back from the popup: the script and the dashboard address gone, the card again."""
from server import *

srv = Server(own_site=True)
serve(site='web')
srv.start()
boss = srv.user('boss')
POPUP = f'chrome-extension://{EXT_ID}/popup.html'
SITES = "chrome.storage.local.get(['corecat:sites', 'tabcat:dashboard'])"
FAMILY_HELLO = """new Promise((done) => {
    addEventListener('message', (e) => { if (e.data?.corecat === 'family-answer' && e.data.id === 'x') done(e.data.answer) })
    postMessage({ corecat: 'family-ask', app: 'tabcat', id: 'x', message: { type: 'hello' } }, location.origin)
    setTimeout(() => done('no answer'), 3000) })"""


def own_dashboard(ctx):
    d = ctx.new_page()
    d.set_viewport_size({'width': 1300, 'height': 800})
    d.errors = []
    d.on('pageerror', lambda e: d.errors.append(str(e)))
    d.goto(OWN_TABCAT + '/')
    d.wait_for_selector('[data-ready]', timeout=20000)
    return d


def shot(page, name):
    try: page.screenshot(path=str(SHOTS / name), timeout=8000)
    except Exception as e: print(f'(no screenshot {name}: {str(e).splitlines()[0]})')


def at(pg):
    """A page's address, as it has it (Playwright's page.url can stay about:blank a while for a tab the extension opened)"""
    try:
        return pg.evaluate('location.href') if pg.url == 'about:blank' else pg.url
    except Exception:
        return ''


def dash_tabs(sw, at):
    return sw.evaluate("(u) => chrome.tabs.query({}).then((ts) => ts.filter((t) => (t.url || t.pendingUrl || '').startsWith(u)).map((t) => t.id))", at)


try:
    with sync_playwright() as p:
        ctx, sw, _ = launch(p, dashboard=False)
        d = own_dashboard(ctx)
        site = d.evaluate("fetch('/_corecat/site.json').then((r) => r.json())")
        check(site.get('hub') == OWN_HUB and site.get('apps', {}).get('tabcat') == OWN_TABCAT and site.get('server') == SRV, f'the dashboard served by the server, its site.json ({site})')
        check(until(lambda: d.locator('#btn-account').count() == 1, 15), "its hub found from site.json (the server's own, not 'tabcat:hub'): the account button")
        check(d.locator('#tabs-panel').count() == 0 and not d.evaluate("document.documentElement.hasAttribute('data-tabcat-relay')"), 'the extension not reached here: no open tabs panel, no connection script')

        # ---------- connect and sync, through the site's own hub ----------
        connect(d, None, 'boss', hub=OWN_HUB, back=OWN_TABCAT)
        check(until(lambda: sync_status(d) == 'synced', 20), f'connected through the own site\'s hub: synced ({sync_status(d)})')
        d.click('[aria-label="New workspace"]')
        mine = until(lambda: (lambda n: len(n) >= 2 and n)([w['name'] for w in doc(d)['workspaces']]), 5)
        check(until(lambda: names(server_doc(boss)) == mine, 15), f"a change here reaches the server ({mine}, {names(server_doc(boss))})")

        # ---------- the extension: installed, not allowed here ----------
        card = d.locator('#no-ext[data-offer="needs-allow"]')
        check(until(lambda: card.is_visible(), 8), "installed but not allowed at this site: the card offers allowing it (where the no-extension card is)")
        check('Allow tabcat on this site' in card.inner_text(), f'its words ({card.inner_text()[:80]!r})')
        d.wait_for_timeout(400); shot(d, 'needs-allow.png')
        with ctx.expect_page() as got:
            card.locator('#no-ext-allow').click()
        a = got.value
        a.wait_for_selector('#allow-go')
        check(a.url.startswith(f'chrome-extension://{EXT_ID}/allow.html?') and a.inner_text('#allow-site') == OWN_TABCAT, f"the extension's allow window, for this site ({a.url}, {a.inner_text('#allow-site')})")
        a.set_viewport_size({'width': 460, 'height': 560}); shot(a, 'allow.png')
        a.click('#allow-go')
        check(until(lambda: a.get_attribute('#allow-result', 'data-ok') == 'true', 10), f"allowed ({a.inner_text('#allow-result')})")
        kept = sw.evaluate(SITES)
        check(kept.get('corecat:sites') == [OWN_TABCAT] and kept.get('tabcat:dashboard') == OWN_TABCAT + '/', f'kept: the site, and it is the dashboard now ({kept})')
        scripts = sw.evaluate('chrome.scripting.getRegisteredContentScripts()')
        check(len(scripts) == 1 and scripts[0]['js'] == ['content-scripts/tabcat-bridge.js'] and scripts[0]['matches'] == ['http://tabcat.own.localhost/*'], f'the connection script registered for it ({scripts})')
        a.click('#allow-close')

        # ---------- the page loaded again: the extension through the connection script ----------
        d.wait_for_selector('#tabs-panel', timeout=15000)
        check(d.evaluate("document.documentElement.hasAttribute('data-tabcat-relay')"), 'the page loaded again, the connection script in it')
        check(until(lambda: d.locator('#no-ext').count() == 0, 5), 'no card now')
        sw.evaluate(f"chrome.windows.create({{url: ['{page_url('own1')}', '{page_url('own2')}'], focused: false}})")
        row = lambda x: f'#windows .tab-row[data-url$="?{x}"]'
        check(until(lambda: d.locator(row('own2')).count() == 1, 10), 'the open tabs panel lists the tabs, through the relay')
        sw.evaluate("chrome.tabs.query({}).then((ts) => chrome.tabs.remove(ts.find((t) => (t.url || t.pendingUrl).endsWith('?own1')).id))")
        check(until(lambda: d.locator(row('own1')).count() == 0 and d.locator(row('own2')).count() == 1), "and it's told what changes (a tab closed: gone)")
        hello = d.evaluate(FAMILY_HELLO)
        check(isinstance(hello, dict) and hello.get('app') == 'tabcat', f"family protocol 1's one-shot messages too (corecat's runBridge) ({hello})")
        other = ctx.new_page(); other.goto(f'{OWN_HUB}/connect/')
        check(not other.evaluate("document.documentElement.hasAttribute('data-tabcat-relay')"), 'another site of the server (the hub): no connection script')
        other.close()

        # ---------- the toolbar's Open dashboard: the own site's ----------
        d.close()
        until(lambda: not dash_tabs(sw, OWN_TABCAT), 5)
        pop = ctx.new_page(); pop.goto(POPUP)
        pop.wait_for_selector('#sites')
        shot(pop, 'popup-sites.png')
        check(pop.locator(f'#sites .site[data-site="{OWN_TABCAT}"]').count() == 1 and 'tabcat.own.localhost' in pop.inner_text('#dash-at'), f"the popup lists the site allowed, and where the dashboard opens ({pop.inner_text('#sites')!r})")
        pop.click('#open')
        check(until(lambda: len(dash_tabs(sw, OWN_TABCAT + '/')) == 1, 10), f'Open dashboard: the own site\'s ({sw.evaluate("chrome.tabs.query({}).then(ts => ts.map(t => t.url || t.pendingUrl))")})')
        d = until(lambda: next((pg for pg in ctx.pages if not pg.is_closed() and at(pg).startswith(OWN_TABCAT)), None), 10)
        d.errors = []
        d.on('pageerror', lambda e: d.errors.append(str(e)))
        d.wait_for_selector('#tabs-panel', timeout=15000)
        check(True, 'and it has the extension there')

        # ---------- taken back ----------
        pop = ctx.new_page(); pop.goto(POPUP)
        pop.wait_for_selector('#sites')
        pop.click(f'#sites .site[data-site="{OWN_TABCAT}"] .take-back')
        check(until(lambda: sw.evaluate(SITES) == {'corecat:sites': []}, 5), f"taken back: not kept, the dashboard address the default again ({sw.evaluate(SITES)})")
        check(until(lambda: sw.evaluate('chrome.scripting.getRegisteredContentScripts()') == [], 5), 'the connection script no longer registered')
        check(until(lambda: pop.locator('#sites').count() == 0, 5), 'the popup lists none')
        d.reload(); d.wait_for_selector('[data-ready]')
        check(not d.evaluate("document.documentElement.hasAttribute('data-tabcat-relay')") and d.locator('#tabs-panel').count() == 0, 'the page loaded again: no connection script, no open tabs panel')
        check(until(lambda: d.locator('#no-ext[data-offer="needs-allow"]').is_visible(), 8), 'the card offers allowing it again')
        pop.click('#open')
        check(until(lambda: sw.evaluate("(u) => chrome.tabs.query({}).then((ts) => ts.filter((t) => (t.url || t.pendingUrl) === u).length)", URL) == 1, 10), f'Open dashboard: the default one again ({URL})')
        check(not d.errors, f'no page errors ({d.errors[:3]})')
        ctx.close()
finally:
    srv.stop()
done()
