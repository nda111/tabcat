"""What's in a browser and never reached the server (missed before 2.1: data/missed.ts), offered in a list, only what's picked sent. Its
data here is put in this browser's own copy, as the fault left it. For certain (the server still has every change): all picked; a thing
deleted in another browser, kept here by a move that was missed, never in it. Not for certain (the first changes gone): none picked, said
why. A shared workspace's: apart, not picked, who'd see it. Sent: in the other browser, at its place, with what it was in; the rest stays,
not asked about again, in Settings. Closed without a word: asked at the next opening. Its place gone: says where it goes. A browser closed
so long that it takes the whole copy: in the list still. Before disconnecting: how many, a file, on without them, or not (the one in
focus). Signed out elsewhere: kept for that account alone, in the list once it's back."""
import json, pathlib, sqlite3
from server import *

SHOT = SHOTS / 'missed'; SHOT.mkdir(parents=True, exist_ok=True)
KV = lambda key: f"""new Promise((ok) => {{ const r = indexedDB.open('tabcat'); r.onsuccess = () => {{ const q = r.result.transaction('kv').objectStore('kv').get('{key}'); q.onsuccess = () => ok(q.result ?? null) }} }})"""
# (the fault: the doc here changed with nothing told; and no look taken yet)
FAULT = """([add, move, seq]) => new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => {
  const tx = r.result.transaction('kv', 'readwrite'), s = tx.objectStore('kv'), q = s.get('doc')
  q.onsuccess = () => {
    const d = q.result
    const find = (l, id, up) => { for (const n of l) { if (n.id === id) return [n, l, up]; for (const k of ['categories', 'groups', 'items']) { const x = n[k] && find(n[k], id, n); if (x) return x } } return null }
    const kids = (n) => n.categories ?? n.groups ?? n.items
    for (const [to, n] of add) kids(find(d.workspaces, to)[0]).push(n)
    for (const [id, to] of move) { const [n, l] = find(d.workspaces, id); l.splice(l.indexOf(n), 1); kids(find(d.workspaces, to)[0]).push(n) }
    s.put(d, 'doc')
    const k = s.getAllKeys(); k.onsuccess = () => { for (const x of k.result) if (String(x).startsWith('missed:')) s.delete(x) }
    if (seq != null) { const e = s.get('sync:kept'); e.onsuccess = () => s.put({ ...e.result, seq }, 'sync:kept') }
  }
  tx.oncomplete = () => { r.result.close(); ok() } } })"""
srv = Server().start()
boss = srv.user('boss'); seed(boss, [W('Home', [C('General', [G('Inbox', [L('h1')]), G('Old', [L('r1'), L('r2')])])])])
ann = srv.user('ann'); seed(ann, [W('AnnHome', [C('A', [G('Ag', [L('a1')])])])])
share = ann.post('/api/tabcat/sync/shares', json={'root': 'Team', 'body': {'workspaces': [W('Team', [C('T', [G('Tg', [L('t1')])])])], 'trash': [], 'look': {}}}).json()['id']
ann.post(f'/api/tabcat/shares/{share}/invites', json={'username': 'boss', 'role': 'editor'}).raise_for_status()
mid = until(lambda: next((m['id'] for m in boss.get('/api/tabcat/mail').json()['mail'] if m['kind'] == 'invite' and m['answer'] is None), None), 10)
boss.post(f'/api/tabcat/mail/{mid}/answer', json={'accept': True}).raise_for_status()
BOSS = boss.get('/api/core/me').json()['id']
serve(site='web')
serve_hub()
n_op = [0]


def push(*steps):
    """Changes made in another browser of boss's"""
    n_op[0] += 1
    boss.post('/api/tabcat/sync/ops', json={'device': 'other', 'ops': [{'id': f'other-{n_op[0]}', 'body': {'v': 1, 'ops': list(steps)}}]}).raise_for_status()


def forget_changes(body):
    """The server's record as it is once another browser has sent its whole copy and the changes before it were let go"""
    head = boss.get('/api/tabcat/sync/state').json()['head']
    boss.put('/api/tabcat/sync/snapshot', json={'seq': head, 'body': body}).raise_for_status()
    q = sqlite3.connect(next(pathlib.Path(srv.data).glob('*.db')), timeout=10); q.execute("delete from sync_ops where user_id = ? and app = 'tabcat' and seq < ?", (BOSS, head)); q.commit(); q.close()


def onsrv():
    """All the server has of boss's own (its database read here: asked as often as this, it'd refuse)"""
    q = sqlite3.connect(f"file:{next(pathlib.Path(srv.data).glob('*.db'))}?mode=ro", uri=True)
    try: return ''.join(r[0] for t in ('ops', 'snapshots') for r in q.execute(f"select body from sync_{t} where user_id = ? and app = 'tabcat'", (BOSS,)))
    finally: q.close()


def open_(ctx, wait=True):
    d = ctx.new_page(); d.errors = []; d.on('pageerror', lambda e: d.errors.append(str(e)))
    d.goto(URL, wait_until='commit'); d.wait_for_selector('[data-ready]', timeout=20000)
    if wait: until(lambda: sync_status(d) == 'synced', 20)
    return d


def fault(ctx, add=(), move=(), seq=None):
    d = ctx.new_page(); d.goto(URL + 'manifest.webmanifest'); d.evaluate(FAULT, [list(add), list(move), seq]); d.close()


def browser(p, who, **o):
    ctx, _, _ = launch(p, dashboard=False, extension=False, **o); use_hub(ctx)
    d = open_(ctx, False); until(lambda: d.locator('#btn-account').count() == 1, 15)
    connect(d, None, who); check(until(lambda: sync_status(d) == 'synced', 20), f'{who} signed in'); d.wait_for_timeout(800); d.close()
    return ctx


asked = lambda d, ms=8: until(lambda: d.locator('#missed').is_visible(), ms)
rows = lambda d: {r.get_attribute('data-id'): r.locator('[role=checkbox]').get_attribute('data-state') == 'checked' for r in d.locator('#missed .missed-row').all()}
pick = lambda d, i: d.click(f'#missed .missed-row[data-id="{i}"] label')
here = lambda d: json.dumps(doc(d)['workspaces'])
gone = lambda d: until(lambda: d.locator('#missed').count() == 0, 5)


def where(d, i):
    """The ids it's in, from its workspace down"""
    def go(l, up):
        for n in l:
            if n['id'] == i: return up
            for k in ('categories', 'groups', 'items'):
                r = go(n.get(k) or [], [*up, n['id']])
                if r: return r
    return go(doc(d)['workspaces'], [])


def settings_list(d):
    d.click('#side-settings'); d.wait_for_timeout(600)
    n = d.locator('#btn-missed').count()
    if not n: d.keyboard.press('Escape'); d.wait_for_timeout(400); return False
    d.locator('#btn-missed').scroll_into_view_if_needed(); d.click('#btn-missed'); asked(d); d.wait_for_timeout(500)
    return True


try:
    with sync_playwright() as p:
        A = browser(p, 'boss'); B = browser(p, 'boss')
        d = open_(A); d.wait_for_timeout(2500)
        check(not d.locator('#missed').count() and not settings_list(d), 'nothing missed: nothing asked, nothing in Settings')
        d.close()

        # ---------- for certain ----------
        fault(A, [('Inbox', L('m1')), ('Home', C('Mc', [G('Mg', [L('m2'), L('m3')]), G('Empty', [])])), ('Tg', L('ms')), ('Old', L('mp'))], [('r1', 'Inbox')])
        push({'o': 'del', 'id': 'Old'})  # (and r1 with it, as far as the other browser knows)
        b = open_(B); d = open_(A)
        check(asked(d), 'asked by itself, once in step')
        d.wait_for_timeout(700); d.screenshot(path=str(SHOT / 'certain-en.png'))
        got = rows(d)
        check(got == {'m1': True, 'm2': True, 'm3': True, 'mp': True, 'Empty': True, 'ms': False}, f'all picked but the shared workspace\'s; not r1, deleted in another browser ({got})')
        check('"r1"' in here(d), '(r1 is here still)')
        text = d.inner_text('#missed')
        check('6 things in this browser' in text and 'Home › General › Inbox' in text and 'Home › Mc › Mg' in text, f'how many, and where each is ({text[:300]!r})')
        check('may be links you deleted' not in text and 'shared workspace “Team”' in text and '2 people' in text, 'nothing uncertain said; the shared one apart, with who would see it')
        gos = d.inner_text('#missed .missed-row[data-id="mp"]'); check('"mp"' not in here(d) and 'Its place is gone; it goes to Home › General › Inbox' in gos, f'one whose group was deleted in another browser: gone from the board with it, says where it goes ({gos!r})')
        d.keyboard.press('Escape'); gone(d); d.wait_for_timeout(1800)
        check(not d.locator('#missed').count(), 'closed: not asked again in this page'); d.reload(); d.wait_for_selector('[data-ready]')
        check(asked(d, 12), 'at the next opening: asked again'); d.wait_for_timeout(500)
        pick(d, 'm3'); d.click('#missed-send'); gone(d)
        check(until(lambda: all(f'"{i}"' in here(b) for i in ('m1', 'm2', 'Mc', 'Mg', 'Empty')), 10), 'sent: in the other browser, with what they were in')
        check(where(b, 'm2') == ['Home', 'Mc', 'Mg'] and where(b, 'm1') == ['Home', 'General', 'Inbox'], f'at their places ({where(b, "m2")}, {where(b, "m1")})')
        check(where(b, 'mp') == where(d, 'mp') == ['Home', 'General', 'Inbox'], f'the one whose place was gone: where it said, in both ({where(b, "mp")}, {where(d, "mp")})')
        d.wait_for_timeout(1500)
        check(not any(f'"{i}"' in here(b) for i in ('m3', 'r1')) and '"m3"' not in onsrv() and '"ms"' not in here(b), 'only what was picked: not the rest, nor r1')
        check('"m3"' in here(d) and '"ms"' in here(d), 'the rest here still')
        d.reload(); d.wait_for_selector('[data-ready]'); until(lambda: sync_status(d) == 'synced', 15); d.wait_for_timeout(3000)
        check(not d.locator('#missed').count(), 'not asked about again')
        check(settings_list(d) and set(rows(d)) == {'m3', 'ms'} and not any(rows(d).values()), f'in Settings still, none picked ({rows(d)})')
        pick(d, 'ms'); d.click('#missed-send'); gone(d)
        check(until(lambda: '"ms"' in here(b), 10) and '"ms"' in json.dumps(ann.get(f'/api/tabcat/sync/shares/{share}/state').json()), 'the shared workspace\'s, picked: sent to it')
        # (deleted here: off the list)
        settings_list(d); pick(d, 'm3'); d.click('#missed-send'); gone(d); check(until(lambda: '"m3"' in here(b), 10), 'the last one too')
        check(not settings_list(d), 'none left: gone from Settings')
        check(not d.errors, f'no page errors ({d.errors})'); d.close()

        # ---------- not for certain ----------
        fault(A, [('Inbox', L('u1')), ('Inbox', L('u2')), ('Mg', L('u3'))], [('m3', 'Inbox')])
        push({'o': 'del', 'id': 'm3'}); body = server_doc(boss); b.close()
        body['workspaces'] = [w for w in doc(open_(B))['workspaces'] if not w.get('share')] + [{'id': 'Team', 'type': 'workspace', 'share': share}]
        [x.close() for x in B.pages]
        forget_changes(body)
        # (m3 is deleted before this browser's here again: it goes with that; kept here by the fault alone)
        fault(A, [('Inbox', L('m3b'))])
        d = open_(A, False); d.set_viewport_size({'width': 390, 'height': 844})
        check(asked(d, 15), 'the first changes gone: asked'); d.wait_for_timeout(700)
        got, text = rows(d), d.inner_text('#missed')
        check({'u1', 'u2', 'u3', 'm3b'} <= set(got) and not any(got.values()), f'none picked ({got})')
        check('Some of these may be links you deleted in another browser. Pick the ones you want to keep.' in text, 'and says why')
        check(d.locator('#missed-send').is_disabled(), 'nothing picked: nothing to send')
        box = d.locator('#missed').bounding_box(); check(box['x'] >= 0 and box['x'] + box['width'] <= 390, f'on a phone, within the screen ({box})')
        d.screenshot(path=str(SHOT / 'unsure-phone-en.png'))
        pick(d, 'u1'); d.click('#missed-send'); gone(d); d.set_viewport_size({'width': 1400, 'height': 860})
        b = open_(B); check(until(lambda: '"u1"' in here(b), 10) and '"u2"' not in here(b), 'the one picked sent, no other'); b.close()
        check(settings_list(d) and 'u2' in rows(d), 'the rest in Settings'); d.click('#missed-later'); gone(d); d.close()

        # ---------- closed so long that the whole copy is taken ----------
        time.sleep(61)  # (so many openings in a minute: the server would turn the next away for a while)
        fault(A, [('Mg', L('v1'))], seq=1)
        push({'o': 'del', 'id': 'Mc'}); st = boss.get('/api/tabcat/sync/state').json()
        x = doc(open_(B)); until(lambda: '"Mc"' not in json.dumps(doc(B.pages[-1])['workspaces']), 10); x = doc(B.pages[-1]); [g.close() for g in B.pages]
        forget_changes({'workspaces': [w for w in x['workspaces'] if not w.get('share')] + [{'id': 'Team', 'type': 'workspace', 'share': share}], 'trash': [], 'look': {}})
        d = open_(A, False); check(asked(d, 15), 'taken the whole copy: asked'); d.wait_for_timeout(600)
        check('"v1"' not in here(d) and 'v1' in rows(d), f'gone from the board, in the list ({list(rows(d))})')
        d.screenshot(path=str(SHOT / 'whole-copy-en.png'))
        pick(d, 'v1'); d.click('#missed-send'); gone(d)
        check(until(lambda: where(d, 'v1') == ['Home', 'Mc', 'Mg'], 5), f'sent: back here, in what it was in ({where(d, "v1")})')
        b = open_(B); check(until(lambda: where(b, 'v1') == ['Home', 'Mc', 'Mg'], 10) and '"u3"' not in here(b), 'and in the other browser, nothing else with it'); b.close()
        check(not d.errors, f'no page errors ({d.errors})')

        # ---------- before disconnecting ----------
        left = d.evaluate("() => 0") or len([1])  # (u2 and the others said no to, still here)
        d.click('#btn-account'); until(lambda: d.locator('#account-disconnect').is_visible(), 10); d.wait_for_timeout(500)
        d.click('#account-disconnect')
        check(until(lambda: d.locator('#leaving').is_visible(), 5), 'disconnecting with such things here: asked'); d.wait_for_timeout(500); d.screenshot(path=str(SHOT / 'leaving-en.png'))
        check('aren’t on your server' in d.inner_text('#leaving') and d.evaluate("document.activeElement?.id") == 'leaving-cancel', f"how many; Cancel the one in focus ({d.evaluate('document.activeElement?.id')})")
        with d.expect_download() as dl: d.click('#leaving-export')
        f = json.loads(pathlib.Path(dl.value.path()).read_text()); s = json.dumps(f['workspaces'])
        check(f['kind'] == 'data' and '"u2"' in s and '"m3b"' in s and '"h1"' not in s and '"u1"' not in s, f'the file: them, in what they were in, nothing else ({s[:200]})')
        d.keyboard.press('Enter') if d.evaluate("document.activeElement?.id") == 'leaving-cancel' else d.click('#leaving-cancel')
        check(until(lambda: d.locator('#leaving').count() == 0, 5) and d.get_attribute('#btn-account', 'data-connected') is not None, 'Cancel: connected still')
        d.click('#account-switch'); check(until(lambda: d.locator('#leaving').is_visible(), 5), 'switching account: asked too'); d.wait_for_timeout(400); d.screenshot(path=str(SHOT / 'switching-en.png'))
        d.click('#leaving-cancel'); until(lambda: d.locator('#leaving').count() == 0, 5); d.wait_for_timeout(500)
        check(d.url.startswith(URL), 'Cancel: here still')

        # ---------- signed out elsewhere, with nothing asked ----------
        d.close(); h = A.new_page(); h.goto(f'{HUB}/hub/'); h.evaluate("for (const k of Object.keys(localStorage)) if (k.startsWith('corecat.hub.')) localStorage.removeItem(k)"); h.close()
        d = open_(A, False); until(lambda: 'My Workspace' in names(doc(d)), 10); d.wait_for_timeout(1500)
        check('"u2"' not in here(d) and not d.locator('#missed').count() and not settings_list(d), 'signed out elsewhere: gone from the board, nothing shown')
        key = d.evaluate("new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const s = r.result.transaction('kv').objectStore('kv'); const k = s.getAllKeys(); k.onsuccess = () => ok(k.result.filter((x) => x.startsWith('missed:'))) } })")
        keptrec = d.evaluate(KV(key[0])) if key else {}
        check(len(key) == 1 and {'u2', 'm3b'} <= {i['id'] for i in keptrec['items']} and '"h1"' not in json.dumps(keptrec), f'kept under the account, those alone ({key})')
        A.clear_cookies()
        connect(d, None, 'ann'); check(until(lambda: sync_status(d) == 'synced', 20), 'ann signs in'); d.wait_for_timeout(2500)
        check(not d.locator('#missed').count() and not settings_list(d) and '"u2"' not in here(d), 'she sees nothing of them')
        d.close(); h = A.new_page(); h.goto(f'{HUB}/hub/'); h.evaluate("for (const k of Object.keys(localStorage)) if (k.startsWith('corecat.hub.')) localStorage.removeItem(k)"); h.close(); A.clear_cookies()
        d = open_(A, False); until(lambda: d.locator('#btn-account').count() == 1, 15); connect(d, None, 'boss'); until(lambda: sync_status(d) == 'synced', 20); d.wait_for_timeout(800)
        check(settings_list(d) and 'u2' in rows(d), f'boss back: in the list ({rows(d)})')
        pick(d, 'u2'); d.click('#missed-send'); gone(d); check(until(lambda: where(d, 'u2') == ['Home', 'General', 'Inbox'] and '"u2"' in onsrv(), 10), 'and sent, back on the board')

        # ---------- on without them ----------
        d.click('#btn-account'); until(lambda: d.locator('#account-disconnect').is_visible(), 10); d.wait_for_timeout(500); d.click('#account-disconnect'); until(lambda: d.locator('#leaving').is_visible(), 5); d.wait_for_timeout(400)
        d.click('#leaving-go'); check(until(lambda: d.get_attribute('#btn-account', 'data-connected') is None, 15), 'on without them: disconnected'); d.wait_for_timeout(1500)
        key = d.evaluate("new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const s = r.result.transaction('kv').objectStore('kv'); const k = s.getAllKeys(); k.onsuccess = () => ok(k.result.filter((x) => x.startsWith('missed:'))) } })")
        check(key == [], f'and nothing of them kept ({key})'); check(not d.errors, f'no page errors ({d.errors})')
        A.close()

        # ---------- Korean, a phone; dark ----------
        fault(B, [('Inbox', {**L('k1'), 'name': '논문 읽기 목록'}), ('Inbox', {**L('k2'), 'name': '회의 자료'}), ('Tg', {**L('k3'), 'name': '같이 볼 링크'})])
        d = B.new_page(); d.add_init_script("Object.defineProperty(navigator, 'language', { get: () => 'ko-KR' })"); d.goto(URL); check(asked(d, 20), 'in Korean: asked'); d.wait_for_timeout(700)
        check('이 브라우저에 서버로 가지 않은 링크가 3개 있습니다' in d.inner_text('#missed') and '다른 브라우저에서 지운 링크가 섞여 있을 수 있습니다. 남길 것만 골라 주세요.' in d.inner_text('#missed'), d.inner_text('#missed')[:200])
        d.screenshot(path=str(SHOT / 'ko.png')); d.set_viewport_size({'width': 390, 'height': 844}); d.evaluate("document.documentElement.dataset.theme = 'dark'"); d.wait_for_timeout(500); d.screenshot(path=str(SHOT / 'ko-phone-dark.png'))
        wide = d.evaluate("[...document.querySelectorAll('#missed *')].filter((e) => e.getBoundingClientRect().right > 391).length"); check(wide == 0, f'nothing past the edge ({wide})')
        B.close()
finally:
    srv.stop()
done()
