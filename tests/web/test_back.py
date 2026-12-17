"""Back on a touch screen (57_back_on_a_phone.md), by the browser's own Back (an extension's chrome.tabs.goBack), which, as a phone's
button, passes over steps a page put in the history with no press of the person's; history.back() and Playwright's go_back don't. What's
open or held closes, the latest first, one at a time, and only then is the page left. On a phone's screen, and a tablet's. No tabcat
extension here, as on a phone. What a tap opens is looked at too."""
from common import *
import harness

BACK = pathlib.Path(tempfile.mkdtemp())
(BACK / 'manifest.json').write_text(json.dumps({'manifest_version': 3, 'name': 'Back', 'version': '1', 'permissions': ['tabs'], 'background': {'service_worker': 'sw.js'}}))
(BACK / 'sw.js').write_text('//')

serve(site='web')
with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(tempfile.mkdtemp(), headless=False, env=harness._ENV, executable_path=str(CHROMES[-1]) if CHROMES else None,
        has_touch=True, is_mobile=True, viewport={'width': 400, 'height': 820}, args=['--headless=new', f'--disable-extensions-except={BACK}', f'--load-extension={BACK}'])
    sw = ctx.service_workers[0] if ctx.service_workers else ctx.wait_for_event('serviceworker')
    ctx.route(lambda u: 'localhost' not in u and '127.0.0.1' not in u, lambda r: r.fulfill(status=200, content_type='text/html', body='<p>elsewhere'))
    for width, height in [(400, 820), (1180, 820)]:
        at = f'{width}×{height}: '
        d = ctx.new_page(); errors = []
        d.on('pageerror', lambda e: errors.append(str(e)))
        d.set_viewport_size({'width': width, 'height': height})
        cdp = ctx.new_cdp_session(d)

        def fresh():
            d.goto(page_url('before', other=True)); d.goto(URL); d.wait_for_selector('[data-ready]'); d.bring_to_front(); d.wait_for_timeout(1200)

        def middle(loc):
            b = loc.bounding_box(); return b['x'] + b['width'] / 2, b['y'] + b['height'] / 2

        def finger(kind, *at_):
            cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [{'x': at_[0], 'y': at_[1]}] if at_ else []})

        def tap(loc):
            d.touchscreen.tap(*middle(loc)); d.wait_for_timeout(600)

        def hold(loc):  # (a long press: its menu)
            finger('touchStart', *middle(loc)); d.wait_for_timeout(900); finger('touchEnd'); d.wait_for_timeout(500)

        def drag(loc, dy=60):  # (held, then moved: what was dragged stays picked)
            x, y = middle(loc)
            finger('touchStart', x, y); d.wait_for_timeout(430)
            for i in range(1, 11): finger('touchMove', x, y + dy * i / 10); d.wait_for_timeout(16)
            d.wait_for_timeout(250); finger('touchEnd'); d.wait_for_timeout(800)

        def back():
            sw.evaluate('async () => { const [t] = await chrome.tabs.query({ active: true, lastFocusedWindow: true }); await chrome.tabs.goBack(t.id) }')
            d.wait_for_timeout(1000)

        link = lambda n=0: d.locator('#board .item .link-row').nth(n)
        picked = lambda: d.locator('#board [data-pick][data-picked]').count()
        menu = lambda: d.locator('[role=menu][data-state=open]').count()
        dialog = lambda: d.locator('[role=dialog][data-state=open]').count()
        search = lambda: d.locator('[data-search=open]').count()
        here = lambda: d.url == URL
        def leaves(what):
            back(); check('before' in d.url, f'{at}{what}: with nothing left, Back leaves ({d.url})')

        fresh()
        leaves('nothing open')

        fresh(); tap(d.locator('.cat-tab').first)
        leaves('a category opened by a tap')
        fresh()
        if width < 768: tap(d.locator('#topbar .panel-toggle'))
        tap(d.locator('.ws-item').first)
        leaves('a workspace opened by a tap')

        # (a finger's tap does its one thing, once: what it opens on lifting isn't pressed by the click that comes after)
        fresh(); before = len(ctx.pages)
        tap(link()); d.wait_for_timeout(600)
        check(len(ctx.pages) == before + 1 and here() and picked() == 0 and menu() == 0, f'{at}a tap on a link opens it, once ({len(ctx.pages) - before}, {picked()}, {menu()})')
        for other in ctx.pages[before:]: other.close()
        d.bring_to_front(); d.wait_for_timeout(300)
        folder = d.locator('#board .folder-head').first
        rows = lambda: d.locator('#board .item .link-row').count()
        all_ = rows(); tap(folder); d.wait_for_timeout(500); shut = rows()
        tap(folder); d.wait_for_timeout(500)
        check(shut < all_ and rows() == all_ and here() and len(ctx.pages) == before, f'{at}a tap on a folder folds it, another unfolds it ({all_}, {shut}, {rows()})')

        fresh(); drag(link())
        check(picked() == 1, f'{at}a link dragged by a finger stays picked ({picked()})')
        back(); check(here() and picked() == 0, f'{at}Back lets go of it, the page still here ({picked()}, {d.url})')
        leaves('what was picked')

        fresh(); drag(link()); hold(link(2))
        check(menu() == 1 and picked() == 1, f'{at}a menu over what is picked ({menu()}, {picked()})')
        back(); check(here() and menu() == 0 and picked() == 1, f'{at}Back closes the menu only ({menu()}, {picked()}, {d.url})')
        back(); check(here() and picked() == 0, f'{at}then lets go of what is picked ({picked()}, {d.url})')
        leaves('the menu, then what was picked')

        fresh(); drag(link()); tap(d.locator('.search-dock'))
        check(search() == 1 and picked() == 1, f'{at}the search over what is picked ({search()}, {picked()})')
        back(); check(here() and search() == 0 and picked() == 1, f'{at}Back closes the search only ({search()}, {picked()}, {d.url})')
        back(); check(here() and picked() == 0, f'{at}then lets go of what is picked ({picked()}, {d.url})')
        leaves('the search, then what was picked')

        fresh(); tap(d.locator('.tc-group [aria-label="Add a link"]').first)
        check(dialog() == 1, f'{at}the editor open ({dialog()})')
        back(); check(here() and dialog() == 0, f'{at}Back closes it ({dialog()}, {d.url})')
        leaves('the editor')

        fresh(); hold(d.locator('#board .tc-group .group-head').first if d.locator('#board .tc-group .group-head').count() else d.locator('#board .tc-group').first)
        tap(d.locator('[role=menuitem]', has_text='Note'))
        writing = lambda: d.locator('.note-edit').count()
        check(writing() == 1, f'{at}a note being written ({writing()})')
        d.keyboard.type('kept')
        back(); check(here() and writing() == 0 and d.locator('.note', has_text='kept').count() == 1, f'{at}Back ends it, what was written kept ({writing()}, {d.url})')
        leaves('the note')

        if width < 768:
            drawer = lambda: d.locator('[data-drawer]').count()
            fresh(); drag(link()); tap(d.locator('#topbar .panel-toggle')); tap(d.locator('[data-drawer] #side-settings'))
            check(drawer() == 1 and d.locator('[role=dialog][data-state=open]:not(.drawer-box)').count() == 1, f'{at}settings over the drawer over what is picked')
            back(); check(here() and d.locator('[role=dialog][data-state=open]:not(.drawer-box)').count() == 0 and picked() == 1, f'{at}Back closes settings only ({drawer()}, {picked()}, {d.url})')
            if drawer(): back()
            check(here() and drawer() == 0 and picked() == 1, f'{at}then the drawer ({drawer()}, {picked()}, {d.url})')
            back(); check(here() and picked() == 0, f'{at}then lets go of what is picked ({picked()}, {d.url})')
            leaves('settings, the drawer, then what was picked')
        check(not errors, f'{at}no page errors {errors}')
        d.close()
    ctx.close()
shutil.rmtree(BACK, ignore_errors=True)
done()
