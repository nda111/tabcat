"""tabcat's tools (corecat's @app.tool), called as another app on the server calls them: list_tabs gives what the open tabs panel
shows the account (its browsers signed in, none hidden), one browser's by its name, and nothing of another account's.
Run: uv run python tests/plugin/test_tools.py"""
import os, sys, tempfile
for k in ('CORECAT_NO_UPDATES', 'CORECAT_NO_DIALOG', 'CORECAT_NO_TAILSCALE', 'CORECAT_NO_MDNS'):
    os.environ.setdefault(k, '1')
from fastapi.testclient import TestClient
from corecat import ToolError, config as C
from corecat.server import create_app
from tabcat_server.plugin import app as tabcat

failed = []
def check(cond, msg):
    print(('PASS ' if cond else 'FAIL ') + msg, flush=True)
    if not cond: failed.append(msg)

web = create_app(C.load(tempfile.mkdtemp()), apps=[tabcat])
boss = TestClient(web, follow_redirects=False, client=('127.0.0.1', 50000))
boss.post('/api/core/setup', json={'username': 'boss', 'password': 'correct horse'})
boss.post('/api/core/admin/users', json={'username': 'ann', 'password': 'annpass99'})
core = web.state.core
ann = core.db.one("select * from users where username = 'ann'")

def browser(port, user='ann', password='annpass99'):
    c = TestClient(web, follow_redirects=False, client=('127.0.0.1', port))
    c.post('/api/core/login', json={'username': user, 'password': password})
    return c

def tabs(*pairs):
    return {'tabs': [{'url': u, 'title': t} for t, u in pairs]}

pc, mac, old = browser(50001), browser(50002), browser(50003)
pc.put('/api/tabcat/tabs', json={'device': 'pc', 'name': 'Chrome on Windows',
                                 'windows': [tabs(('Mail', 'https://mail.example/'), ('News', 'https://news.example/')), tabs(('Docs', 'https://docs.example/'))]})
mac.put('/api/tabcat/tabs', json={'device': 'mac', 'name': 'Edge on macOS', 'windows': [tabs(('Maps', 'https://maps.example/'))]})
old.put('/api/tabcat/tabs', json={'device': 'old', 'name': 'Old laptop', 'windows': [tabs(('Secret', 'https://hidden.example/'))]})
old.put('/api/tabcat/tabs/old/hidden', json={'hidden': True})
browser(50004, 'boss', 'correct horse').put('/api/tabcat/tabs', json={'device': 'boss', 'name': 'Boss PC', 'windows': [tabs(('Admin', 'https://boss.example/'))]})

spec = next((s for s in core.tools.list(ann, apps=['tabcat']) if s.name == 'list_tabs'), None)
check(spec is not None and spec.full == 'tabcat_list_tabs' and spec.kind == 'read' and spec.hints['readOnlyHint']
      and spec.schema['required'] == [] and spec.public('ko')['touches'], 'list_tabs: listed for an account, a read, its browser optional, touches in ko')

def call(args=None):
    with core.tools.call(ann, 'tabcat', 'list_tabs', args or {}, by='test', lang='en') as r:
        return r.data

got = call()['tabs']
check(got == [{'browser': 'Chrome on Windows', 'window': 1, 'title': 'Mail', 'url': 'https://mail.example/'},
              {'browser': 'Chrome on Windows', 'window': 1, 'title': 'News', 'url': 'https://news.example/'},
              {'browser': 'Chrome on Windows', 'window': 2, 'title': 'Docs', 'url': 'https://docs.example/'},
              {'browser': 'Edge on macOS', 'window': 1, 'title': 'Maps', 'url': 'https://maps.example/'}],
      f"every tab of the account's browsers, windows counted from 1; a hidden browser's and another account's not there ({len(got)})")

pc.put('/api/tabcat/tabs/pc/name', json={'name': 'Work'})
check([t['title'] for t in call({'browser': '  work '})['tabs']] == ['Mail', 'News', 'Docs'], 'one browser by its name as tabcat shows it (given), any case')
try:
    call({'browser': 'Old laptop'}); e = None
except ToolError as x:
    e = x
check(e is not None and e.code == 'not-found' and e.message.endswith('The browsers: Work, Edge on macOS.'),
      f'a browser not there (or hidden): not-found, naming those there ({e and e.message})')

mac.post('/api/core/logout')
check({t['browser'] for t in call()['tabs']} == {'Work'}, 'a browser signed out: left out')

# ---------- the board ----------
from tabcat_server import board as B

def tool(name, args=None, user=ann):
    with core.tools.call(user, 'tabcat', name, args or {}, by='test', lang='en') as r:
        return r.data if r.data is not None else r.text

def fails(name, args):
    try:
        tool(name, args)
    except ToolError as e:
        return e
    return None

def doc():
    return B.read(core, ann['id'])

L = lambda name, url: {'id': B.uid(), 'type': 'link', 'url': url, 'name': name, 'icon': '', 'description': '', 'createdAt': 1}
G = lambda name, items, sym='': {'id': B.uid(), 'type': 'group', 'name': name, 'symbol': sym, 'color': '', 'note': '', 'column': 0, 'items': items}
inbox = G('Inbox', [L('Python docs', 'https://docs.python.org/'), L('Rust book', 'https://doc.rust-lang.org/book/')], '📥')
deep = {'id': B.uid(), 'type': 'folder', 'name': 'Deep', 'symbol': '', 'items': [L('Paper', 'https://arxiv.org/abs/1')]}
reading = G('Reading', [deep, L('Blog', 'https://blog.example/')])
work = {'id': B.uid(), 'type': 'workspace', 'name': 'Work', 'symbol': '', 'description': '',
        'categories': [{'id': B.uid(), 'type': 'category', 'name': 'Main', 'groups': [inbox, reading]}]}
home = {'id': B.uid(), 'type': 'workspace', 'name': 'Home', 'symbol': '', 'description': '',
        'categories': [{'id': B.uid(), 'type': 'category', 'name': 'Main', 'groups': [G('Recipes', [L('Soup', 'https://soup.example/')])]}]}
# (as a browser's first change would put it, and a shared workspace's stub)
core.sync_put(ann['id'], 'tabcat', {'v': 1, 'ops': B.adds(work, None, None) + B.adds(home, None, work['id'])
                                    + [{'o': 'add', 'id': 'sh1', 'p': None, 'a': home['id'], 'f': {'type': 'workspace', 'share': 'S1'}}]})

ws = tool('workspaces')
check([w['name'] for w in ws['workspaces']] == ['Work', 'Home'] and ws['workspaces'][0]['tabs'] == 4 and 'note' not in ws,
      "workspaces: the account's own, with their tabs counted; a shared one whose data isn't here left out")
gs = tool('groups', {'workspace': 'work'})
check([(g['name'], g['tabs']) for g in gs['groups']] == [('Inbox', 2), ('Reading', 2)] and gs['total'] == 2, "groups: a workspace's, by its name in any case")
g = tool('group', {'group': reading['id']})
check([(i['kind'], i['title'], i.get('in')) for i in g['items']] == [('folder', 'Deep', None), ('tab', 'Paper', 'Deep'), ('tab', 'Blog', None)]
      and g['place'] == 'Work › Main', "group: its items in order, a folder's inside it")
e = fails('group', {'group': 'Main'})
check(e is not None and e.code == 'not-found', 'group: a category named is not a group: not found')
f = tool('search', {'words': 'DOC'})
check({x['title'] for x in f['found']} == {'Python docs', 'Rust book', 'Docs'}
      and next(x for x in f['found'] if x['title'] == 'Docs')['kind'] == 'open tab', f"search: saved and open tabs, by title or address, any case ({[x['title'] for x in f['found']]})")
check([x['title'] for x in tool('search', {'words': 'rust book', 'where': 'saved'})['found']] == ['Rust book']
      and tool('search', {'words': 'docs', 'where': 'open'})['total'] == 1, 'search: all the words; the board or the open tabs only')

# save_tabs
card = core.tools.card(ann, 'tabcat', 'save_tabs', {'urls': ['https://a.example/'], 'new_group': 'Later', 'workspace': 'Home'}, 'ko')
check('Later' in card and 'https://a.example/' in card and '저장' in card, f'save_tabs: its card says where and what ({card!r})')
s1 = tool('save_tabs', {'urls': ['https://a.example/', 'https://b.example/'], 'titles': ['A', 'B'], 'new_group': 'Later', 'workspace': 'Home'})
d = doc(); r = B.locate(d, s1['group'])
check(r and r['parent']['name'] == 'Main' and r['ancestors'][0]['name'] == 'Home' and [i['name'] for i in r['node']['items']] == ['A', 'B'],
      'save_tabs: into a new group, at the end of the workspace\'s first category, in order')
s2 = tool('save_tabs', {'urls': ['https://c.example/']})
check([i['url'] for i in B.locate(doc(), inbox['id'])['node']['items']][-1] == 'https://c.example/', 'save_tabs: no group said: the first group, as the extension saves')
check(fails('save_tabs', {'urls': ['not an address']}).code == 'bad-args' and fails('save_tabs', {'urls': ['https://x/'], 'group': 'Inbox', 'new_group': 'X'}).code == 'bad-args',
      'save_tabs: an address not whole, or two places: refused')
s3 = tool('save_tabs', {'urls': ['https://d.example/'], 'new_group': 'reading'})
check(s3['into'] == 'reading 2', f"a new group named like another (any case): numbered ({s3['into']})")

# move_tabs
rust = B.locate(doc(), inbox['id'])['node']['items'][1]['id']
mv = tool('move_tabs', {'ids': [rust], 'to': deep['id'], 'position': 0})
check([i['name'] for i in B.locate(doc(), deep['id'])['node']['items']] == ['Rust book', 'Paper'], 'move_tabs: into a folder, at a position')
check(fails('move_tabs', {'ids': [deep['id']], 'to': deep['id']}).code == 'bad-args' and fails('move_tabs', {'ids': [reading['id']], 'to': deep['id']}).code == 'not-found',
      'move_tabs: not into itself; a group is not moved as a tab')
check('Inbox' in core.tools.card(ann, 'tabcat', 'move_tabs', {'ids': [rust], 'to': inbox['id']}, 'en'), 'move_tabs: its card names where')

# rename
check(tool('rename', {'id': reading['id'], 'name': 'Inbox'})['name'] == 'Inbox' and B.locate(doc(), reading['id'])['node']['name'] == 'Inbox',
      'rename: a name another group has with another symbol: kept as given')
check(tool('rename', {'id': reading['id'], 'name': 'Later'})['name'] == 'Later 2', 'rename: a group into a name another has (same symbol): numbered')
check(tool('rename', {'id': work['id'], 'name': 'Job'})['name'] == 'Job' and doc()['workspaces'][0]['name'] == 'Job', 'rename: a workspace')
check('“Job”' in core.tools.card(ann, 'tabcat', 'rename', {'id': work['id'], 'name': 'Office'}, 'en'), 'rename: its card says before and after')

# make_group
mg = tool('make_group', {'name': 'Ideas', 'symbol': '💡', 'category': B.locate(doc(), home['categories'][0]['id'])['node']['id']})
r = B.locate(doc(), mg['id'])
check(r and r['node']['symbol'] == '💡' and r['node']['items'] == [] and r['ancestors'][0]['id'] == home['id'], 'make_group: an empty group in a category')
check(fails('make_group', {'name': ' '}).code == 'bad-args', 'make_group: no name: refused')

# trash and restore
t = tool('trash', {'ids': [deep['id'], rust]})
d = doc()
check(not B.locate(d, deep['id']) and len(t['deleted']) == 1 and [e['node']['id'] for e in B.listed(d)] == [deep['id']],
      'trash: a folder and a tab in it: one entry, the folder with the tab')
check(fails('trash', {'ids': [work['id'], home['id']]}).code == 'not-allowed', 'trash: the last workspace stays')
rd = tool('recently_deleted')
check(rd['total'] == 1 and rd['deleted'][0]['title'] == 'Deep' and rd['deleted'][0]['from'] == 'Job › Main › Later 2' and rd['deleted'][0]['tabs'] == 2,
      f"recently_deleted: what and from where ({rd['deleted'][:1]})")
back = tool('restore', {'id': rd['deleted'][0]['id']})
d = doc(); r = B.locate(d, deep['id'])
check(r and r['parent']['id'] == reading['id'] and r['index'] == 0 and [i['name'] for i in r['node']['items']] == ['Rust book', 'Paper'] and B.listed(d) == [],
      'restore: back where it was, with what was in it; out of the list')
check(fails('restore', {'id': rd['deleted'][0]['id']}).code == 'not-found', 'restore: twice: not there any more')
tool('trash', {'ids': [reading['id']]}); e2 = tool('recently_deleted')['deleted'][0]
tool('trash', {'ids': [work['categories'][0]['id']]})
r = tool('restore', {'id': e2['id']})
check(B.locate(doc(), reading['id'])['ancestors'][0]['id'] == home['id'] and r['place'] == 'Home › Main',
      f"restore: its workspace left with no category: into the first one there is, nothing made ({r['place']})")

# ---------- shared workspaces (boss's, shared with ann: one to edit, one to view) ----------
boss_u = core.db.one("select * from users where username = 'boss'")
check(tool('workspaces', user=boss_u)['workspaces'] == [] and fails('rename', {'id': 'sh1', 'name': 'x'}).code == 'not-found',
      "nothing of another account's; a shared workspace's stub, its data not here, not reached")
team = {'id': 'team', 'type': 'workspace', 'name': 'Team', 'symbol': '', 'description': '',
        'categories': [{'id': 'tc', 'type': 'category', 'name': 'Main', 'groups': [G('Links', [L('Wiki', 'https://wiki.example/')])]}]}
look = {'id': 'look', 'type': 'workspace', 'name': 'Look only', 'symbol': '', 'description': '',
        'categories': [{'id': 'lc', 'type': 'category', 'name': 'Main', 'groups': [G('Shown', [L('Plan', 'https://plan.example/')])]}]}
sids = {}
for w, role in ((team, 'editor'), (look, 'viewer')):
    sids[w['id']] = core.share_start(boss_u['id'], 'tabcat', w['id'], {'workspaces': [w], 'trash': [], 'look': {}}, name=w['name'])['id']
    core.share_invite(boss_u['id'], 'tabcat', sids[w['id']], 'ann', role)
for m in pc.get('/api/tabcat/mail').json()['mail']:
    pc.post(f"/api/tabcat/mail/{m['id']}/answer", json={'accept': True}).raise_for_status()
share_doc = lambda wid: B.fold(*(lambda r: (r['copy'], r['ops']))(core.share_read(boss_u['id'], 'tabcat', sids[wid])))
ws = {w['name']: w for w in tool('workspaces')['workspaces']}
check(ws.get('Team', {}).get('role') == 'editor' and ws.get('Look only', {}).get('role') == 'viewer' and ws['Team']['shared'],
      f"shared workspaces listed, with the account's role ({sorted(ws)})")
check([x['title'] for x in tool('search', {'words': 'wiki', 'where': 'saved'})['found']] == ['Wiki'], 'searched too')
links = next(g for g in team['categories'][0]['groups'])['id']
mine_before = core.sync_read(ann['id'], 'tabcat')[1][-1]['seq']
tool('save_tabs', {'urls': ['https://t.example/'], 'titles': ['T'], 'group': links})
check([i['name'] for i in B.locate(share_doc('team'), links)['node']['items']] == ['Wiki', 'T'] and core.sync_read(ann['id'], 'tabcat')[1][-1]['seq'] == mine_before,
      "saved into a shared workspace: a change of the share's, nothing of the account's own")
blog = next(i['id'] for i in tool('search', {'words': 'blog', 'where': 'saved'})['found'])
tool('move_tabs', {'ids': [blog], 'to': links})
check([i['name'] for i in B.locate(share_doc('team'), links)['node']['items']] == ['Wiki', 'T', 'Blog'] and not B.locate(B.read(core, ann['id']), blog),
      "moved from the account's own into the shared one: out of the one, into the other")
tt = tool('trash', {'ids': [blog]})
check(not B.locate(share_doc('team'), blog) and any(e['node']['id'] == blog for e in B.read(core, ann['id'])['trash']),
      "deleted from the shared one: gone there, in the account's own Recently deleted")
tool('restore', {'id': tt['deleted'][0]['entry']})
check(B.locate(share_doc('team'), blog)['parent']['id'] == links, 'put back into the shared workspace')
shown = next(g for g in look['categories'][0]['groups'])['id']
e1 = fails('rename', {'id': shown, 'name': 'Mine now'})
e2 = None
try:
    core.tools.card(ann, 'tabcat', 'save_tabs', {'urls': ['https://x.example/'], 'group': shown}, 'en')
except ToolError as x:
    e2 = x
check(e1 and e1.code == 'not-allowed' and 'viewing' in e1.message and e2 and e2.code == 'not-allowed' and B.locate(share_doc('look'), shown)['node']['name'] == 'Shown',
      f"a viewer's: not changed, refused already at its card ({e1 and e1.message})")
check(fails('trash', {'ids': ['team']}).code == 'not-allowed', "a shared workspace itself isn't moved to Recently deleted: left, in tabcat")
READS = ('list_tabs', 'search', 'workspaces', 'groups', 'group', 'recently_deleted', 'settings', 'browsers', 'shares', 'mailbox')
LASTING = ('share', 'share_remove', 'leave_share', 'cancel_invite', 'stop_sharing', 'answer_invite')
LIGHT = ('save_tabs', 'make_group', 'make', 'rename', 'restore', 'move_tabs', 'move')  # (added to, one thing put back, or moved within the person's own: done at once, undone with one Undo)
check(all(s.kind == ('read' if s.name in READS else 'lasting' if s.name in LASTING else 'light' if s.name in LIGHT else 'change') for s in core.tools.list(ann, apps=['tabcat']))
      and len(core.tools.list(ann, apps=['tabcat'])) == 39 and any(s.name == 'undo' for s in core.tools.list(ann, apps=['tabcat'])),
      "38 tools and corecat's tabcat_undo, each a read, a light change, a change or lasting (what can't be undone)")
check(all(s.public('en')['step'] == (s.kind in ('change', 'light') and s.name not in ('undo', 'export', 'focus_tab')) for s in core.tools.list(ann, apps=['tabcat'])),
      'each change tool says it keeps one step to undo (step=True); the reads, the lasting ones, the export (a new file), going to a tab and tabcat_undo not')

# ---------- one step to undo (corecat 1.12's steps) ----------
def stepped(name, args):
    with core.tools.call(ann, 'tabcat', name, args, by='test', lang='en') as r:
        return r.data, r.undo and r.undo.id, r.for_model()
undo = lambda sid, how='undo': pc.post(f'/api/tabcat/_steps/{sid}/{how}')
names = lambda gid, d=None: [i['name'] for i in B.locate(d or doc(), gid)['node']['items']]
ideas_was = names(mg['id'])
got, sid, said = stepped('save_tabs', {'urls': ['https://u1.example/', 'https://u2.example/'], 'titles': ['U1', 'U2'], 'group': mg['id']})
check(sid and f'tabcat_undo(step="{sid}")' in said and names(mg['id']) == ideas_was + ['U1', 'U2'], 'a change: one step, the model told of it')
u = undo(sid)
check(u.status_code == 200 and u.json()['state'] == 'undone' and u.json()['skipped'] == [] and names(mg['id']) == ideas_was, f'undone: both tabs gone ({u.json()})')
check(undo(sid).status_code == 409, 'undone once only')
r2 = undo(sid, 'redo')
check(r2.status_code == 200 and names(mg['id']) == ideas_was + ['U1', 'U2'], 'redone: back, in order')
soup = next(x['id'] for x in tool('search', {'words': 'soup', 'where': 'saved'})['found'])
soup_was = B.locate(doc(), soup)['parent']['id']
_, sid, _ = stepped('move_tabs', {'ids': [soup], 'to': links})
check(B.locate(share_doc('team'), soup) and not B.locate(doc(), soup), 'moved into the shared workspace')
u = undo(sid)
check(u.status_code == 200 and not B.locate(share_doc('team'), soup) and B.locate(doc(), soup)['parent']['id'] == soup_was,
      f"undone across two parts: out of the share, back in the account's own ({u.json()})")
_, sid, _ = stepped('rename', {'id': mg['id'], 'name': 'Tray'})
core.sync_put(ann['id'], 'tabcat', {'v': 1, 'ops': [{'o': 'set', 'id': mg['id'], 'f': {'name': 'Desk'}}]})  # (renamed since, in a browser)
u = undo(sid).json()
check(B.locate(doc(), mg['id'])['node']['name'] == 'Desk' and [x['id'] for x in u['skipped']] == [mg['id']] and u['skipped'][0]['why'] == 'changed since',
      f'changed since: left as it is, and said ({u})')
tray = tool('make_group', {'name': 'Tray', 'workspace': 'Home'})['id']
_, sid, _ = stepped('trash', {'ids': [tray]})
check(not B.locate(doc(), tray) and any(e['node']['id'] == tray for e in doc()['trash']), 'moved to Recently deleted')
undo(sid)
check(B.locate(doc(), tray) and not any(e['node']['id'] == tray for e in doc()['trash']), 'undone: back on the board, out of Recently deleted')

# ---------- the rest of what the pages do (04: edit in bulk, make, move anything, delete for good, settings, the browsers' list) ----------
card = lambda name, args: core.tools.card(ann, 'tabcat', name, args, 'en')
home = next(w for w in tool('workspaces')['workspaces'] if w['name'] == 'Home')
gs = [g['id'] for g in tool('groups', {'workspace': home['id']})['groups']][:2]
c = card('edit', {'ids': gs, 'color': 'blue'})
check('Change 2' in c and 'colour → “blue”' in c, f'edit: its card says each change ({c!r})')
_, sid, _ = stepped('edit', {'ids': gs, 'color': 'blue', 'notes': ['- [ ] call', '']})
check([B.locate(doc(), g)['node']['color'] for g in gs] == ['blue', 'blue'] and B.locate(doc(), gs[0])['node']['note'] == '- [ ] call',
      'edit: one value for all (color), one each (notes), in one step')
undo(sid)
check([B.locate(doc(), g)['node']['color'] for g in gs] != ['blue', 'blue'] and B.locate(doc(), gs[0])['node']['note'] != '- [ ] call', 'edit undone at once')
v = core.tools.card_view(ann, 'tabcat', 'edit', {'ids': gs, 'color': 'red', 'names': ['Kept', 'Dropped']}, 'en')
blk = v['view']['blocks'][0]
check(blk['type'] == 'changes' and [r['id'] for r in blk['rows']] == gs and blk['rows'][0]['cells']['color'] == {'was': '', 'now': 'red'} and sorted(v['marks']) == sorted(gs),
      'edit: its card a changes block (a row each, was → now), marking what it changes')
was0, was1 = B.locate(doc(), gs[0])['node']['name'], B.locate(doc(), gs[1])['node']['name']
with core.tools.call(ann, 'tabcat', 'edit', {'ids': gs, 'color': 'red', 'names': ['Kept', 'Dropped']}, by='test', lang='en', view=v['view'], answer={'edit': {gs[0]: ['color'], gs[1]: []}}) as r:
    pass
n0, n1 = B.locate(doc(), gs[0])['node'], B.locate(doc(), gs[1])['node']
check(n0['color'] == 'red' and n0['name'] == was0 and n1['name'] == was1 and n1['color'] != 'red', 'edit: only what was left ticked is done')
undo(r.undo.id)
e = fails('edit', {'ids': gs, 'url': 'https://x.example/'})
check(e and e.code == 'bad-args' and 'no url' in e.message, f"edit: a field a kind hasn't, refused ({e and e.message})")
e = fails('edit', {'ids': gs, 'names': ['one']})
check(e and 'one for each id' in e.message, 'edit: names one for each id')
w = tool('make', {'kind': 'workspace', 'name': 'Trips', 'symbol': '🧳'})
wn = B.locate(doc(), w['id'])['node']
check(wn['name'] == 'Trips' and [c['name'] for c in wn['categories']] == ['General'] and wn['categories'][0]['groups'][0]['name'].startswith('Inbox'),
      'make: a workspace, with a category and an Inbox as tabcat makes one')
cat = tool('make', {'kind': 'category', 'name': 'Later', 'in': w['id']})
f = tool('make', {'kind': 'folder', 'name': 'Maps', 'in': gs[0], 'position': 0})
check(B.locate(doc(), cat['id'])['parent']['id'] == w['id'] and B.locate(doc(), f['id'])['parent']['id'] == gs[0] and B.locate(doc(), f['id'])['index'] == 0,
      'make: a category in a workspace, a folder at a position in a group')
_, sid, _ = stepped('move', {'ids': [gs[1]], 'to': cat['id'], 'column': 6})
g1 = B.locate(doc(), gs[1])
check(g1['parent']['id'] == cat['id'] and g1['node']['column'] == 6 and doc()['look']['columns'] == 7, 'move: a group into a category, a column past the last opens one')
undo(sid)
check(B.locate(doc(), gs[1])['parent']['id'] != cat['id'] and doc()['look']['columns'] == 5, 'move undone: back, the columns as they were')
order = [x['id'] for x in tool('workspaces')['workspaces'] if not x.get('shared')]
tool('move', {'ids': [w['id']], 'position': 0})
check([x['id'] for x in tool('workspaces')['workspaces'] if not x.get('shared')][0] == w['id'], 'move: a workspace to the top')
e = fails('move', {'ids': [w['id'], gs[0]], 'position': 0})
check(e and 'one kind' in e.message, 'move: one kind at a time')
tool('move', {'ids': [f['id']], 'to': w['id']})
check(B.locate(doc(), f['id'])['parent']['type'] == 'group' and B.locate(doc(), f['id'])['ancestors'][0]['id'] == w['id'], "move into a workspace: its first category's first group, as a drop there")
tt = tool('trash', {'ids': [w['id']]})
had = len(B.listed(doc()))
c = card('delete_forever', {'ids': [tt['deleted'][0]['entry']]})
_, sid, _ = stepped('delete_forever', {'ids': [tt['deleted'][0]['entry']]})
check('for good' in c and len(B.listed(doc())) == had - 1, f'delete_forever: out of Recently deleted ({c!r})')
undo(sid)
check(len(B.listed(doc())) == had, 'delete_forever undone: in Recently deleted again')
st = tool('settings')
check(st['theme'] == 'auto' and st['columns'] == 5 and st['default_group'] is None and 'choices' in st, f'settings: as tabcat shows them, defaults filled ({st})')
c = card('change_settings', {'theme': 'dark', 'close_on_save': False, 'default_group': gs[0]})
_, sid, _ = stepped('change_settings', {'theme': 'dark', 'close_on_save': False, 'default_group': gs[0]})
lk = doc()['look']
check(lk['theme'] == 'dark' and lk['closeOnSave'] is False and lk['defaultGroupId'] == gs[0] and 'theme → dark' in c, f'change_settings: synced settings set ({c!r})')
core.sync_put(ann['id'], 'tabcat', {'v': 1, 'ops': [{'o': 'look', 'f': {'theme': 'light'}}]})  # (changed since, in Settings)
u = undo(sid).json()
lk = doc()['look']
check(lk['theme'] == 'light' and lk['closeOnSave'] is True and lk['defaultGroupId'] is None and [x['id'] for x in u['skipped']] == ['look:theme'],
      f'settings undone one by one: what was changed since left, and said ({u})')
check(fails('change_settings', {'theme': 'pink'}).code == 'bad-args', 'change_settings: only its choices')
br = tool('browsers')['browsers']
check([(b['name'], b['hidden']) for b in br] == [('Work', False), ('Old laptop', True)] and br[0]['tabs'] == 3, f"browsers: the account's signed in, one hidden too ({br})")
c = card('change_browsers', {'browsers': ['Work'], 'name': 'Desk PC', 'hidden': True})
_, sid, _ = stepped('change_browsers', {'browsers': ['Work'], 'name': 'Desk PC', 'hidden': True})
b = tool('browsers')['browsers'][0]
check(b['name'] == 'Desk PC' and b['hidden'] and 'Desk PC' in c, f'change_browsers: renamed and hidden ({c!r})')
check(not tool('list_tabs')['tabs'], 'hidden: out of what the open tabs give')
undo(sid)
b = tool('browsers')['browsers'][0]
check(b['name'] == 'Work' and not b['hidden'], 'change_browsers undone')
_, sid, _ = stepped('change_browsers', {'browsers': ['pc'], 'forget': True})
check([b['id'] for b in tool('browsers')['browsers']] == ['old'], 'forgotten: out of the list')
undo(sid)
check([b['name'] for b in tool('browsers')['browsers']] == ['Work', 'Old laptop'] and len(tool('list_tabs')['tabs']) == 3, 'forgetting undone: back as it was, in its place, its tabs too')

pc.put('/api/tabcat/tabs', json={'device': 'pc', 'name': 'Work', 'windows': [tabs(('Cats - YouTube', 'https://www.youtube.com/watch?v=c'), ('Mail', 'https://mail.example/'))]})
yt = tool('search', {'words': '유튜브', 'where': 'open'})['found']
check([x['title'] for x in yt] == ['Cats - YouTube'], f"search: a site's Korean name finds it ({yt})")
check([x['title'] for x in tool('search', {'words': "'유튜브'", 'where': 'open'})['found']] == ['Cats - YouTube'], 'quoted too')

# ---------- sharing and the mailbox (corecat 1.13's core.share_*) ----------
boss.post('/api/core/admin/users', json={'username': 'cy', 'password': 'cypass999'})
cy = core.db.one("select * from users where username = 'cy'")
home_id = next(w['id'] for w in tool('workspaces')['workspaces'] if w['name'] == 'Home')
c = card('share', {'workspace': 'Home', 'username': 'cy', 'role': 'viewer'})
check('@cy' in c and 'becomes shared' in c, f'share: its card says whom, as what, and that it becomes shared ({c!r})')
tool('share', {'workspace': 'Home', 'username': 'cy', 'role': 'viewer'})
mine = next(w for w in doc()['workspaces'] if w['id'] == home_id)
sh = {x['name']: x for x in tool('shares')['shares']}
check(mine.get('share') and not mine.get('categories') and sh['Home']['role'] == 'owner' and sh['Home']['invites'][0]['username'] == 'cy',
      f"shared: the account's own data keeps its stub, the share lists the invite ({sh.get('Home')})")
check(next(w for w in tool('workspaces')['workspaces'] if w['id'] == home_id)['tabs'] >= 1, 'still on the board as it was, from the share')
mb = tool('mailbox', user=cy)['invites']
check(len(mb) == 1 and mb[0]['from'] == 'ann' and mb[0]['workspace'] == 'Home' and mb[0]['role'] == 'viewer', f'mailbox: the invite waiting ({mb})')
tool('answer_invite', {'invite': str(mb[0]['invite']), 'accept': True}, user=cy)
check([w['name'] for w in tool('workspaces', user=cy)['workspaces']] == ['Home'] and not tool('mailbox', user=cy)['invites'], 'accepted: on their board, out of the mailbox')
_, sid, _ = stepped('share_role', {'workspace': 'Home', 'username': 'cy', 'role': 'editor'})
role = lambda: next(m['role'] for m in tool('shares')['shares'][[x['name'] for x in tool('shares')['shares']].index('Home')]['members'] if m['username'] == 'cy')
check(sid and role() == 'editor', 'share_role: a step')
u = undo(sid)
check(u.status_code == 200 and role() == 'viewer', f'share_role undone ({u.json()})')
tool('share_remove', {'workspace': 'Home', 'username': 'cy'})
check(not tool('workspaces', user=cy)['workspaces'], 'share_remove: gone from their board')
tool('share', {'workspace': 'Home', 'username': 'cy'})
tool('cancel_invite', {'workspace': 'Home', 'username': 'cy'})
check(not tool('mailbox', user=cy)['invites'] and not tool('shares')['shares'][[x['name'] for x in tool('shares')['shares']].index('Home')]['invites'], 'cancel_invite: taken back')
tool('share', {'workspace': 'Home', 'username': 'cy'})
tool('answer_invite', {'invite': str(tool('mailbox', user=cy)['invites'][0]['invite']), 'accept': True}, user=cy)
tool('stop_sharing', {'workspace': 'Home'})
check(not tool('workspaces', user=cy)['workspaces'] and any(w['id'] == home_id for w in tool('workspaces')['workspaces']), 'stop_sharing: theirs gone, the owner keeps it')
check(fails('leave_share', {'workspace': 'Home'}).code == 'not-allowed', 'the owner does not leave')
tool('leave_share', {'workspace': 'Look only'})
check('Look only' not in [w['name'] for w in tool('workspaces')['workspaces']] and not any(w.get('share') == sids['look'] for w in doc()['workspaces']),
      "leave_share: gone from the board, its stub from the account's data")

# ---------- export and import (My files) ----------
with core.tools.call(ann, 'tabcat', 'export', {'workspaces': ['Home']}, by='test', lang='en') as r:
    f = r.files[0]
    body = r.open(f).read()
import json as _json
check(f.name.startswith('tabcat-Home-') and _json.loads(body)['kind'] == 'data' and [w['name'] for w in _json.loads(body)['workspaces']] == ['Home'],
      f'export: a data file in My files, given back ({f.name})')
c = card('import_file', {'file': f.node})
check('Add a workspace' in c and '“Home”' in c, f'import_file: its card says what comes ({c!r})')
before = [w['name'] for w in tool('workspaces')['workspaces']]
_, sid, _ = stepped('import_file', {'file': f.node})
after = tool('workspaces')['workspaces']
names_ = lambda: [g['name'] for w in doc()['workspaces'] if w.get('name') == 'Home' for c_ in w.get('categories', []) for g in c_['groups']]
check(sorted(w['name'] for w in after) == sorted(before + ['Home']) and len(set(w['id'] for w in after)) == len(after) and 'Recipes 2' in names_(),
      f'imported: beside the rest, new ids, its groups kept apart ({names_()})')
undo(sid)
check([w['name'] for w in tool('workspaces')['workspaces']] == before, 'import undone')
with core.tools.call(ann, 'tabcat', 'export', {'settings': True}, by='test', lang='en') as r:
    sf = r.files[0]
core.sync_put(ann['id'], 'tabcat', {'v': 1, 'ops': [{'o': 'look', 'f': {'columns': 3}}]})
tool('import_file', {'file': sf.node})
check(doc()['look']['columns'] == 5, 'a settings file: its settings set')

# ---------- tabs opened and closed by an open dashboard (page tools) ----------
e = fails('open_tabs', {'urls': ['https://a.example/']})
check(e and e.code == 'no-page' and 'Open tabcat' in e.message, f'no dashboard open: says so ({e and e.message})')

print('all passed' if not failed else f'failed: {len(failed)}')
sys.exit(1 if failed else 0)
