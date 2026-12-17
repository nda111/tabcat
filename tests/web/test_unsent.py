"""Nothing changed here is left out of what the server gets, whenever it was changed (before 2.1, what was changed before the hub had
answered stayed in that browser, never sent, though it said "synced"): saved from the extension with the dashboard closed; added while the
hub is slow, or long silent, the page loaded again or closed meanwhile; the dashboard opened offline, something added in its first second,
closed, then opened online (by hand, and the extension's saves waiting at that opening); the server silent; a shared workspace's; in the
second of two dashboards, the first closing just then. Each sent once, and never "synced" before it is. And what's changed while the
first connect's being done, or asked about; signed out before it was sent: sent when the account's back."""
import json, pathlib, sqlite3
from server import *

KV = lambda key: f"""new Promise((ok) => {{ const r = indexedDB.open('tabcat'); r.onsuccess = () => {{ const q = r.result.transaction('kv').objectStore('kv').get('{key}'); q.onsuccess = () => ok(q.result ?? null) }} }})"""
srv = Server().start()
boss = srv.user('boss'); seed(boss, [W('Home', [C('General', [G('Inbox', [L('h1')])])])])
ann = srv.user('ann'); seed(ann, [W('AnnHome', [C('A', [G('Ag', [L('a1')])])])])
new = srv.user('newcomer')
IDS = {c: c.get('/api/core/me').json()['id'] for c in (boss, ann, new)}
share = ann.post('/api/tabcat/sync/shares', json={'root': 'Team', 'body': {'workspaces': [W('Team', [C('T', [G('Tg', [L('t1')])])])], 'trash': [], 'look': {}}}).json()['id']
ann.post(f'/api/tabcat/shares/{share}/invites', json={'username': 'boss', 'role': 'editor'}).raise_for_status()
mid = until(lambda: next((m['id'] for m in boss.get('/api/tabcat/mail').json()['mail'] if m['kind'] == 'invite' and m['answer'] is None), None), 10)
boss.post(f'/api/tabcat/mail/{mid}/answer', json={'accept': True}).raise_for_status()
serve(site='web')
serve_hub()


def sent(c, what, share=None):
    """How many of the changes the server has (its database read here: asked as often as this, it'd refuse) add `what` (an id, an
    address), and 1 more if it's in the copy they begin from"""
    t, who, v = ('share', 'share_id', share) if share else ('sync', 'user_id', IDS[c])
    q = sqlite3.connect(f'file:{next(pathlib.Path(srv.data).glob("*.db"))}?mode=ro', uri=True)
    try:
        ops = [json.loads(r[0]) for r in q.execute(f'select body from {t}_ops where {who} = ?', (v,))]
        copy = q.execute(f'select body from {t}_snapshots where {who} = ?', (v,)).fetchone()
    finally:
        q.close()
    n = sum(1 for o in ops for x in o.get('ops', []) if x['o'] == 'add' and (x['id'] == what or what in json.dumps(x['f'])))
    return n + (1 if copy and what in copy[0] else 0)


def open_(ctx):
    d = ctx.new_page(); d.errors = []; d.on('pageerror', lambda e: d.errors.append(str(e)))
    d.goto(URL, wait_until='commit'); d.wait_for_selector('[data-ready]', timeout=20000)
    return d


def add(d, ws=None):
    """A category added by hand: its id"""
    if ws: d.click(f'#ws-list .ws-item:has-text("{ws}")'); d.wait_for_timeout(500)
    ids = lambda: {c['id'] for w in doc(d)['workspaces'] for c in w['categories']}
    was = ids()
    d.evaluate("document.querySelector('.cat-add').click()")
    got = until(lambda: ids() - was, 5)
    return next(iter(got))


def saved(sw, name):
    """The extension's: a tab saved with the dashboard closed (its outbox, as its popup leaves it)"""
    sw.evaluate("(n) => chrome.storage.local.get('tabcat:outbox').then((r) => chrome.storage.local.set({ 'tabcat:outbox': [...(r['tabcat:outbox'] ?? []), { id: crypto.randomUUID(), at: Date.now(), kind: 'save', to: null, newGroup: false, tabs: [{ url: 'https://saved.example/' + n, title: n, icon: '' }] }] }))", name)
    return f'https://saved.example/{name}'


def once(d, c, what, how, share=None, wait=25):
    check(until(lambda: sent(c, what, share) >= 1, wait), f'{how}: on the server')
    check(until(lambda: sync_status(d) == 'synced', 20), f'{how}: then synced ({sync_status(d)})')
    d.wait_for_timeout(700)
    check(sent(c, what, share) == 1, f'{how}: once ({sent(c, what, share)})')
    check(not d.evaluate(KV('sync:early')), f'{how}: nothing left written down')


# (how often it said "synced" with `what` not on the server yet: looked at from the page, the server asked each time)
def never_early(d, c, what, how, ms=2500):
    bad, end = 0, time.time() + ms / 1000
    while time.time() < end:
        s = sync_status(d)
        if s == 'synced' and not sent(c, what): bad += 1
        d.wait_for_timeout(60)
    check(bad == 0, f'{how}: never "synced" while it was unsent ({bad})')


gone = lambda r: r.abort()
silent = lambda r: None
try:
    with sync_playwright() as p:
        ctx, sw, _ = launch(p, dashboard=False); use_hub(ctx)
        d = open_(ctx); until(lambda: d.locator('#btn-account').count() == 1, 15)
        connect(d, sw, 'boss')
        check(until(lambda: sync_status(d) == 'synced' and {w['name'] for w in doc(d)['workspaces'] if not w.get('stub')} == {'Home', 'Team'}, 20), 'boss here')
        d.close()

        # ---------- saved from the extension, the dashboard closed ----------
        for k in range(2):
            u = saved(sw, f'closed{k}'); d = open_(ctx); never_early(d, boss, u, 'saved with the dashboard closed')
            once(d, boss, u, 'saved with the dashboard closed'); d.close()

        # ---------- the hub slow; long silent ----------
        waiting = []
        hold = lambda r: waiting.append(r)
        ctx.route(f'{HUB}/hub/', hold)
        d = open_(ctx); u = add(d, 'Home'); d.wait_for_timeout(1500)
        check(waiting and not sent(boss, u), 'the hub slow: not sent yet')
        [r.continue_() for r in waiting]; ctx.unroute(f'{HUB}/hub/', hold)
        never_early(d, boss, u, 'the hub slow'); once(d, boss, u, 'the hub slow'); d.close()
        ctx.route(f'{HUB}/**', silent)
        d = open_(ctx); u = add(d, 'Home'); d.wait_for_timeout(9500); v = add(d); d.reload(); d.wait_for_selector('[data-ready]'); x = add(d, 'Home'); d.wait_for_timeout(300)
        check(not any(sent(boss, i) for i in (u, v, x)), 'the hub silent for long: not sent'); d.close()
        ctx.unroute(f'{HUB}/**')
        d = open_(ctx)
        for i, how in ((u, 'the hub silent, the page loaded again'), (v, 'and added once it had given up on it'), (x, 'and added after that')): once(d, boss, i, how)
        d.close()

        # ---------- opened offline, closed, opened online ----------
        for by in ('by hand', 'saved from the extension'):
            # (offline: the hub and the server not reached; the page itself, as from the browser's cache)
            for at in (HUB, SRV): ctx.route(f'{at}/**', gone)
            if by == 'by hand': d = open_(ctx); t0 = d.evaluate('performance.now()'); u = add(d, None)
            else: u = saved(sw, 'offline'); d = open_(ctx); t0 = 0; check(until(lambda: u in json.dumps(doc(d)['workspaces']), 5), 'offline: the save on the board')
            d.wait_for_timeout(150); d.close()
            check(not sent(boss, u), f'opened offline, {by}: not sent')
            for at in (HUB, SRV): ctx.unroute(f'{at}/**')
            d = open_(ctx); once(d, boss, u, f'opened offline, added {by} in its first second, closed, opened online'); d.close()

        # ---------- the server silent ----------
        ctx.route(f'{SRV}/**', silent)
        d = open_(ctx); u = add(d, 'Home'); d.wait_for_timeout(2000); check(sync_status(d) != 'synced' and not sent(boss, u), f'the server silent: not "synced" ({sync_status(d)})'); d.close()
        ctx.unroute(f'{SRV}/**')
        d = open_(ctx); once(d, boss, u, 'the server silent, the dashboard closed, then opened'); d.close()

        # ---------- a shared workspace's ----------
        ctx.route(f'{HUB}/**', silent)
        d = open_(ctx); u = add(d, 'Team'); d.wait_for_timeout(300); d.close(); ctx.unroute(f'{HUB}/**')
        d = open_(ctx); once(d, boss, u, 'in a shared workspace', share)

        # ---------- two dashboards ----------
        # (without the extension, which keeps to one dashboard in a browser)
        ctx.close()
        ctx, _, _ = launch(p, dashboard=False, extension=False); use_hub(ctx)
        d = open_(ctx); until(lambda: d.locator('#btn-account').count() == 1, 15)
        connect(d, None, 'boss'); check(until(lambda: sync_status(d) == 'synced', 20), 'boss in a browser without the extension')
        e = open_(ctx); until(lambda: sync_status(e) == 'synced', 15)
        u = add(e, 'Home'); once(e, boss, u, 'in the second dashboard')
        for k in range(3):  # (the first closed as the change is made)
            u = add(e); d.close(); once(e, boss, u, f'in the second dashboard, the first closing just then ({k + 1})')
            d, e = e, open_(ctx); until(lambda: sync_status(e) == 'synced', 15)
        u = add(d, 'Home'); d.close(); once(e, boss, u, 'in the first, closing just then')
        # (both opened with no hub: each one's)
        e.close(); ctx.route(f'{HUB}/**', silent)
        d, e = open_(ctx), open_(ctx); u = add(d, 'Home'); v = add(e, 'Home'); d.wait_for_timeout(400); d.close(); e.close(); ctx.unroute(f'{HUB}/**')
        d, e = open_(ctx), open_(ctx)
        once(d, boss, u, 'two with no hub: the first\'s'); once(d, boss, v, 'the second\'s')
        e.close()

        # ---------- signed out before it was sent ----------
        ctx.route(f'{SRV}/api/tabcat/sync/**', gone)
        u = add(d, 'Home'); d.wait_for_timeout(600); d.close()
        ctx.route(f'{HUB}/**', silent); d = open_(ctx); v = add(d, 'Home'); d.wait_for_timeout(300); d.close(); ctx.unroute(f'{HUB}/**')
        h = ctx.new_page(); h.goto(f'{HUB}/hub/'); h.evaluate("for (const k of Object.keys(localStorage)) if (k.startsWith('corecat.hub.')) localStorage.removeItem(k)"); h.close()
        d = open_(ctx); until(lambda: 'My Workspace' in names(doc(d)), 10)
        check(not any(i in json.dumps(doc(d)) for i in (u, v)), 'signed out: the account\'s gone from here')
        ctx.unroute(f'{SRV}/api/tabcat/sync/**')
        until(lambda: d.locator('#btn-account').count() == 1, 15)
        d.click('#btn-account'); d.click('#account-connect'); d.wait_for_url(lambda x: x.startswith(f'{HUB}/connect/')); d.wait_for_load_state('load'); d.fill('#server', SRV); d.click('button')
        # (signed in on the server still: picked there)
        until(lambda: d.url.startswith(SRV), 15); d.wait_for_selector('#choose:not([hidden]), #pick', timeout=15000); d.wait_for_timeout(500)
        d.locator('button:visible, a:visible').filter(has_text='boss').first.click()
        until(lambda: d.url.startswith(URL) or d.locator('#go').is_visible(), 10)
        if not d.url.startswith(URL): d.click('#go')
        d.wait_for_url(lambda x: x.startswith(URL), timeout=15000); d.wait_for_selector('[data-ready]', timeout=30000)
        for i, how in ((u, 'made with the server away, signed out, back'), (v, 'made with the hub away, signed out, back')):
            once(d, boss, i, how); check(i in json.dumps(doc(d)['workspaces']), f'{how}: here too')
        check(not d.errors, f'no page errors ({d.errors})')
        ctx.close()

        # ---------- while the first connect is done ----------
        ctx, sw, _ = launch(p, dashboard=False); use_hub(ctx)
        d = open_(ctx); until(lambda: d.locator('#btn-account').count() == 1, 15)
        # (the account's data slow to come, the untouched starter board here: something saved meanwhile)
        waiting = []; ctx.route(f'{SRV}/api/tabcat/sync/state', hold)
        connect(d, sw, 'ann')
        until(lambda: waiting, 5); u = saved(sw, 'meanwhile'); until(lambda: u in json.dumps(doc(d)['workspaces']), 5)
        [r.continue_() for r in waiting]; ctx.unroute(f'{SRV}/api/tabcat/sync/state', hold)
        check(until(lambda: d.locator('#first-connect').is_visible(), 15), 'saved as the account\'s data was coming: asked what to do, not let go')
        v = saved(sw, 'while asked'); until(lambda: v in json.dumps(doc(d)['workspaces']), 5)
        d.click('#first-connect label:has(input[value="import"])'); d.click('#choice-ok')
        for i, how in ((u, 'saved as it was coming, imported'), (v, 'saved while it was asked, imported')): once(d, ann, i, how)
        ctx.close()
        ctx, sw, _ = launch(p, dashboard=False); use_hub(ctx)  # (an account with nothing yet, the copy that starts it slow)
        d = open_(ctx); until(lambda: d.locator('#btn-account').count() == 1, 15)
        waiting = []; ctx.route(f'{SRV}/api/tabcat/sync/snapshot', hold)
        connect(d, sw, 'newcomer')
        until(lambda: waiting, 5); u = saved(sw, 'starting'); until(lambda: u in json.dumps(doc(d)['workspaces']), 5)
        [r.continue_() for r in waiting]; ctx.unroute(f'{SRV}/api/tabcat/sync/snapshot', hold)
        once(d, new, u, 'saved as a new account began')
        check(not d.errors, f'no page errors ({d.errors})')
        ctx.close()
finally:
    srv.stop()
done()
