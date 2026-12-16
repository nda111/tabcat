"""A browser's first opening, signed in (nothing of tabcat's here yet): the account's board is the first one shown, all of it at once, the
shared workspaces too, the loading circle till then; the starter board not for a frame. Watched frame by frame, with answers slow in
coming: the hub's, the account's data's, a share's. Not signed in: the starter board, once the hub has said so. The hub or the server
not answering, or refusing: the starter board after a few seconds, said why, and the account's once it can be had. An account with
nothing yet starts from the starter board; nothing of it goes to one that has data. Two dashboards at once; opened again: at once, from
what's here, the server silent or not."""
import json
from server import *

BOSS = [W('First', [C('A', [G('Ga', [L('a1'), L('a2')])])]), W('Last', [C('Z', [G('Gz', [L('z1')])])])]
TEAMS = {n: W(n, [C('T', [G('Gt', [L(f'{n}-1'), L(f'{n}-2')])])]) for n in ('Team1', 'Team2')}
ALL = ['First', 'Last', 'Team1', 'Team2']
STARTER = 'My Workspace'
# (each frame that differs from the one before: when, whether the dashboard is drawn, the circle there, its workspaces, its links)
WATCH = """(() => { if (window.top !== window) return
  window.seen = []; let last = ''
  const look = () => {
    const f = { ready: !!document.querySelector('[data-ready]'), circle: !!document.querySelector('.corecat-loading'),
      ws: [...document.querySelectorAll('#ws-list .ws-item:not(.ws-trash) .name')].filter((e) => !e.closest('[data-leaving]')).map((e) => e.textContent), text: document.body?.innerText ?? '' }
    const s = JSON.stringify([f.ready, f.circle, f.ws, f.text])
    if (s !== last) { last = s; window.seen.push({ at: Math.round(performance.now()), ...f }) }
    requestAnimationFrame(look)
  }
  look() })()"""
shown = lambda d: [w['name'] for w in doc(d)['workspaces'] if not w.get('stub')]
seen = lambda d: d.evaluate('window.seen')
KV = lambda key: f"""new Promise((ok) => {{ const r = indexedDB.open('tabcat'); r.onsuccess = () => {{ const q = r.result.transaction('kv').objectStore('kv').get('{key}'); q.onsuccess = () => ok(q.result ?? null) }} }})"""
NOT_YET = 'Your account’s data isn’t here yet'


def later(ms):
    """Answered so much later"""
    return lambda r: (time.sleep(ms / 1000), r.continue_())


def empty(ctx):
    """tabcat's own data in this browser gone, as if it had never been opened here (the hub's connection is the hub's: still there)"""
    d = ctx.new_page(); d.goto(URL + 'manifest.webmanifest')
    d.evaluate("""new Promise((ok, no) => { for (const k of Object.keys(localStorage)) if (k !== 'tabcat:hub') localStorage.removeItem(k)
      const r = indexedDB.deleteDatabase('tabcat'); r.onsuccess = ok; r.onblocked = no })""")
    d.close()


def browser(p, who=None):
    """A browser never used for tabcat, signed in (as `who`) or not"""
    ctx, _, _ = launch(p, dashboard=False, extension=False)
    use_hub(ctx)
    if who:
        d = ctx.new_page(); d.goto(URL); d.wait_for_selector('[data-ready]')
        until(lambda: d.locator('#btn-account').count() == 1, 15)
        connect(d, None, who)
        check(until(lambda: sync_status(d) == 'synced', 20), f'{who} signed in here')
        d.close()
        empty(ctx)
    ctx.add_init_script(WATCH)
    return ctx


def open_(ctx, wait='[data-ready]'):
    d = ctx.new_page(); d.errors = []; d.on('pageerror', lambda e: d.errors.append(str(e)))
    d.goto(URL, wait_until='commit')
    if wait: d.wait_for_selector(wait, timeout=20000)
    return d


def whole_at_once(d, what, want=ALL):
    """The first board drawn is the account's, all of it, and nothing else before or after"""
    d.wait_for_timeout(1500)
    fs = seen(d)
    drawn = [f for f in fs if f['ready']]
    check(bool(drawn) and sorted(drawn[0]['ws']) == sorted(want), f"{what}: the first board drawn is all of the account's ({drawn[0]['ws'] if drawn else None}, {drawn[0]['at'] if drawn else None} ms)")
    check(all(sorted(f['ws']) == sorted(want) for f in drawn), f"{what}: and stays so ({[(f['at'], f['ws']) for f in drawn][:6]})")
    check(not any(STARTER in f['text'] or 'Wikipedia' in f['text'] for f in fs), f'{what}: the starter board not for a frame')
    check(any(f['circle'] for f in fs if not f['ready']), f'{what}: the circle till then')
    check(sorted(shown(d)) == sorted(want) and not d.errors, f'{what}: the data here ({shown(d)}, {d.errors})')


srv = Server().start()
boss = srv.user('boss'); seed(boss, BOSS)
ann = srv.user('ann'); seed(ann, [W('AnnHome', [C('H', [G('Gh', [L('h1')])])])])
new = srv.user('newcomer')
shares = {}
for n, w in TEAMS.items():  # (ann's, shared with boss)
    shares[n] = ann.post('/api/tabcat/sync/shares', json={'root': w['id'], 'body': {'workspaces': [w], 'trash': [], 'look': {}}}).json()['id']
    ann.post(f'/api/tabcat/shares/{shares[n]}/invites', json={'username': 'boss', 'role': 'editor'}).raise_for_status()
    mid = until(lambda: next((m['id'] for m in boss.get('/api/tabcat/mail').json()['mail'] if m['kind'] == 'invite' and m['answer'] is None), None), 10)
    boss.post(f'/api/tabcat/mail/{mid}/answer', json={'accept': True}).raise_for_status()
serve(site='web')
serve_hub()
untouched = lambda: not any(x in json.dumps(state(boss)) for x in (STARTER, 'Wikipedia'))
try:
    with sync_playwright() as p:
        # ---------- signed in ----------
        ctx = browser(p, 'boss')
        d = open_(ctx); whole_at_once(d, 'signed in'); d.close()
        # (opened again: at once, from what's here, whatever the server does)
        d = open_(ctx); whole_at_once(d, 'opened again')
        quick = next(f['at'] for f in seen(d) if f['ready']); d.close()
        ctx.route(f'{SRV}/**', lambda r: None)
        d = open_(ctx); at = next(f['at'] for f in seen(d) if f['ready'])
        check(sorted(seen(d)[-1]['ws']) == sorted(ALL) and at < 2500, f'opened again, the server silent: the board here, as before ({at} ms, {quick} ms with it)')
        d.close(); ctx.unroute(f'{SRV}/**')
        # two at once
        empty(ctx)
        d, e = open_(ctx, None), open_(ctx, None)
        for x in (d, e): x.wait_for_selector('[data-ready]', timeout=20000)
        for x, n in ((d, 'one of two at once'), (e, 'the other')): whole_at_once(x, n)
        d.close(); e.close()

        # ---------- slow answers ----------
        for what, where, ms in (('the hub slow', f'{HUB}/hub/', 1500), ("the account's data slow", f'{SRV}/api/tabcat/sync/state', 1800), ('who it is slow', f'{SRV}/api/core/me', 500),
                                ('the list of shares slow', f'{SRV}/api/tabcat/sync/shares', 700), ('a share slow', f"{SRV}/api/tabcat/sync/shares/{shares['Team2']}/state", 1500)):
            empty(ctx)
            asked = []
            how = (lambda wait: lambda r: (asked.append(1), wait(r)))(later(ms))
            ctx.route(where, how)
            d = open_(ctx); whole_at_once(d, what)
            at = next(f['at'] for f in seen(d) if f['ready'])
            check(bool(asked) and at >= ms, f'{what}: waited for ({at} ms)')
            d.close(); ctx.unroute(where, how)
        check(untouched(), 'nothing of the starter board sent to the account')

        # ---------- the server not there ----------
        for what, how, least, most in (('refusing', lambda r: r.fulfill(status=503, json={'detail': 'not now'}, headers={'Access-Control-Allow-Origin': HUB}), 0, 4000), ('never answering', lambda r: None, 5000, 9500)):
            empty(ctx)
            ctx.route(f'{SRV}/api/tabcat/sync/**', how)
            d = open_(ctx); at = next(f['at'] for f in seen(d) if f['ready'])
            check(least <= at < most and shown(d) == [STARTER], f'the server {what}: what there is, after a while ({at} ms)')
            check(until(lambda: d.get_by_text(NOT_YET).count() == 1, 3), 'and said why')
            ctx.unroute(f'{SRV}/api/tabcat/sync/**')
            check(until(lambda: sorted(shown(d)) == sorted(ALL), 45), f"the server back: the account's in its place ({shown(d)})")
            check(d.locator('#first-connect').count() == 0 and untouched(), 'nothing asked, nothing of the starter board sent')
            d.close()
        ctx.close()

        # ---------- not signed in ----------
        ctx = browser(p)
        d = open_(ctx)
        check(shown(d) == [STARTER], 'not signed in: the starter board')
        print('  at', next(f['at'] for f in seen(d) if f['ready']), 'ms', flush=True)
        ctx.close()
        ctx = browser(p); ctx.route(f'{HUB}/hub/', later(1500))
        d = open_(ctx); fs = seen(d); at = next(f['at'] for f in fs if f['ready'])
        check(1500 <= at < 3500 and not any(STARTER in f['text'] for f in fs if not f['ready']) and any(f['circle'] for f in fs if not f['ready']), f"not known yet (the hub slow): the circle, then the starter board ({at} ms)")
        check(d.get_by_text(NOT_YET).count() == 0, 'and nothing said of an account')
        ctx.close()

        # ---------- the hub not there ----------
        for what, how, most in (('refused', lambda r: r.abort(), 5500), ('never answering', lambda r: None, 5500)):
            ctx = browser(p); ctx.route(f'{HUB}/**', how)
            d = open_(ctx); at = next(f['at'] for f in seen(d) if f['ready'])
            check(at < most and shown(d) == [STARTER], f'the hub {what}: the starter board, not a circle for ever ({at} ms)')
            check(d.locator('.cat-add').is_visible(), 'and it can be used')
            ctx.close()

        # ---------- an account with nothing yet ----------
        ctx = browser(p)
        d = open_(ctx); until(lambda: d.locator('#btn-account').count() == 1, 15)
        connect(d, None, 'newcomer')
        check(until(lambda: sync_status(d) == 'synced', 20) and shown(d) == [STARTER] and names(server_doc(new)) == [STARTER], "an account with nothing yet: starts from the starter board, as before")
        ctx.close()
finally:
    srv.stop()
done()
