"""tabcat's board on the server, for its tools: the account's synced data folded as the dashboard folds it (apps/web/src/data/steps.ts,
model.ts), and changes to it written as the dashboard writes them, so each open dashboard takes a tool's change as any browser's.

  Doc        {workspaces: [Workspace], trash: [TrashEntry], look: {...}}
  Workspace  {id, type: 'workspace', name, symbol, description, categories: [Category]}   (a shared one: a stub {id, type, share})
  Category   {id, type: 'category', name, groups: [Group]}
  Group      {id, type: 'group', name, symbol, color, note, column, items: [Folder | Link]}
  Folder     {id, type: 'folder', name, symbol, items: [Folder | Link]}
  Link       {id, type: 'link', url, name, icon, description, createdAt}
  TrashEntry {id, node, parentId, index, trail: [{id, type, name, symbol?}], deletedAt}       (Recently deleted, 30 days)

A change is {v: 1, ops: [step]}, each step one of add, move, set, del, trash+, trash-, look (steps.ts). A step that can't be done any
more is skipped, everywhere alike.

Shared workspaces (the dashboard's shares.ts): the account's data keeps a stub {id, type, share} for each, the share's own data
({workspaces: [the workspace], trash: [], look: {}}) is kept apart (core.share_read). Board joins them as the dashboard shows them; a
tool changes the board joined, and Board.save splits it again and sends each part what changed in it (diff, as the dashboard's), as
the dashboard does: a node moved from one part to another is taken out of the one and put in the other; what's deleted from a shared
workspace goes to the account's own Recently deleted. A viewer of a share changes nothing in it."""
import copy
import json

from fastapi import HTTPException
import random
import string
import time

KINDS = ('workspace', 'category', 'group', 'folder', 'link')
KIDS = ('categories', 'groups', 'items')
KIDS_OF = {'workspace': 'categories', 'category': 'groups', 'group': 'items', 'folder': 'items'}
ACCEPTS = {'root': ('workspace',), 'workspace': ('category',), 'category': ('group',), 'group': ('link', 'folder'), 'folder': ('link', 'folder'), 'link': ()}
LOCAL = ('collapsed',)        # (each browser's own, never in a step)
MAX_FOLDER_DEPTH = 4
TRASH_DAYS = 30
DEFAULT_COLUMNS = 5
LOOK_KEYS = ('theme', 'accent', 'language', 'columns', 'closeOnSave', 'groupTabs', 'autoSuspendMinutes', 'checkUpdates', 'defaultGroupId', 'fontScale', 'motion')
DEFAULT_LOOK = {'theme': 'auto', 'language': 'auto', 'columns': 5, 'closeOnSave': True, 'groupTabs': True, 'autoSuspendMinutes': 0,
                'checkUpdates': True, 'defaultGroupId': None, 'fontScale': 2, 'motion': 'on'}  # (model.ts DEFAULT_LOOK)
COLORS = ('red', 'orange', 'yellow', 'green', 'cyan', 'blue', 'purple', 'pink')  # (model.ts GROUP_COLORS; '' none)
MAX_COLUMNS = 8


def uid() -> str:
    """An id as the dashboard makes them (model.ts uid)"""
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=8)) + _base36(int(time.time() * 1000))[-4:]


def _base36(n: int) -> str:
    s = ''
    while n:
        n, r = divmod(n, 36)
        s = (string.digits + string.ascii_lowercase)[r] + s
    return s or '0'


def kids(n):
    k = KIDS_OF.get(n.get('type')) if isinstance(n, dict) else None
    return n.get(k) if k else None


def normalize(n):
    """A node as read (model.ts normalizeNode, its structure: the dashboard's defaults aside)"""
    if not isinstance(n, dict) or n.get('type') not in KINDS:
        return None
    out = dict(n)
    out['id'] = str(out.get('id') or uid())
    if out['type'] == 'workspace' and isinstance(out.get('share'), str) and not isinstance(out.get('categories'), list):
        out['stub'] = True
    k = KIDS_OF.get(out['type'])
    if k:
        out[k] = [c for c in map(normalize, out.get(k) if isinstance(out.get(k), list) else []) if c]
    if out['type'] == 'category':
        for i, g in enumerate(out['groups']):
            if g.get('column') is None:
                g['column'] = i % DEFAULT_COLUMNS
    return out


def doc_from(raw) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    ws = [w for w in map(normalize, raw.get('workspaces') if isinstance(raw.get('workspaces'), list) else []) if w and w['type'] == 'workspace']
    return {'workspaces': ws, 'trash': list(raw['trash']) if isinstance(raw.get('trash'), list) else [],
            'look': {**DEFAULT_LOOK, **(raw['look'] if isinstance(raw.get('look'), dict) else {})}}  # (as the dashboard reads it)


def ops_of(body) -> list:
    return body['ops'] if isinstance(body, dict) and body.get('v') == 1 and isinstance(body.get('ops'), list) else []


def fold(copy_, changes) -> dict:
    """The account's board, from core.sync_read's (whole copy, changes after it)"""
    doc = doc_from(copy_['body'] if copy_ else None)
    for c in changes:
        apply(doc, ops_of(c['body']))
    return doc


def read(core, uid_) -> dict:
    return fold(*core.sync_read(uid_, 'tabcat'))


# ---------- the tree ----------

def locate(doc, id_):
    """{node, list, index, parent, ancestors} of node `id_`, or None"""
    stack = []

    def rec(lst, parent):
        for i, n in enumerate(lst):
            if n['id'] == id_:
                return {'node': n, 'list': lst, 'index': i, 'parent': parent, 'ancestors': list(stack)}
            c = kids(n)
            if c:
                stack.append(n)
                r = rec(c, n)
                stack.pop()
                if r:
                    return r
        return None
    return rec(doc['workspaces'], None)


def walk(lst, ancestors=()):
    """Every node, with its ancestors: (node, [ancestors])"""
    for n in lst:
        yield n, list(ancestors)
        c = kids(n)
        if c:
            yield from walk(c, [*ancestors, n])


def _folder_height(n) -> int:
    return 1 + max([0, *map(_folder_height, n['items'])]) if n.get('type') == 'folder' else 0


def _folder_depth(doc, parent_id) -> int:
    r = locate(doc, parent_id) if parent_id else None
    return sum(1 for a in [*r['ancestors'], r['node']] if a['type'] == 'folder') if r else 0


def fits(doc, parent_id, node) -> bool:
    return _folder_depth(doc, parent_id) + _folder_height(node) <= MAX_FOLDER_DEPTH


def _contains(node, id_) -> bool:
    return any(n['id'] == id_ for n, _ in walk(kids(node) or []))


def _list_of(doc, parent_id):
    if not parent_id:
        return doc['workspaces'], None
    p = locate(doc, parent_id)
    lst = p and kids(p['node'])
    return (lst, p['node']) if lst is not None else (None, None)


def insert(doc, parent_id, node, index=None) -> bool:
    lst, parent = _list_of(doc, parent_id)
    if lst is None or node['type'] not in ACCEPTS[parent['type'] if parent else 'root'] or not fits(doc, parent_id, node):
        return False
    lst.insert(len(lst) if index is None or index > len(lst) else index, node)
    return True


def move(doc, id_, parent_id, index=None) -> bool:
    src = locate(doc, id_)
    lst, parent = _list_of(doc, parent_id)
    if not src or lst is None or src['node']['type'] not in ACCEPTS[parent['type'] if parent else 'root']:
        return False
    if parent and (parent['id'] == id_ or _contains(src['node'], parent['id'])) or not fits(doc, parent_id, src['node']):
        return False
    i = len(lst) if index is None or index > len(lst) else index
    if lst is src['list'] and i > src['index']:
        i -= 1
    src['list'].pop(src['index'])
    lst.insert(i, src['node'])
    return True


def own(n) -> dict:
    """A node's own fields, as a step has them"""
    return {k: v for k, v in n.items() if k not in KIDS and k != 'id' and k not in LOCAL}


# ---------- steps (steps.ts apply) ----------

def _at(lst, after) -> int:
    if after is None:
        return 0
    i = next((j for j, n in enumerate(lst) if n['id'] == after), -1)
    return len(lst) if i < 0 else i + 1


def _list_at(doc, p):
    return doc['workspaces'] if p is None else kids((locate(doc, p) or {}).get('node'))


def apply(doc, ops) -> dict:
    for op in ops or []:
        try:
            _step(doc, op)
        except Exception:  # (can't any more: skipped, as the dashboard does)
            pass
    return doc


def _step(doc, op):
    o = op.get('o')
    if o == 'add':
        if locate(doc, op['id']):
            _step(doc, {'o': 'move', 'id': op['id'], 'p': op.get('p'), 'a': op.get('a')})
            _step(doc, {'o': 'set', 'id': op['id'], 'f': op.get('f')})
            return
        lst = _list_at(doc, op.get('p'))
        node = lst is not None and normalize({**(op.get('f') or {}), 'id': op['id']})
        if lst is None or not node:
            return
        for k in KIDS:
            if k in node:
                node[k] = []
        insert(doc, op.get('p'), node, _at(lst, op.get('a')))
    elif o == 'move':
        lst = _list_at(doc, op.get('p'))
        if lst is not None and op.get('a') != op['id']:
            move(doc, op['id'], op.get('p'), _at(lst, op.get('a')))
    elif o == 'set':
        r = locate(doc, op['id'])
        if r:
            for k, v in (op.get('f') or {}).items():
                if k not in KIDS and k not in ('id', 'type') and k not in LOCAL:
                    r['node'][k] = v
    elif o == 'del':
        r = locate(doc, op['id'])
        if r:
            r['list'].pop(r['index'])
    elif o == 'trash+':
        e = op.get('e') or {}
        if e.get('id') and not any(x.get('id') == e['id'] for x in doc['trash']):
            doc['trash'].append(e)
            doc['trash'].sort(key=lambda x: -(x.get('deletedAt') or 0))
    elif o == 'trash-':
        doc['trash'] = [x for x in doc['trash'] if x.get('id') != op.get('id')]
    elif o == 'look':
        doc['look'] = {**doc['look'], **(op.get('f') or {})}


def adds(node, parent_id, after) -> list:
    """The steps that put `node` (with all in it) in `parent_id` after `after`: an add for it, then one for each inside it"""
    out = [{'o': 'add', 'id': node['id'], 'p': parent_id, 'a': after, 'f': own(node)}]
    prev = None
    for c in kids(node) or []:
        out += adds(c, node['id'], prev)
        prev = c['id']
    return out


# ---------- what changed (steps.ts diff) ----------

def _flatten(workspaces) -> dict:
    m = {}

    def rec(lst, parent):
        for i, n in enumerate(lst):
            m[n['id']] = {'node': n, 'parent': parent, 'index': i}
            c = kids(n)
            if c is not None:
                rec(c, n['id'])
    rec(workspaces, None)
    return m


def _steady(xs) -> set:
    """The longest run of `xs` already in increasing order (their indexes): to move as few as can be"""
    tails, prev = [], [-1] * len(xs)
    for i, x in enumerate(xs):
        lo, hi = 0, len(tails)
        while lo < hi:
            mid = (lo + hi) // 2
            if xs[tails[mid]] < x:
                lo = mid + 1
            else:
                hi = mid
        prev[i] = tails[lo - 1] if lo else -1
        if lo == len(tails):
            tails.append(i)
        else:
            tails[lo] = i
    keep, i = set(), (tails[-1] if tails else -1)
    while i >= 0:
        keep.add(i)
        i = prev[i]
    return keep


def diff(a, b) -> list:
    """The steps that make doc `a` into doc `b`"""
    ops = []
    A, Bf = _flatten(a['workspaces']), _flatten(b['workspaces'])
    moved, lists = set(), {}
    for id_, x in Bf.items():
        lists.setdefault(x['parent'] or '', []).append(id_)
    for ids in lists.values():
        stay = [i for i in ids if i in A and A[i]['parent'] == Bf[i]['parent']]
        keep = _steady([A[i]['index'] for i in stay])
        moved.update(i for k, i in enumerate(stay) if k not in keep)

    def rec(lst, parent):
        for i, n in enumerate(lst):
            after = lst[i - 1]['id'] if i else None
            was = A.get(n['id'])
            if not was:
                ops.append({'o': 'add', 'id': n['id'], 'p': parent, 'a': after, 'f': own(n)})
            elif was['node']['type'] != n['type']:
                ops.extend([{'o': 'del', 'id': n['id']}, {'o': 'add', 'id': n['id'], 'p': parent, 'a': after, 'f': own(n)}])
            else:
                if was['parent'] != parent or n['id'] in moved:
                    ops.append({'o': 'move', 'id': n['id'], 'p': parent, 'a': after})
                f = {k: v for k, v in own(n).items() if v != was['node'].get(k)}
                if was['node'].get('stub') and not n.get('stub'):
                    f['stub'] = False
                if f:
                    ops.append({'o': 'set', 'id': n['id'], 'f': f})
            c = kids(n)
            if c is not None:
                rec(c, n['id'])
    rec(b['workspaces'], None)
    ops += [{'o': 'del', 'id': id_} for id_, x in A.items() if id_ not in Bf and not (x['parent'] and x['parent'] not in Bf)]
    ta, tb = {e.get('id') for e in a['trash']}, {e.get('id') for e in b['trash']}
    ops += [{'o': 'trash+', 'e': e} for e in b['trash'] if e.get('id') not in ta]
    ops += [{'o': 'trash-', 'id': e.get('id')} for e in a['trash'] if e.get('id') not in tb]
    look = {k: b['look'][k] for k in LOOK_KEYS if k in b['look'] and b['look'][k] != a['look'].get(k)}  # (null too: no default group)
    if look:
        ops.append({'o': 'look', 'f': look})
    return ops


# ---------- the board, the account's and its shares' joined ----------

class Board:
    """The account's board as the dashboard shows it (`doc`): its own data, each shared workspace's in its stub's place (marked `share`;
    one whose data isn't here stays a stub, `stub`); a share not placed yet (no browser has put its stub in) after the rest.
    Change `doc`, then save()."""

    def __init__(self, core, uid_):
        self.core, self.uid = core, uid_
        self.mine = read(core, uid_)
        self.shares = {}
        rows = core.share_read(uid_, 'tabcat') if hasattr(core, 'share_read') else []
        for r in rows:
            part = fold(r['copy'], r['ops'])
            if part['workspaces'] and part['workspaces'][0]['id'] == r['root']:
                self.shares[r['id']] = {'role': r['role'], 'part': part, 'name': r.get('name') or ''}
        self.doc = self._join()

    def _join(self) -> dict:
        d = copy.deepcopy(self.mine)
        out, placed = [], set()
        for w in d['workspaces']:
            sid = w.get('share')
            if sid and sid in self.shares:
                out.append({**copy.deepcopy(self.shares[sid]['part']['workspaces'][0]), 'share': sid})
                placed.add(sid)
            else:
                out.append(w)
        out += [{**copy.deepcopy(s['part']['workspaces'][0]), 'share': sid} for sid, s in self.shares.items() if sid not in placed]
        d['workspaces'] = out
        return d

    def role(self, node_id) -> str:
        """Whose a node is: 'own', or the account's role in the share its workspace is (owner, manager, editor, viewer)"""
        r = locate(self.doc, node_id)
        w = r and (r['ancestors'][0] if r['ancestors'] else r['node'])
        sid = w and w.get('share')
        return self.shares[sid]['role'] if sid in self.shares else 'own'

    def parts(self):
        """The joined board split again: (the account's own data, {share: its part})"""
        stubs = {w['share']: w for w in self.mine['workspaces'] if w.get('share')}
        mine = {**self.doc, 'workspaces': []}
        parts = {}
        for w in self.doc['workspaces']:
            sid = w.get('share')
            if not sid:
                mine['workspaces'].append(w)
                continue
            if sid in stubs:
                mine['workspaces'].append(stubs[sid])
            if sid in self.shares and not w.get('stub'):
                parts[sid] = {'workspaces': [{k: v for k, v in w.items() if k not in ('share', 'stub')}], 'trash': [], 'look': {}}
        for sid in self.shares:  # (a shared workspace no longer on the board: its part as it was, never emptied from here)
            parts.setdefault(sid, self.shares[sid]['part'])
        return mine, parts

    def changes(self):
        """What save() would send: (the account's steps, {share: its steps})"""
        mine, parts = self.parts()
        return diff(self.mine, mine), {sid: ops for sid, p in parts.items() if (ops := diff(self.shares[sid]['part'], p))}

    def check(self):
        """Nothing a viewer may not do: else HTTPException 403 naming the workspace"""
        _, theirs = self.changes()
        for sid in theirs:
            if self.shares[sid]['role'] == 'viewer':
                raise HTTPException(403, f"the shared workspace {self.shares[sid]['part']['workspaces'][0].get('name')!r} is only for viewing by this account")

    def save(self, each=None) -> int:
        """Each part's steps, as one change each (the shares' first, then the account's): how many changes. `each(record)` is called
        with each part's record (record()) just before it's sent: what a corecat step keeps to undo it"""
        self.check()
        mine, parts = self.parts()
        sent = 0
        for sid, p in parts.items():
            if (ops := diff(self.shares[sid]['part'], p)):
                if each:
                    each(record(sid, self.shares[sid]['part'], p, ops))
                self.core.share_put(self.uid, 'tabcat', sid, {'v': 1, 'ops': ops})
                sent += 1
        if (ops := diff(self.mine, mine)):
            if each:
                each(record('mine', self.mine, mine, ops))
            self.core.sync_put(self.uid, 'tabcat', {'v': 1, 'ops': ops})
            sent += 1
        return sent


# ---------- one step to undo (corecat's steps: a tool's change undone or redone at once) ----------
# A part's record: which part (the account's own data, or a share), the steps there and back, and what each thing they touch was
# before and after (its own fields and its parent; a Recently deleted entry: there or not). An undo puts `back` (a redo `fwd`) on the
# part as it is now, leaving out the steps of whatever was changed since: one now unlike `after` (a redo: `before`).

def touched(ops) -> set:
    out = set()
    for op in ops:
        if op.get('o') in ('add', 'move', 'set', 'del'):
            out.add(op['id'])
        elif op.get('o') == 'trash+':
            out.add('trash:' + str((op.get('e') or {}).get('id')))
        elif op.get('o') == 'trash-':
            out.add('trash:' + str(op.get('id')))
        elif op.get('o') == 'look':
            out.update('look:' + k for k in op.get('f') or {})
    return out


def key_of(op):
    o = op.get('o')
    if o == 'trash+':
        return 'trash:' + str((op.get('e') or {}).get('id'))
    if o == 'trash-':
        return 'trash:' + str(op.get('id'))
    if o == 'look':  # (one setting a step: split_look)
        return 'look:' + next(iter(op.get('f') or {}), '')
    return op.get('id')


def split_look(ops) -> list:
    """A settings step made one a setting, each undone (or left, changed since) on its own"""
    return [x for op in ops for x in ([{'o': 'look', 'f': {k: v}} for k, v in (op.get('f') or {}).items()] if op.get('o') == 'look' else [op])]


def snap(doc, keys) -> dict:
    """What each of `keys` is in `doc`: a node's own fields and parent (None: not there); a Recently deleted entry's, there or not"""
    out, trash = {}, {e.get('id') for e in doc['trash']}
    for k in keys:
        if k.startswith('trash:'):
            out[k] = k[6:] in trash
        elif k.startswith('look:'):
            out[k] = doc['look'].get(k[5:])
        else:
            r = locate(doc, k)
            out[k] = r and {'f': own(r['node']), 'p': r['parent']['id'] if r['parent'] else None}
    return out


def record(part, before, after, ops) -> dict:
    ops, back = split_look(ops), split_look(diff(after, before))
    keys = sorted(touched(ops) | touched(back))
    return {'part': part, 'fwd': ops, 'back': back, 'before': snap(before, keys), 'after': snap(after, keys)}


def redo(core, uid_, change, direction) -> tuple[int, list]:
    """One record undone ('undo') or done again ('redo') on its part as it is now: (how many things put back, [{id, why}] left)"""
    board = Board(core, uid_)
    part = change.get('part')
    if part == 'mine':
        doc = board.mine
    elif part in board.shares:
        if board.shares[part]['role'] == 'viewer':
            return 0, [{'id': part, 'why': 'the shared workspace is only for viewing now'}]
        doc = board.shares[part]['part']
    else:
        return 0, [{'id': str(part), 'why': 'no longer shared with this account'}]
    ops, want = (change['back'], change['after']) if direction == 'undo' else (change['fwd'], change['before'])
    now = snap(doc, list(want))
    stale = {k for k, v in want.items() if now.get(k) != v}
    go = [op for op in ops if key_of(op) not in stale]
    if go:
        if part == 'mine':
            core.sync_put(uid_, 'tabcat', {'v': 1, 'ops': go})
        else:
            core.share_put(uid_, 'tabcat', part, {'v': 1, 'ops': go})
    return len(set(want) - stale), [{'id': k, 'why': 'changed since'} for k in sorted(stale)]


def remove(doc, id_):
    r = locate(doc, id_)
    if r:
        r['list'].pop(r['index'])
    return r and r['node']


def add_trash(doc, entries):
    """Entries in (trash.ts addTrash): one inside another deleted at the same time is in that one already; one of a node deleted before,
    replaced"""
    ids = {e['node']['id'] for e in entries}
    add = [e for e in entries if not any(a['id'] in ids for a in e['trail'])]
    again = {e['node']['id'] for e in add}
    doc['trash'] = [*reversed(add), *[e for e in doc['trash'] if (e.get('node') or {}).get('id') not in again]]


# ---------- Recently deleted (trash.ts) ----------

def trash_entry(doc, id_):
    r = locate(doc, id_)
    if not r:
        return None
    trail = [{'id': a['id'], 'type': a['type'], 'name': a.get('name', ''), **({'symbol': a['symbol']} if a.get('symbol') else {})} for a in r['ancestors']]
    return {'id': uid(), 'node': copy.deepcopy(r['node']), 'parentId': r['parent']['id'] if r['parent'] else None, 'index': r['index'],
            'trail': trail, 'deletedAt': int(time.time() * 1000)}


def listed(doc) -> list:
    """Recently deleted as the dashboard lists it: not on the board again, not older than 30 days, newest first"""
    since = (time.time() - TRASH_DAYS * 86400) * 1000
    return [e for e in doc['trash'] if isinstance(e, dict) and isinstance(e.get('node'), dict) and (e.get('deletedAt') or 0) >= since
            and not locate(doc, e['node'].get('id'))]


def put_back(doc, e):
    """Where entry `e` goes back (trash.ts putBack): (parent id, index), the node put there in `doc`; or None"""
    node = normalize(copy.deepcopy(e['node']))
    if not node:
        return None
    if insert(doc, e.get('parentId'), node, e.get('index')):
        return e.get('parentId'), _index(doc, node['id'])

    def into(n):
        c = n
        while c:
            if node['type'] in ACCEPTS[c['type']]:
                return c
            c = (kids(c) or [None])[0]
        return None
    for a in reversed((e.get('trail') or [])[:-1]):
        r = locate(doc, a.get('id'))
        at = r and into(r['node'])
        if at and insert(doc, at['id'], node, None if at['id'] == a.get('id') else 0):
            return at['id'], _index(doc, node['id'])
    if node['type'] == 'workspace':
        return (None, _index(doc, node['id'])) if insert(doc, None, node, e.get('index')) else None
    # (the dashboard makes a category and a group if the first workspace has none: here the first place there is, nothing made)
    for w in doc['workspaces']:
        at = into(w)
        if at and insert(doc, at['id'], node, 0):
            return at['id'], 0
    return None


def _index(doc, id_) -> int:
    return locate(doc, id_)['index']


# ---------- names ----------

def group_key(g) -> str:
    return f"{(g.get('name') or '').strip().lower()}|{g.get('symbol') or ''}"


def groups(doc) -> list:
    return [g for w in doc['workspaces'] for c in w['categories'] for g in c['groups']]


def apart(doc, name: str, symbol: str = '', not_id=None) -> str:
    """A group's name that no other group has with the same symbol (model.ts keepGroupsApart): `name`, or "name 2", "name 3", ..."""
    taken = {group_key(g) for g in groups(doc) if g['id'] != not_id}
    base = name.strip()
    if group_key({'name': base, 'symbol': symbol}) not in taken:
        return base
    i = 2
    while group_key({'name': f'{base} {i}', 'symbol': symbol}) in taken:
        i += 1
    return f'{base} {i}'


def place(ancestors) -> str:
    """Where a node is, as the board shows it: "Workspace › Category › Group › Folder\""""
    return ' › '.join((a.get('name') or '') for a in ancestors)


def dumps(x) -> str:
    return json.dumps(x, ensure_ascii=False, separators=(',', ':'))
