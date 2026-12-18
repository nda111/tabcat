"""The board without waiting for a 1.x extension that isn't there, and nobody's 1.x data lost, put in twice or overwritten by the starter
board. A stand-in for 1.x's bridge in the page (its messages as 1.x's content.js has them; the real extension: test_upgrade_1x.py), which
answers so many ms after it's asked: at once (its board the first one shown), late (the starter board untouched: 1.x's in its place;
changed meanwhile: beside it; the page closed before the answer: taken the next time), in two dashboards at once, its data slow to come;
and with an account: heard of as the dashboard opens, 1.x's is this browser's data in the first connect's question; come after the
account's data, it's kept aside."""
import json
from server import *

OLD = [W('Home1x', [C('Work', [G('Papers', [L('l1'), F('f1', [L('l2')])])])]), W('Side1x', [C('Misc', [G('Links', [L('l3')])])])]
TRASH = [{'id': 't1', 'node': L('l9'), 'parentId': 'Papers', 'index': 0, 'trail': [], 'deletedAt': int(time.time() * 1000) - 86400000}]
SETTINGS = {'theme': 'dark', 'columns': 4, 'pinnedDashboard': False}
THEIRS = [W('Account', [C('General', [G('Inbox', [L('a1')])])])]
STANDIN = """(() => {
  if (window.top !== window || location.origin !== '%s') return
  const at = localStorage.getItem('1x'); if (at == null) return
  const say = (m) => window.postMessage({ source: 'tabcat-ext', ...m }, location.origin)
  const data = { getState: %s, getSettings: %s, getTrash: %s }
  addEventListener('message', (e) => {
    if (e.source !== window || e.data?.source !== 'tabcat-page') return
    if (e.data.cmd === 'hello') return void setTimeout(() => say({ event: 'ready', data: { version: '1.2.0' } }), +at)
    setTimeout(() => say({ reply: e.data.id, result: data[e.data.cmd] }), +(localStorage.getItem('1x:data') ?? 0))
  })
})()""" % (URL.rstrip('/'), json.dumps({'version': 1, 'workspaces': OLD}), json.dumps(SETTINGS), json.dumps(TRASH))
# (when the board is first drawn, and the workspaces on it then)
FIRST = """(() => { if (window.top !== window) return
  const look = () => { const b = document.querySelector('[data-ready]'); if (b) window.first = { at: performance.now(), text: b.innerText }; else requestAnimationFrame(look) }
  look() })()"""
# (which of the two dialogs came, in order; and the look for the extension over: its last step, hello.json, answered)
CAME = """(() => { if (window.top !== window) return
  window.came = []; window.looked = false
  new MutationObserver(() => { for (const id of ['first-connect', 'ext-updating']) if (!came.includes(id) && document.getElementById(id)) came.push(id) }).observe(document, { childList: true, subtree: true })
  const f = window.fetch
  window.fetch = (u, o) => { const r = f(u, o); if (/^chrome-extension:.*hello\\.json/.test(String(u))) r.then(() => { looked = true }, () => { looked = true }); return r }
})()"""
KV = lambda key: f"""new Promise((ok) => {{ const r = indexedDB.open('tabcat'); r.onsuccess = () => {{ const q = r.result.transaction('kv').objectStore('kv').get('{key}'); q.onsuccess = () => ok(q.result ?? null) }} }})"""
shown = lambda d: [w['name'] for w in doc(d)['workspaces']]
BOTH = ['Home1x', 'Side1x']


def answers(ctx, at, data=None):
    """The stand-in answers after `at` ms from now on (None: no 1.x here), its data after `data` more"""
    d = ctx.new_page(); d.goto(URL + 'manifest.webmanifest')
    d.evaluate("([a, b]) => { for (const [k, v] of [['1x', a], ['1x:data', b]]) v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v) }", [at, data])
    d.close()


def browser(p, at=None, data=None, hub=False):
    ctx, _, _ = launch(p, dashboard=False, extension=False)
    if hub: use_hub(ctx)
    answers(ctx, at, data)
    ctx.add_init_script(STANDIN); ctx.add_init_script(FIRST); ctx.add_init_script(CAME)
    return ctx


def open_(ctx):
    d = ctx.new_page(); d.goto(URL); d.wait_for_selector('[data-ready]', timeout=15000)
    return d


def change(d):
    """A change of the person's: a category added to the starter workspace"""
    d.click('.cat-add')
    return until(lambda: len(doc(d)['workspaces'][0]['categories']) == 2)


def all_there(d, what):
    """1.x's, all of it and once"""
    got = doc(d)
    c = counts({'workspaces': [w for w in got['workspaces'] if w['name'].endswith('1x')]})
    check(c == {'workspace': 2, 'category': 2, 'group': 2, 'folder': 1, 'link': 3} and [e['id'] for e in got['trash']] == ['t1'], f'{what}: all of 1.x\'s, once ({c}, {shown(d)})')
    check(got['look']['theme'] == 'dark' and got['look']['columns'] == 4 and d.evaluate("JSON.parse(localStorage.getItem('tabcat:local')).pinnedDashboard") is False, f'{what}: its settings')
    check(until(lambda: d.evaluate(KV('legacy'))) and until(lambda: not d.evaluate(KV('legacy:asking'))) is True and not d.evaluate(KV('pristine')), f'{what}: noted as taken')


srv = Server().start()
srv.user('admin')
serve(site='web')
serve_hub()
try:
    with sync_playwright() as p:
        # ---------- no 1.x: no wait ----------
        ctx = browser(p)
        d = open_(ctx)
        at = d.evaluate('window.first.at')
        check(at < 1200, f'none here: the board without the wait ({at:.0f} ms)')
        check(d.evaluate(KV('pristine')) is True and len(shown(d)) == 1, 'the starter board')
        check(until(lambda: d.evaluate(KV('legacy:asking')) is None, 4), 'none answered: no longer asked about')
        # (put in later: the board untouched, 1.x's takes its place)
        answers(ctx, 0); d.reload(); d.wait_for_selector('[data-ready]')
        check(until(lambda: shown(d) == BOTH), f'1.x there the next time, the board untouched: in its place ({shown(d)})')
        ctx.close()

        # ---------- at once: the first board shown is 1.x's ----------
        ctx = browser(p, 5)
        d = open_(ctx)
        check('Home1x' in d.evaluate('window.first.text'), 'answered at once: the first board shown is 1.x\'s')
        all_there(d, 'at once')
        ctx.close()

        # ---------- late, the board untouched ----------
        for at, data in ((700, None), (2500, None), (5, 900)):
            ctx = browser(p, at, data)
            d = open_(ctx)
            check(until(lambda: shown(d) == BOTH), f'late ({at} ms, data {data or 0}): in the starter board\'s place ({shown(d)})')
            check(until(lambda: 'Home1x' in d.locator('#ws-list').inner_text()), 'on the board')
            all_there(d, f'late ({at}, {data or 0})')
            d.keyboard.press('Control+z'); d.wait_for_timeout(300)
            check(shown(d) == BOTH, 'Undo doesn\'t take it away')
            d.reload(); d.wait_for_selector('[data-ready]'); d.wait_for_timeout(at + 400)
            check(shown(d) == BOTH, f'opened again: not taken again ({shown(d)})')
            ctx.close()

        # ---------- late, the board changed meanwhile ----------
        ctx = browser(p, 1400)
        d = open_(ctx)
        check(change(d), 'the starter board changed before the answer')
        check(until(lambda: len(shown(d)) == 3), f'1.x\'s beside it ({shown(d)})')
        check(shown(d)[:2] == BOTH and len(doc(d)['workspaces'][2]['categories']) == 2, 'the change kept')
        all_there(d, 'changed meanwhile')
        d.reload(); d.wait_for_selector('[data-ready]'); d.wait_for_timeout(1800)
        check(len(shown(d)) == 3, f'opened again: not taken again ({shown(d)})')
        ctx.close()

        # ---------- changed, and the page closed before the answer ----------
        ctx = browser(p, 1400)
        d = open_(ctx)
        check(change(d) and not d.evaluate(KV('pristine')), 'changed')
        d.close()
        answers(ctx, 5)
        d = open_(ctx)
        check(until(lambda: shown(d)[:2] == BOTH and len(shown(d)) == 3), f'closed before the answer: taken the next time, the change kept ({shown(d)})')
        all_there(d, 'closed before')
        ctx.close()

        # ---------- two dashboards at once ----------
        ctx = browser(p, 1200)
        d, e = ctx.new_page(), ctx.new_page()
        d.goto(URL, wait_until='commit'); e.goto(URL, wait_until='commit')
        for x in (d, e): x.wait_for_selector('[data-ready]')
        check(until(lambda: shown(d) == BOTH), f'two at once ({shown(d)})')
        d.wait_for_timeout(1200)
        all_there(d, 'two at once')
        for x in (d, e): check(until(lambda: x.locator('.ws-item:not(.ws-trash)').count() == 2), f"both show it once ({x.locator('#ws-list').inner_text()!r})")
        ctx.close()

        # ---------- an account ----------
        def signed_in(name, at):
            """A browser signed in to an account with data, its own data gone (as if it had never opened tabcat), opened again"""
            c = srv.user(name); seed(c, THEIRS)
            ctx = browser(p, None, hub=True)
            d = open_(ctx)
            until(lambda: d.locator('#btn-account').count() == 1, 15)
            connect(d, None, name)
            check(until(lambda: shown(d) == ['Account'] and sync_status(d) == 'synced', 20), f'connected ({shown(d)})')
            d.close()
            answers(ctx, at)
            d = ctx.new_page(); d.goto(URL + 'manifest.webmanifest')
            d.evaluate("""new Promise((ok) => { for (const k of Object.keys(localStorage)) if (!/^1x|tabcat:hub/.test(k)) localStorage.removeItem(k)
              const r = indexedDB.deleteDatabase('tabcat'); r.onsuccess = ok })""")
            d.close()
            return c, ctx, open_(ctx)

        for at in (5, 350):
            c, ctx, d = signed_in(f'early{at}', at)
            ask = d.locator('#first-connect')
            check(until(lambda: ask.is_visible(), 15), f'1.x\'s heard ({at} ms) as a signed-in dashboard opens: asked what to do with both')
            check('2 workspaces, 3 links' in ask.inner_text() if until(lambda: '3 links' in ask.inner_text(), 2) else False, f'1.x\'s as this browser\'s data ({ask.inner_text()[:200]!r})')
            check(names(server_doc(c)) == ['Account'], 'the account\'s as it was')
            # (the word that 1.x's extension is updating waits for the answer. The page has asked all it waits on for that word: its
            # time is past, however fast the computer)
            check(until(lambda: d.evaluate('window.looked'), 15), 'the extension looked for, while the question is up')
            d.wait_for_timeout(400)
            check(d.locator('#ext-updating').count() == 0 and ask.is_visible(), 'the updating notice not there while the question is')
            if at == 5: d.click('#first-connect label:has(input[value="import"])'); d.click('#choice-ok')
            else: d.click('#choice-later')
            note = d.locator('#ext-updating')
            check(until(lambda: note.is_visible(), 10) and until(lambda: ask.count() == 0, 3), f'{"answered" if at == 5 else "put off"}: the notice comes then')
            order = d.evaluate('window.came')
            check(order == ['first-connect', 'ext-updating'], f'the question first, then the notice ({order})')
            d.click('#ext-updating-ok'); check(until(lambda: note.count() == 0, 3), 'OK closes it')
            if at != 5: ctx.close(); continue
            check(until(lambda: len(shown(d)) == 2 and counts({'workspaces': doc(d)['workspaces'][1:]})['link'] == 3, 10), f'imported ({shown(d)})')
            d.reload(); d.wait_for_selector('[data-ready]'); d.wait_for_timeout(900)
            check(len(shown(d)) == 2 and until(lambda: len(names(server_doc(c))) == 2), f'once ({shown(d)})')
            ctx.close()

        c, ctx, d = signed_in('after', 5000)
        check(until(lambda: shown(d) == ['Account'], 4), 'the account\'s data, 1.x not heard of yet')
        aside = lambda: d.evaluate(KV('sync:aside')) or []
        check(until(lambda: len(aside()) == 1, 12), '1.x\'s come after it: kept aside')
        check([w['name'] for w in aside()[0]['doc']['workspaces']] == BOTH and aside()[0]['kind'] == 'browser', 'all of it, as this browser\'s')
        check(until(lambda: d.get_by_text('What tabcat 1.x had in this browser is kept aside').count() == 1), 'and said so')
        check(shown(d) == ['Account'] and names(server_doc(c)) == ['Account'], 'the account\'s as it was')
        d.click('#side-settings'); d.wait_for_timeout(600)
        check(until(lambda: d.locator('.corecat-kept').count() >= 1), 'in Settings, to put in')
        answers(ctx, 5); d.reload(); d.wait_for_selector('[data-ready]'); d.wait_for_timeout(900)
        check(len(aside()) == 1 and shown(d) == ['Account'], 'not taken again')
        ctx.close()
finally:
    srv.stop()
done()
