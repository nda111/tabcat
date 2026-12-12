"""The dashboard comes to you: going to its address brings the one dashboard into the window you're in as its first, pinned tab (moved,
not loaded again), and the tab that went there goes back; a new tab that goes there closes. Pinned, it stays first, and follows the
window in front; there's one. Its setting off (the dashboard says so): a plain tab, left where it is. (1.x's test_summon.py)"""
from harness import *

TABS = f"chrome.windows.getAll({{populate:true, windowTypes:['normal']}}).then(ws=>ws.map(w=>w.tabs.map(t=>(t.pinned?'pin:':'')+((t.url||t.pendingUrl)==='{URL}'?'DASH':(t.url||t.pendingUrl).split('?').pop())+(t.active?'*':''))))"
dashes = lambda wins: sum(t.replace('*', '').endswith('DASH') for w in wins for t in w)
PAGE = page_url('').rstrip('?').replace('?', '') + '?'


def go(name):  # typing the dashboard's address in that tab
    pg = next(pg for pg in ctx.pages if pg.url.endswith('?' + name))
    pg.goto(URL, wait_until='commit')


serve()
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    w1 = sw.evaluate(f"chrome.windows.create({{url:['{PAGE}a1','{PAGE}a2']}}).then(w => w.id)"); time.sleep(.6)
    w2 = sw.evaluate(f"chrome.windows.create({{url:['{PAGE}b1']}}).then(w => w.id)"); time.sleep(.6)
    win = lambda id: next(w for w in sw.evaluate(TABS.replace("ws=>ws.map", "ws=>ws.filter(w=>w.id===%d).map" % id)))

    go('a2')
    check(until(lambda: win(w1) == ['pin:DASH*', 'a1', 'a2']) and dashes(sw.evaluate(TABS)) == 1, f'a page goes there: the dashboard opens pinned first, the page is back ({win(w1)})')
    d = until(lambda: next(pg for pg in ctx.pages if pg.url == URL))
    until(lambda: d.evaluate('window.connected === true'))
    d.evaluate('window.__mark = 1')

    go('b1')
    check(until(lambda: win(w2) == ['pin:DASH*', 'b1']) and dashes(sw.evaluate(TABS)) == 1, f'from another window: the dashboard moves over ({sw.evaluate(TABS)})')
    check(d.evaluate('window.__mark === 1'), 'moved, not loaded again')

    before = set(sw.evaluate("chrome.tabs.query({}).then(ts => ts.map(t => t.id))"))
    fresh = ctx.new_page()
    # (its window: the new tab's, once the browser lists it)
    nw = until(lambda: next((t['windowId'] for t in sw.evaluate("chrome.tabs.query({}).then(ts => ts.map(t => ({id: t.id, windowId: t.windowId})))") if t['id'] not in before), None))
    try: fresh.goto(URL, wait_until='commit')
    except Exception: pass  # (it closes meanwhile)
    here = lambda: sw.evaluate(f"chrome.tabs.query({{windowId:{nw}}}).then(ts=>ts.map(t=>(t.pinned?'pin:':'')+((t.url||t.pendingUrl)==='{URL}'?'DASH':t.url)))")
    check(until(lambda: here()[0] == 'pin:DASH' and 'about:blank' not in here() and dashes(sw.evaluate(TABS)) == 1), f'a new tab goes there: the dashboard comes, the new tab closes ({here()}, {sw.evaluate(TABS)})')

    # asked from the popup (the extension's own page): the same one
    sw.evaluate(f"chrome.windows.update({w1}, {{focused: true}})"); time.sleep(.3)
    pp = ctx.new_page(); pp.goto(f'chrome-extension://{EXT_ID}/popup.html'); time.sleep(.5)
    pp.evaluate("chrome.runtime.sendMessage({ cmd: 'openDashboard' })")
    check(until(lambda: dashes(sw.evaluate(TABS)) == 1 and any(w[0] == 'pin:DASH*' for w in sw.evaluate(TABS))), f"the popup's Open dashboard: the same one ({sw.evaluate(TABS)})")
    pp.close()

    # pinned, it stays first
    DW = f"chrome.tabs.query({{}}).then(ts=>ts.find(t=>(t.url||t.pendingUrl)==='{URL}').windowId)"
    dw = sw.evaluate(DW)
    other = sw.evaluate(f"chrome.tabs.create({{windowId:{dw}, url:'{PAGE}c1', active:false}}).then(t=>t.id)"); time.sleep(.4)
    sw.evaluate(f"chrome.tabs.update({other}, {{pinned:true}})")
    first = lambda: sw.evaluate(f"chrome.tabs.query({{windowId:{dw}}}).then(ts=>ts.map(t=>(t.url||t.pendingUrl)==='{URL}'?'DASH':(t.url||t.pendingUrl).split('?').pop()).slice(0,2))")
    check(until(lambda: first() == ['DASH', 'c1']), f'another tab pinned: the dashboard is still first ({first()})')
    sw.evaluate(f"chrome.tabs.move({other}, {{index:0}})")
    time.sleep(.8)
    check(until(lambda: first() == ['DASH', 'c1']), f'a pinned tab moved ahead of it: the dashboard goes back in front ({first()})')

    # a page beside the dashboard (its privacy page): opens where it is
    pg = next(pg for pg in ctx.pages if pg.url.endswith('?a1'))
    pg.goto(URL + 'privacy.html', wait_until='commit'); time.sleep(1.5)
    check(not pg.is_closed() and pg.url == URL + 'privacy.html', f'the privacy page opens in its tab, not taken for the dashboard ({pg.url})')

    # another window to the front: the pinned dashboard goes with it, not shown there
    n = sw.evaluate(f"chrome.windows.create({{url:['{PAGE}n1','{PAGE}n2'], focused:true}}).then(w=>w.id)")
    check(until(lambda: sw.evaluate(DW) == n), 'another window to the front: the dashboard moves there')
    t = win(n)
    check(t[0] == 'pin:DASH' and not any(x.endswith('DASH*') for x in t), f'first, pinned, the tab you were on still shown ({t})')

    # one only: a second pinned dashboard closes the next time a window comes to the front
    sw.evaluate(f"chrome.tabs.create({{windowId:{w2}, url:'{URL}', pinned:true, active:false}})"); time.sleep(1)
    m = sw.evaluate(f"chrome.windows.create({{url:'{PAGE}m1', focused:true}}).then(w=>w.id)")
    pinned = lambda: sw.evaluate(f"chrome.tabs.query({{pinned:true}}).then(ts=>ts.filter(t=>(t.url||t.pendingUrl)==='{URL}').length)")
    check(until(lambda: pinned() == 1 and sw.evaluate(DW) == m), f'two pinned dashboards: one stays, in the window in front ({pinned()})')

    # its setting off: a plain tab where it is, and it no longer follows
    d = until(lambda: next(pg for pg in ctx.pages if pg.url == URL and not pg.is_closed()))
    until(lambda: d.evaluate('window.connected === true'))
    view = {'workspaces': [], 'settings': {'closeOnSave': True, 'pinnedDashboard': False, 'language': 'en', 'theme': 'system', 'defaultGroupId': None}}
    ext(d, 'setView', {**view, 'settings': {**view['settings'], 'pinnedDashboard': True}})
    ext(d, 'setView', view)
    check(until(lambda: pinned() == 0), 'not pinned: the dashboard is let go, a plain tab')
    at = sw.evaluate(DW)
    sw.evaluate(f"chrome.windows.create({{url:'{PAGE}q1', focused:true}})"); time.sleep(1.2)
    check(sw.evaluate(DW) == at, 'and stays where it is as another window comes to the front')
    ctx.close()
done()
