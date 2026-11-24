# The dashboard comes to you: going to its address (or the popup's "Open dashboard") brings the one
# dashboard into the current window as its first, pinned tab; the tab that went there goes back. Pinned,
# it stays the first tab.
from harness import *

TABS = f"chrome.windows.getAll({{populate:true, windowTypes:['normal']}}).then(ws=>ws.map(w=>w.tabs.map(t=>(t.pinned?'pin:':'')+((t.url||t.pendingUrl).startsWith('{URL}')?'DASH':(t.url||t.pendingUrl).split('?').pop())+(t.active?'*':''))))"
PAGE = f'http://127.0.0.1:{PORT}/page?'  # (a page elsewhere: not the dashboard's address; data: pages can't be gone back to)
def GO(name):  # typing the address in that tab (a navigation like the address bar's: one to go back from)
    pg = next(pg for pg in ctx.pages if pg.url.endswith(name))
    pg.goto(URL, wait_until='commit')
dashes = lambda wins: sum(t.endswith('DASH') or t.endswith('DASH*') for w in wins for t in w)

serve()
errors = []
with sync_playwright() as p:
    ctx, sw = launch(p)
    settings(sw, dashboardUrl=URL)
    sw.evaluate(f"chrome.windows.create({{url:['{PAGE}a1','{PAGE}a2']}})"); time.sleep(.6)
    sw.evaluate(f"chrome.windows.create({{url:['{PAGE}b1']}})"); time.sleep(.6)
    # a page goes to the address, no dashboard yet: one opens pinned first; the page goes back
    GO('?a2'); time.sleep(2)
    w = sw.evaluate(TABS)
    check(w[1] == ['pin:DASH*', 'a1', 'a2'] and dashes(w) == 1, f'a page goes there: the dashboard opens pinned first, the page is back {w[1]}')
    d = next(pg for pg in ctx.pages if pg.url.startswith(URL)); d.wait_for_selector('.ws-item', timeout=15000); d.evaluate('window.__mark = 1')
    # in another window, a page goes there: the dashboard moves over (no reload); the page goes back
    GO('?b1'); time.sleep(2)
    w = sw.evaluate(TABS)
    check(w[2] == ['pin:DASH*', 'b1'] and dashes(w) == 1, f'from another window: the dashboard moves over {w}')
    check(d.evaluate('window.__mark === 1'), 'moved, not reloaded')
    # what it opens, moved: in the window it's in now (the one you're in), not the one it was in when it linked up
    d.evaluate("new Promise(res => { const id = 'x' + Math.random(); addEventListener('message', (e) => { if (e.data?.reply === id) res(e.data); }); postMessage({ source: 'tabcat-page', id, cmd: 'openUrls', args: { urls: ['%sopened'], active: true } }, location.origin); })" % PAGE)
    time.sleep(1)
    w = sw.evaluate(TABS)
    check(any(t.startswith('opened') for t in w[2]) and not any(t.startswith('opened') for t in w[1]), f'a link opened there, moved: in its window now, not the one before {w}')
    sw.evaluate("chrome.tabs.query({}).then(ts => chrome.tabs.remove(ts.filter(t => (t.url || t.pendingUrl).endsWith('opened')).map(t => t.id)))"); time.sleep(.3)
    # a new tab goes there: the dashboard comes to its window, the new tab closes
    fresh = ctx.new_page()  # (about:blank: a new tab)
    win = sw.evaluate("chrome.tabs.query({}).then(ts=>ts.filter(t=>t.url==='about:blank').map(t=>t.windowId))")[-1]
    try: fresh.goto(URL, wait_until='commit')
    except Exception: pass  # (it closes meanwhile)
    time.sleep(2)
    here = sw.evaluate(f"chrome.tabs.query({{windowId:{win}}}).then(ts=>ts.map(t=>(t.pinned?'pin:':'')+((t.url||t.pendingUrl).startsWith('{URL}')?'DASH':t.url)))")
    w = sw.evaluate(TABS)
    check(here[0] == 'pin:DASH' and 'about:blank' not in here[1:] and dashes(w) == 1, f'a new tab goes there: the dashboard comes, the new tab closes {here}')
    # the popup's Open dashboard, from the other window
    sw.evaluate("chrome.tabs.query({}).then(ts=>{ const b = ts.find(t=>(t.url||'').endsWith('?b1')); return chrome.tabs.update(b.id,{active:true}).then(()=>chrome.windows.update(b.windowId,{focused:true})); })"); time.sleep(.4)
    pp = ctx.new_page(); pp.goto(sw.url.replace('background.js', 'popup.html')); time.sleep(.5)
    pp.evaluate("chrome.runtime.sendMessage({ cmd: 'openDashboard' })"); time.sleep(1.5)
    w = sw.evaluate(TABS)
    check(dashes(w) == 1 and any(win[0] == 'pin:DASH*' for win in w), f"the popup's Open dashboard brings the same one {w}")
    # pinned, it stays first: another tab pinned after it, or dragged in ahead of it
    DW = f"chrome.tabs.query({{}}).then(ts=>ts.find(t=>(t.url||'').startsWith('{URL}')).windowId)"
    win = sw.evaluate(DW)
    other = sw.evaluate(f"chrome.tabs.create({{windowId:{win}, url:'{PAGE}c1', active:false}}).then(t=>t.id)"); time.sleep(.4)
    sw.evaluate(f"chrome.tabs.update({other}, {{pinned:true}})"); time.sleep(.6)
    first = lambda: sw.evaluate(f"chrome.tabs.query({{windowId:{win}}}).then(ts=>ts.map(t=>(t.url||t.pendingUrl).startsWith('{URL}')?'DASH':(t.url||t.pendingUrl).split('?').pop()).slice(0,2))")
    check(first() == ['DASH', 'c1'], f'another tab pinned: the dashboard is still first {first()}')
    sw.evaluate(f"chrome.tabs.move({other}, {{index:0}})"); time.sleep(.8)
    check(first() == ['DASH', 'c1'], f'a pinned tab moved ahead of it: the dashboard goes back in front {first()}')
    # another page beside the dashboard (the privacy policy): opens where it is, like any page
    pg = next(pg for pg in ctx.pages if pg.url.endswith('?b1'))
    pg.goto(URL + 'privacy.html', wait_until='commit'); time.sleep(2)
    check(pg.url == URL + 'privacy.html' and not pg.is_closed(), f'the privacy page opens in its tab ({pg.url})')
    check(sw.evaluate(f"chrome.tabs.query({{}}).then(ts=>ts.filter(t=>(t.url||'').startsWith('{URL}privacy')).map(t=>t.pinned))") == [False], 'not taken for the dashboard')
    # another window to the front: the pinned dashboard goes with it (not shown there: the tab you're on stays)
    DW = f"chrome.tabs.query({{pinned:true}}).then(ts=>ts.find(t=>(t.url||t.pendingUrl).startsWith('{URL}')).windowId)"
    pinned_dashes = lambda: sw.evaluate(f"chrome.tabs.query({{pinned:true}}).then(ts=>ts.filter(t=>(t.url||t.pendingUrl).startsWith('{URL}') && !(t.url||t.pendingUrl).includes('privacy')).length)")
    win = sw.evaluate(DW)
    nw = sw.evaluate(f"chrome.windows.create({{url:['{PAGE}n1','{PAGE}n2'], focused:true}}).then(w=>w.id)"); time.sleep(.3)
    sw.evaluate(f"chrome.windows.update({nw}, {{focused:true}})")
    moved = until(lambda: sw.evaluate(DW) == nw, 5)
    tabs = sw.evaluate(f"chrome.tabs.query({{windowId:{nw}}}).then(ts=>ts.map(t=>(t.pinned?'pin:':'')+((t.url||t.pendingUrl).startsWith('{URL}')?'DASH':(t.url||t.pendingUrl).split('?').pop())+(t.active?'*':'')))")
    check(moved and tabs[0] == 'pin:DASH' and not any(x.endswith('DASH*') for x in tabs), f'another window to the front: the pinned dashboard moves there, first, not shown ({tabs})')
    # one only: a second pinned dashboard (as a browser starting again may put back) closes, the next time a window
    # comes to the front (headless, a window comes to the front only when it opens: a new one)
    sw.evaluate(f"chrome.tabs.create({{windowId:{win}, url:'{URL}', pinned:true, active:false}})"); time.sleep(1)
    n3 = sw.evaluate(f"chrome.windows.create({{url:'{PAGE}m1', focused:true}}).then(w=>w.id)")
    one = until(lambda: pinned_dashes() == 1 and sw.evaluate(DW) == n3, 6)
    check(one, f'two pinned dashboards: one stays, in the window now in front ({pinned_dashes()}, {sw.evaluate(TABS)})')
    # Settings, not pinned: the dashboard a plain tab, left where it is
    dash = until(lambda: next((pg for pg in ctx.pages if pg.url.startswith(URL) and 'privacy' not in pg.url and not pg.is_closed()), None), 5)
    dash.bring_to_front(); dash.wait_for_selector('.ws-item', timeout=15000)
    dash.click('#btn-settings'); dash.wait_for_selector('#settings[open]')
    check(dash.is_visible('#pin-row') and dash.is_checked('[name=pinnedDashboard]'), 'Settings: the dashboard as a pinned tab, on by default')
    dash.click('[name=pinnedDashboard]'); dash.keyboard.press('Escape')
    DASHES = f"chrome.tabs.query({{}}).then(ts=>ts.filter(t=>(t.url||t.pendingUrl).startsWith('{URL}') && !(t.url||t.pendingUrl).includes('privacy')).map(t=>[t.windowId, t.pinned]))"
    check(until(lambda: sw.evaluate(DASHES) and all(not pinned for _, pinned in sw.evaluate(DASHES)), 5), f'turned off: the dashboard let go, a plain tab ({sw.evaluate(DASHES)})')
    at = sw.evaluate(DASHES)[0][0]
    n4 = sw.evaluate(f"chrome.windows.create({{url:'{PAGE}q1', focused:true}}).then(w=>w.id)"); time.sleep(1.5)
    check(sw.evaluate(DASHES) == [[at, False]], f'another window to the front: it stays where it is ({sw.evaluate(DASHES)}, the new window {n4})')
    ext = sw.url.rsplit('/', 1)[0]
    op = ctx.new_page(); op.goto(f'{ext}/popup.html'); op.evaluate("chrome.runtime.sendMessage({ cmd: 'openDashboard' })"); op.close()
    check(until(lambda: sw.evaluate(f"chrome.tabs.query({{active:true, windowId:{at}}}).then(ts=>(ts[0].url||'').startsWith('{URL}'))"), 5) and sw.evaluate(DASHES) == [[at, False]],
          f'opened (the toolbar, the shortcut): the one there is, brought to the front where it is, not moved nor pinned ({sw.evaluate(DASHES)})')
    sw.evaluate("chrome.storage.local.get('tabcat:settings').then(r => chrome.storage.local.set({ 'tabcat:settings': { ...r['tabcat:settings'], pinnedDashboard: true } }))")
    check(until(lambda: sw.evaluate(DASHES) == [[at, True]], 5), f'turned on again: pinned at once ({sw.evaluate(DASHES)})')
    check(not errors, f'no page errors {errors}')
    ctx.close()
done()
