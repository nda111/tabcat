"""tabcat's tools changing the board from the server (apps/plugin/tabcat_server/tools.py): an open dashboard takes each change as it
takes another browser's, shows it, and has the board the server folds; Recently deleted and putting back too."""
import json, sys
from server import *
from tabcat_server import board as B

WS = [W('Home', [C('General', [G('Inbox', [L('h1'), L('h2')], 0), G('Reading', [F('f1', [L('r1')])], 1)])])]
srv = Server().start()
boss = srv.user('boss')
serve(site='web')
serve_hub()

def shape(d):
    """What both sides must agree on: the tree's ids, kinds, names and addresses; Recently deleted's entries"""
    def rec(ns):
        return [(n['id'], n['type'], n.get('name'), n.get('url'), rec(B.kids(n) or [])) for n in ns]
    return json.dumps([rec(d['workspaces']), sorted(e['id'] for e in d['trash'])])

def server_board():
    s = state(boss)
    return B.fold(s['snapshot'], s['ops'])

try:
    with sync_playwright() as p:
        ctx, sw, _ = launch(p, dashboard=False); use_hub(ctx)
        A = dashboard(ctx, sw, WS)
        connect(A, sw, 'boss')
        check(until(lambda: sync_status(A) == 'synced', 20), 'synced')
        agree = lambda: shape(doc(A)) == shape(server_board())
        check(until(agree, 10), 'the board, as the server folds it')

        s = tool(boss, 'save_tabs', {'urls': ['https://a.example/', 'https://b.example/'], 'titles': ['A', 'B'], 'new_group': 'Later'})
        check(s['ok'], f'save_tabs ({s})')
        later = s['data']['group']
        check(until(lambda: A.locator(f'.tc-group[data-id="{later}"] .items').count() == 1, 10)
              and A.locator(f'.tc-group[data-id="{later}"]').inner_text().count('example') == 0 and 'Later' in A.locator(f'.tc-group[data-id="{later}"]').inner_text(),
              'the new group, on the board at once, with its tabs')
        check(until(agree, 10), 'the same board on both sides')
        tool(boss, 'rename', {'id': 'h1', 'name': 'First tab'})
        tool(boss, 'move_tabs', {'ids': ['h2'], 'to': 'f1', 'position': 0})
        t = tool(boss, 'trash', {'ids': ['Reading']})
        check(t['ok'], f'trash ({t})')
        check(until(lambda: find(A, 'Reading') is None and any(e['node']['id'] == 'Reading' for e in doc(A)['trash']), 10),
              'trashed: off the board, in Recently deleted')
        check(until(agree, 10) and find(A, 'h1')['name'] == 'First tab', f'renamed, moved, trashed: the same board ({find(A, "h1")})')
        entry = tool(boss, 'recently_deleted')['data']['deleted'][0]['id']
        tool(boss, 'restore', {'id': entry})
        check(until(lambda: find(A, 'Reading') is not None, 10) and [n['id'] for n in find(A, 'f1')['items']] == ['h2', 'r1'],
              'put back, with what was in it')
        check(until(agree, 10), 'the same board after putting back')
        e = tool(boss, 'edit', {'ids': [later, 'Inbox'], 'color': 'blue', 'notes': ['- [ ] read them', '']})
        tool(boss, 'move', {'ids': [later], 'to': 'General', 'column': 3})
        tool(boss, 'change_settings', {'columns': 4, 'theme': 'dark'})
        check(e['ok'] and until(lambda: (find(A, later) or {}).get('color') == 'blue' and find(A, later).get('column') == 3 and doc(A)['look']['columns'] == 4
                                and A.locator(f'.tc-group[data-id="{later}"]').inner_text().count('read them') == 1, 10),
              "edited in bulk, moved to a column, settings changed: on the dashboard at once")
        check(until(lambda: A.evaluate("document.documentElement.classList.contains('dark') || document.documentElement.dataset.theme === 'dark'"), 5), 'the theme too')
        A.reload(); A.wait_for_selector('[data-ready]', timeout=15000)
        check(until(agree, 10) and any(g['name'] == 'Later' for w in doc(A)['workspaces'] for c in w['categories'] for g in c['groups']),
              'and after a reload')
        # (opening and closing tabs: tools the open dashboard answers, through the extension; each one step)
        at = lambda u: [t for t in sw.evaluate('chrome.tabs.query({})') if (t.get('pendingUrl') or t.get('url')) == u]
        h1, h2 = find(A, 'h1')['url'], find(A, 'h2')['url']
        o = tool(boss, 'open_tabs', {'ids': ['f1']})
        check(o['ok'] and o['data']['opened'] == 2 and until(lambda: len(at(h2)) == 1 and len(at(find(A, 'r1')['url'])) == 1, 10), f"open_tabs: a folder's tabs opened ({o})")
        u = tool(boss, 'undo', {'step': o['undo']['id']})
        check(u['ok'] and until(lambda: not at(h2), 10), f'undone: closed again ({u})')
        tool(boss, 'open_tabs', {'urls': [h1]})
        check(until(lambda: len(at(h1)) == 1, 10), 'an address opened')
        c = tool(boss, 'close_tabs', {'urls': [h1]})
        check(c['ok'] and c['data']['closed'] == 1 and until(lambda: not at(h1), 10), f'close_tabs: closed ({c})')
        u = tool(boss, 'undo', {'step': c['undo']['id']})
        check(u['ok'] and until(lambda: len(at(h1)) == 1, 10), f'undone: open again ({u})')
        # (going to one, moving, suspending, resuming, closing a window)
        tool(boss, 'open_tabs', {'urls': [h2, r1 := find(A, 'r1')['url']]})
        check(until(lambda: len(at(h2)) == 1 and len(at(r1)) == 1, 10), 'two more opened')
        f = tool(boss, 'focus_tab', {'url': h2})
        check(f['ok'] and until(lambda: at(h2) and at(h2)[0]['active'], 5), f'focus_tab: that tab shown ({f})')
        win = lambda u: at(u)[0]['windowId']
        home = win(h1)
        m = tool(boss, 'move_open_tabs', {'urls': [h2, r1], 'new_window': True})
        check(m['ok'] and until(lambda: win(h2) != home and win(h2) == win(r1), 10), f'move_open_tabs: into a new window together ({m})')
        w = tool(boss, 'close_window', {'url': h2})
        check(w['ok'] and w['data']['closed'] == 2 and until(lambda: not at(h2) and not at(r1), 10), f'close_window: it and its tabs ({w})')
        hu = boss.post(f"/api/tabcat/_steps/{w['undo']['id']}/undo")  # (as askcat's Undo does: corecat's route, off the event loop)
        check(hu.status_code == 200 and until(lambda: len(at(h2)) == 1 and len(at(r1)) == 1, 10), f'undone through the steps route: the window back with its tabs ({hu.text[:200]})')
        m = tool(boss, 'move_open_tabs', {'urls': [h2], 'before': h1})
        check(m['ok'] and until(lambda: win(h2) == home and at(h2)[0]['index'] == at(h1)[0]['index'] - 1, 10), 'moved before another tab, in its window')
        was = at(h2)[0]['windowId'], at(h2)[0]['index']
        tool(boss, 'undo', {'step': m['undo']['id']})
        check(until(lambda: win(h2) != home, 10), f'undone: back in its window ({was})')
        hid = next(u for u in (h2, r1) if not at(u)[0]['active'])
        z = tool(boss, 'suspend_tabs', {'urls': [hid]})
        check(z['ok'] and z['data']['suspended'] == 1 and until(lambda: at(hid)[0]['discarded'], 10), f'suspend_tabs: one not shown ({z})')
        tool(boss, 'undo', {'step': z['undo']['id']})
        check(until(lambda: at(hid) and not at(hid)[0]['discarded'], 10), 'undone: loaded again')
        shown = next(u for u in (h1, h2, r1) if at(u)[0]['active'])
        check(tool(boss, 'suspend_tabs', {'urls': [shown]})['code'] == 'bad-args', 'the tab shown in its window: not suspended')
        n = tool(boss, 'close_tabs', {'urls': ['http://nowhere.example/']})
        check(not n['ok'] and n['code'] == 'not-found', f'nothing open there: not-found ({n})')
        check(not A.errors, f'no page errors ({A.errors})')
finally:
    srv.stop()
done()
