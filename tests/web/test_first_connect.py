"""The first connect (E, 04_v2_decisions.md section 2): this browser's data and the account's. An account with none: no question, this
browser's goes up. This browser never used (the starter doc): no question, it takes the account's. Both have data: asked, four ways,
each checked by what the dashboard shows and what the server has (names and counts): import (a new workspace), don't import (kept aside,
imported later from the dialog, deleted from Settings), merge (same names one, a link once per group), replace (asked twice; the
account's kept aside here and saved on the server first: put back from Settings' list of what the server saved, one undo step; a saved
copy deleted; Undo puts the account's back everywhere). "Decide later": not synced till chosen. The dialog and the kept-aside list are
corecat's (@corecat/ui/first-connect)."""
import json
from server import *

URL_A, URL_B, URL_C = 'https://a.example/', 'https://b.example/', 'https://c.example/'
THEIRS = [W('Home', [C('General', [G('Inbox', [L('t1', URL_A), L('t2', URL_C)], 0)])]), W('Work', [C('Projects', [G('Papers', [L('t3')])])])]
MINE = [W('mhome', [C('mgen', [G('minbox', [L('m1', URL_A), L('m2', URL_B)], 0, name='inbox'), G('Reading', [L('m3')], 1)], ) | {'name': 'general'}], name='home'),
        W('Spare', [C('S', [G('Sg', [L('m4')])])])]
SHOTS = pathlib.Path('/tmp/claude-1000/s/365343611059/scratchpad/d9')
SHOTS.mkdir(parents=True, exist_ok=True)

srv = Server().start()
srv.user('admin')
serve(site='web')
serve_hub()
wsnames = lambda d: [w['name'] for w in doc(d)['workspaces']]


def find_name(d, *path):
    lst = d['workspaces']
    node = None
    for i, name in enumerate(path):
        node = next((n for n in lst if n['name'].lower() == name.lower()), None)
        if not node:
            return None
        lst = node.get(('categories', 'groups', 'items')[min(i, 2)]) or []
    return node


def urls(g):
    out = []
    def walk(items):
        for i in items:
            if i['type'] == 'link': out.append(i['url'])
            else: walk(i['items'])
    walk(g['items'])
    return out


def browser(p, user, mine=MINE, theirs=THEIRS):
    """A new account (with `theirs`), a browser of its own (with `mine`), connected"""
    c = srv.user(user)
    if theirs:
        seed(c, theirs)
    ctx, sw, _ = launch(p, dashboard=False)
    use_hub(ctx)
    d = dashboard(ctx, sw if mine else None, mine or [])
    until(lambda: d.locator('#btn-account').count() == 1, 15)
    connect(d, sw, user)
    return c, ctx, d


def ask(d):
    return until(lambda: d.locator('#first-connect').is_visible(), 15)


def pick(d, key):
    d.click(f'#first-connect label:has(input[value="{key}"])')
    d.click('#choice-ok')


try:
    with sync_playwright() as p:
        # ---------- an account with nothing: no question, this browser's data goes up ----------
        c, ctx, d = browser(p, 'empty', theirs=None)
        check(until(lambda: sync_status(d) == 'synced', 20), 'an empty account: synced')
        check(d.locator('#first-connect').count() == 0, 'no question')
        check(until(lambda: names(server_doc(c)) == ['home', 'Spare'], 10) and counts(server_doc(c)).get('link') == 4, f"this browser's data went up ({names(server_doc(c))})")
        ctx.close()

        # ---------- this browser never used: no question, the account's data ----------
        c, ctx, d = browser(p, 'fresh', mine=None)
        check(until(lambda: wsnames(d) == ['Home', 'Work'], 20), f"a browser never used: the account's data, no question ({wsnames(d)})")
        check(d.locator('#first-connect').count() == 0 and until(lambda: sync_status(d) == 'synced'), 'synced')
        check(names(server_doc(c)) == ['Home', 'Work'], 'the account as it was')
        ctx.close()

        # ---------- 1. import ----------
        c, ctx, d = browser(p, 'importer')
        check(ask(d), 'both have data: asked')
        check(d.locator('#first-connect input[value="import"]').is_checked(), 'import picked at first (recommended)')
        check('2 workspaces, 4 links' in d.inner_text('#first-connect') and '2 workspaces, 3 links' in d.inner_text('#first-connect'), 'it says how much each has')
        d.wait_for_timeout(400)
        d.screenshot(path=str(SHOTS / 'first-connect.png'))
        pick(d, 'import')
        want = ['Home', 'Work', 'Imported from this browser']
        check(until(lambda: wsnames(d) == want, 15), f'import: the account\'s, and this browser\'s as a new workspace ({wsnames(d)})')
        imp = doc(d)['workspaces'][2]
        check([x['name'] for x in imp['categories']] == ['home · general', 'Spare · S'], f"its categories: each workspace's, named after it ({[x['name'] for x in imp['categories']]})")
        check(until(lambda: names(server_doc(c)) == want and counts(server_doc(c)).get('link') == 7, 15), f'the server has it ({names(server_doc(c))}, {counts(server_doc(c))})')
        check(until(lambda: sync_status(d) == 'synced'), 'synced')
        ctx.close()

        # ---------- 2. don't import (first: decide later) ----------
        c, ctx, d = browser(p, 'keeper')
        check(ask(d), 'asked')
        d.click('#choice-later')
        check(until(lambda: sync_status(d) == 'waiting'), f'decide later: not synced meanwhile ({sync_status(d)})')
        check(wsnames(d) == ['home', 'Spare'], 'this browser\'s data as it was')
        d.click('#btn-account')
        d.click('#account-choose')
        check(ask(d), 'asked again from the account dialog')
        pick(d, 'keep')
        check(until(lambda: wsnames(d) == ['Home', 'Work'], 15), f"don't import: the account's data ({wsnames(d)})")
        check(until(lambda: names(server_doc(c)) == ['Home', 'Work'] and sync_status(d) == 'synced', 10), 'the account unchanged, synced')
        d.click('#btn-account')
        row = '#account #kept-aside .corecat-kept-row[data-kind="browser"]'
        check(until(lambda: d.locator(row).count() == 1), "this browser's data kept aside, shown (corecat's KeptAside)")
        d.screenshot(path=str(SHOTS / 'kept-aside.png'))
        d.click(f'{row} .kept-use')
        check(until(lambda: wsnames(d) == ['Home', 'Work', 'Imported from this browser'], 10), 'imported later from there')
        check(until(lambda: names(server_doc(c)) == ['Home', 'Work', 'Imported from this browser'], 10), 'and the server has it')
        d.keyboard.press('Escape')
        d.wait_for_timeout(300)
        d.click('#side-settings')
        srow = '#settings #kept-aside .corecat-kept-row[data-kind="browser"]'
        check(until(lambda: d.locator(srow).count() == 1), 'in Settings too')
        check(d.locator('#settings #saved-on-server').count() == 0, 'nothing saved on the server: no list of it')
        d.click(f'{srow} .kept-drop')
        until(lambda: d.locator('#confirm-ok').is_visible(), 5)
        d.click('#confirm-ok')
        check(until(lambda: d.locator('#settings #kept-aside').count() == 0), 'deleted from Settings: none kept, no list')
        ctx.close()

        # ---------- 3. merge ----------
        c, ctx, d = browser(p, 'merger')
        check(ask(d), 'asked')
        pick(d, 'merge')
        check(until(lambda: wsnames(d) == ['Home', 'Work', 'Spare'], 15), f'merge: the same workspace one, a new one added ({wsnames(d)})')
        m = doc(d)
        home = find_name(m, 'Home')
        check(len(home['categories']) == 1 and [g['name'] for g in home['categories'][0]['groups']] == ['Inbox', 'Reading'], f"the same category one, a group added ({[g['name'] for g in home['categories'][0]['groups']]})")
        inbox = find_name(m, 'Home', 'General', 'Inbox')
        check(urls(inbox) == [URL_A, URL_C, URL_B], f'the same group one; a link already there not added again ({urls(inbox)})')
        check(until(lambda: counts(server_doc(c)) == counts(m), 15), f'the server has it ({counts(server_doc(c))} / {counts(m)})')
        ctx.close()

        # ---------- 4. replace: asked twice, the account's kept aside, undone ----------
        c, ctx, d = browser(p, 'replacer')
        check(ask(d), 'asked')
        pick(d, 'replace')
        check(until(lambda: d.get_attribute('#first-connect', 'data-step') == 'sure'), 'replace: asked again, with its warning')
        check(until(lambda: 'every device' in d.inner_text('#first-connect')), 'the warning says what it does')
        d.wait_for_timeout(400)
        d.screenshot(path=str(SHOTS / 'first-connect-replace.png'))
        check(names(server_doc(c)) == ['Home', 'Work'], 'nothing done yet')
        d.click('#choice-sure')
        check(until(lambda: names(server_doc(c)) == ['home', 'Spare'], 15), f'replaced: the server has this browser\'s data in place of its own ({names(server_doc(c))})')
        check(until(lambda: wsnames(d) == ['home', 'Spare'] and sync_status(d) == 'synced', 15), f"and it's shown here, synced ({wsnames(d)})")
        d.click('#btn-account')
        check(until(lambda: d.locator('#kept-aside .corecat-kept-row[data-kind="account"]').count() == 1), "the account's earlier data kept aside here")
        saved = lambda: c.get('/api/tabcat/sync/saved').json()['saved']
        check([x['why'] for x in saved()] == ['replace'], f"and saved on the server before it was replaced ({saved()})")
        d.keyboard.press('Escape')
        d.wait_for_timeout(300)
        # put back from Settings: the server's saved copy in place of what's there, one undo step; what was there saved too
        d.click('#side-settings')
        srow = '#settings #saved-on-server .saved-row'
        check(until(lambda: d.locator(srow).count() == 1) and d.get_attribute(srow, 'data-why') == 'replace', "Settings lists what the server saved")
        check('before this browser' in d.inner_text('#saved-on-server'), 'saying what it was')
        d.locator('#saved-on-server').scroll_into_view_if_needed()
        d.wait_for_timeout(400)
        d.locator('#settings fieldset:has(#saved-on-server)').screenshot(path=str(SHOTS / 'saved-on-server.png'))
        d.click(f'{srow} .saved-use')
        check(until(lambda: wsnames(d) == ['Home', 'Work'], 10), f"put back: the account's earlier data ({wsnames(d)})")
        check(until(lambda: names(server_doc(c)) == ['Home', 'Work'] and counts(server_doc(c)).get('link') == 3, 15), f'and on the server ({names(server_doc(c))})')
        check(until(lambda: [x['why'] for x in saved()] == ['restore', 'replace']), f'what it replaced, saved first ({[x["why"] for x in saved()]})')
        check(until(lambda: d.locator(srow).count() == 2), 'listed too')
        d.click(f'{srow}[data-why="restore"] .saved-drop')
        until(lambda: d.locator('#confirm-ok').is_visible(), 5)
        d.click('#confirm-ok')
        check(until(lambda: d.locator(srow).count() == 1 and [x['why'] for x in saved()] == ['replace']), 'a saved copy deleted: here and on the server')
        d.click('#settings-done')
        d.wait_for_timeout(300)
        d.keyboard.press('Control+z')
        check(until(lambda: wsnames(d) == ['home', 'Spare'], 10), f'Undo: the put-back undone, one step ({wsnames(d)})')
        check(until(lambda: names(server_doc(c)) == ['home', 'Spare'], 15), f'and on the server ({names(server_doc(c))})')
        d.wait_for_timeout(300)
        d.keyboard.press('Control+z')
        check(until(lambda: wsnames(d) == ['Home', 'Work'], 10), f"undone: the account's data back ({wsnames(d)})")
        check(until(lambda: names(server_doc(c)) == ['Home', 'Work'] and counts(server_doc(c)).get('link') == 3, 15), f'and on the server ({names(server_doc(c))})')
        check(not d.errors, f'no page errors ({d.errors})')
        ctx.close()
finally:
    srv.stop()
done()
