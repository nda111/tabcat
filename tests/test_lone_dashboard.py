# A window left holding the dashboard alone closes, as one left with no tab does: its last other tab closed, or
# dragged to another window (pinned, the dashboard goes along there). Not one left so by tabcat itself (closed from
# the dashboard: you're looking at it).
from harness import *

PAGE = f'http://127.0.0.1:{PORT}/page?'
WINS = "chrome.windows.getAll({populate:true, windowTypes:['normal']}).then(ws=>ws.map(w=>({id:w.id, tabs:w.tabs.map(t=>({id:t.id, url:t.url||t.pendingUrl, pinned:t.pinned}))})))"
def win_with(name):  # (the window that was opened with that page: by its id)
    return next(w for w in sw.evaluate(WINS) if w['id'] == made[name])
made = {}
def window(*names):
    wid = sw.evaluate(f"chrome.windows.create({{url:{[PAGE + n for n in names]}}}).then(w => w.id)"); time.sleep(.6)
    for n in names: made[n] = wid
def dash_into(win_id):  # the dashboard brought to that window (its address typed in a new tab there)
    sw.evaluate(f"chrome.tabs.create({{windowId:{win_id}, url:'{URL}'}})")
    def there():
        w = next((w for w in sw.evaluate(WINS) if w['id'] == win_id), None)
        return w and w['tabs'][0]['url'].startswith(URL) and w['tabs'][0]['pinned'] and all(t['url'].startswith(PAGE) for t in w['tabs'][1:]) and len(w['tabs']) > 1
    check(until(there), 'the dashboard comes to the window (the new tab that went there, closed)')

serve()
errors = []
with sync_playwright() as p:
    ctx, sw = launch(p)
    settings(sw, dashboardUrl=URL)
    window('keep')
    # its last other tab closed: the window closes
    window('a1')
    a = win_with('a1'); dash_into(a['id'])
    a = win_with('a1'); time.sleep(.5)
    sw.evaluate(f"chrome.tabs.remove({[t['id'] for t in a['tabs'] if t['url'].startswith(PAGE)]})")
    check(until(lambda: all(w['id'] != a['id'] for w in sw.evaluate(WINS)), 3), 'its other tabs closed: the window with the dashboard alone closes')
    # its last other tab dragged to another window: the dashboard goes along, the window closes
    window('b1')
    b = win_with('b1'); dash_into(b['id']); time.sleep(.5)
    keep = win_with('keep')
    sw.evaluate(f"chrome.tabs.move({next(t['id'] for t in win_with('b1')['tabs'] if t['url'].startswith(PAGE))}, {{windowId:{keep['id']}, index:-1}})")
    def went():
        ws = sw.evaluate(WINS); k = next((w for w in ws if w['id'] == keep['id']), None)
        return all(w['id'] != b['id'] for w in ws) and k and k['tabs'][0]['url'].startswith(URL) and k['tabs'][0]['pinned']
    check(until(went, 4), 'its last tab dragged away: the dashboard goes along (pinned, first), the window closes')
    # closed by tabcat (from the dashboard): it stays
    window('c1')
    c = win_with('c1'); dash_into(c['id']); time.sleep(.5)
    d = next(pg for pg in ctx.pages if pg.url.startswith(URL)); d.wait_for_selector('.ws-item', timeout=15000)
    ids = [t['id'] for t in win_with('c1')['tabs'] if t['url'].startswith(PAGE)]
    d.evaluate("(ids) => new Promise(res => { const id = 'x' + Math.random(); addEventListener('message', (e) => { if (e.data?.reply === id) res(e.data); }); postMessage({ source: 'tabcat-page', id, cmd: 'closeTabs', args: { tabIds: ids } }, location.origin); })", ids)
    time.sleep(1.5)
    check(any(w['id'] == c['id'] for w in sw.evaluate(WINS)), 'its tabs closed from the dashboard: the window stays')
    # not pinned (a plain tab): its last other tab closed, the window closes too
    settings(sw, dashboardUrl=URL, pinnedDashboard=False)
    sw.evaluate(f"chrome.tabs.create({{windowId:{c['id']}, url:'{PAGE}c2'}})"); time.sleep(.8)
    sw.evaluate(f"chrome.tabs.remove({next(t['id'] for t in win_with('c1')['tabs'] if t['url'].startswith(PAGE))})")
    check(until(lambda: all(w['id'] != c['id'] for w in sw.evaluate(WINS)), 3), '(not pinned: the same)')
    check(not errors, f'no page errors {errors}')
    ctx.close()
done()
