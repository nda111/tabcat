"""A window left holding the dashboard alone closes, as one left with no tab does: its last other tab closed, or dragged to another window
(pinned, the dashboard goes along there). Not one left so by tabcat itself (closed from the dashboard: you're looking at it), nor one
being edited in. (1.x's test_lone_dashboard.py)"""
from harness import *

PAGE = page_url('').split('?')[0] + '?'
WINS = "chrome.windows.getAll({populate:true, windowTypes:['normal']}).then(ws=>ws.map(w=>({id:w.id, tabs:w.tabs.map(t=>({id:t.id, url:t.url||t.pendingUrl, pinned:t.pinned}))})))"
win = lambda id: next((w for w in sw.evaluate(WINS) if w['id'] == id), None)
gone = lambda id: win(id) is None


def window(name):
    return sw.evaluate(f"chrome.windows.create({{url:'{PAGE}{name}'}}).then(w => w.id)")


def dash_into(wid):  # the dashboard brought there (its address typed in a new tab: that tab closes)
    sw.evaluate(f"chrome.tabs.create({{windowId:{wid}, url:'{URL}'}})")
    ok = until(lambda: (w := win(wid)) and w['tabs'][0]['url'] == URL and w['tabs'][0]['pinned'] and len(w['tabs']) == 2)
    check(bool(ok), 'the dashboard comes to the window')
    d = until(lambda: next(pg for pg in ctx.pages if pg.url == URL and not pg.is_closed()))
    until(lambda: d.evaluate('window.connected === true'))
    return d


def pages_of(wid):
    return [t['id'] for t in win(wid)['tabs'] if t['url'].startswith(PAGE)]


serve()
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    keep = window('keep'); time.sleep(.5)

    a = window('a1'); dash_into(a); time.sleep(.4)
    sw.evaluate(f'chrome.tabs.remove({pages_of(a)})')
    check(until(lambda: gone(a), 4), 'its other tab closed: the window with the dashboard alone closes')

    b = window('b1'); dash_into(b); time.sleep(.4)
    sw.evaluate(f'chrome.tabs.move({pages_of(b)[0]}, {{windowId:{keep}, index:-1}})')
    check(until(lambda: gone(b) and (k := win(keep)) and k['tabs'][0]['url'] == URL and k['tabs'][0]['pinned'], 5), 'its last tab dragged away: the dashboard goes along (pinned, first), the window closes')

    c = window('c1'); d = dash_into(c); time.sleep(.4)
    ext(d, 'closeTabs', {'tabIds': pages_of(c)}); time.sleep(1.5)
    check(not gone(c), 'its tabs closed from the dashboard: the window stays')

    sw.evaluate(f"chrome.tabs.create({{windowId:{c}, url:'{PAGE}c2'}})"); time.sleep(.6)
    ext(d, 'editing', {'on': True})
    sw.evaluate(f'chrome.tabs.remove({pages_of(c)})'); time.sleep(1.5)
    check(not gone(c), 'being edited in: the window stays')
    ext(d, 'editing', {'on': False})

    sw.evaluate(f"chrome.tabs.create({{windowId:{c}, url:'{PAGE}c3'}})"); time.sleep(.6)
    sw.evaluate(f'chrome.tabs.remove({pages_of(c)})')
    check(until(lambda: gone(c), 4), 'not edited in any more: its last tab closed, the window closes')
    ctx.close()
done()
