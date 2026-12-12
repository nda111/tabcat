"""The account's other browsers' tabs (D9; 05_v2_bridge.md section 3): one browser's open tabs (from its extension, sent by its dashboard
while connected) appear at the end of another's open tabs panel, a part for the browser, shut until opened; new tabs there follow, told on
the bus. A tab of it clicked opens here. The browser named (in place, from its menu), hidden (its menu) and shown again (the list), for
every browser of the account (the server keeps it). (1.x's test_device_tabs)"""
from server import *

WS = [W('Home', [C('General', [G('Inbox', [L('h1')], 0)])])]
SHOTS = pathlib.Path('/tmp/claude-1000/s/365343611059/scratchpad/d9')
SHOTS.mkdir(parents=True, exist_ok=True)

srv = Server().start()
boss = srv.user('boss')
serve(site='web')
serve_hub()
devices = lambda: boss.get('/api/tabcat/tabs').json()['devices']
try:
    with sync_playwright() as p:
        ctx_a, sw_a, _ = launch(p, dashboard=False)
        use_hub(ctx_a)
        A = dashboard(ctx_a, sw_a, WS)
        connect(A, sw_a, 'boss')
        ctx_b, sw_b, _ = launch(p, dashboard=False)
        use_hub(ctx_b)
        B = dashboard(ctx_b, None, [])
        connect(B, sw_b, 'boss')
        check(until(lambda: sync_status(A) == 'synced' and sync_status(B) == 'synced', 20), 'two browsers of one account, synced')

        for name in ('alpha', 'beta'):
            t = ctx_a.new_page(); t.goto(page_url(name))
        A.bring_to_front()
        got = until(lambda: next((d for d in devices() if any(t['title'] == 'beta' for w in d['windows'] for t in w['tabs'])), None), 15)
        check(bool(got), "one browser's tabs: sent to the server by its dashboard")
        check(got and ' on ' in got['own'], f"under the browser's own name ({got and got['own']})")
        part = f'#devices-part .dev[data-device="{got["device"]}"]' if got else '#devices-part .dev'
        check(until(lambda: B.locator(part).count() == 1, 15), "the other browser's open tabs panel: a part for it")
        check(B.inner_text('#devices-part .devs-title').strip().startswith('Other devices'), 'under "Other devices"')
        check(A.locator(part).count() == 0 and until(lambda: A.locator('#devices-part .dev').count() == 1), "a browser doesn't list itself (the other one only)")
        check(B.locator(f'{part} .rtab').count() == 0, 'shut at first')
        B.click(f'{part} .dev-head')
        check(until(lambda: B.locator(f'{part} .rtab[data-url="{page_url("alpha")}"]').count() == 1 and B.locator(f'{part} .rtab[data-url="{page_url("beta")}"]').count() == 1), 'opened: its tabs')
        check('2 tabs' in B.inner_text(f'{part} .dev-meta'), f"how many ({B.inner_text(f'{part} .dev-meta')})")
        B.wait_for_timeout(500)
        B.screenshot(path=str(SHOTS / 'device-tabs.png'))

        t0 = time.time()
        t = ctx_a.new_page(); t.goto(page_url('gamma'))
        A.bring_to_front()
        check(until(lambda: B.locator(f'{part} .rtab[data-url="{page_url("gamma")}"]').count() == 1, 15), 'a tab opened there: here too')
        check(time.time() - t0 < 8, f'soon, told on the bus ({time.time() - t0:.1f}s)')

        # a tab of it clicked: opened here
        B.click(f'{part} .rtab[data-url="{page_url("alpha")}"]')
        check(until(lambda: any(x['url'] == page_url('alpha') for x in tabs(sw_b))), 'a tab of it clicked: opened in this browser')
        B.bring_to_front()

        # named, in place
        B.click(f'{part} .dev-head', button='right')
        B.get_by_role('menuitem', name='Rename').click()
        B.fill(f'{part} .dev-rename input', 'Office PC')
        B.keyboard.press('Enter')
        check(until(lambda: B.inner_text(f'{part} .dev-name') == 'Office PC'), 'named in place')
        check(until(lambda: any(d['name'] == 'Office PC' for d in devices())), 'for every browser of the account (the server keeps it)')

        # hidden from its menu; shown again from the list
        B.click(f'{part} .dev-head', button='right')
        B.get_by_role('menuitem', name='Hide').click()
        check(until(lambda: B.locator(part).count() == 0), 'hidden: out of the panel')
        check(until(lambda: any(d['hidden'] for d in devices())), 'kept hidden by the server')
        B.click('#devices-part .devs-list-btn')
        row = f'#devices .dev-row[data-device="{got["device"]}"]'
        check(until(lambda: B.locator(row).count() == 1 and 'off' in B.get_attribute(row, 'class')), 'the list shows it, unticked')
        B.screenshot(path=str(SHOTS / 'device-list.png'))
        B.click(f'{row} [role=checkbox]')
        check(until(lambda: not any(d['hidden'] for d in devices())), 'ticked: shown again')
        B.keyboard.press('Escape')
        check(until(lambda: B.locator(part).count() == 1), 'back in the panel')
        check(not A.errors and not B.errors, f'no page errors ({A.errors + B.errors})')
        ctx_a.close(); ctx_b.close()
finally:
    srv.stop()
done()
