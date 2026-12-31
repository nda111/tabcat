"""tabcat's tools (corecat's @app.tool): what a model may do on the person's board, as the account and as tabcat, covering what a person
can do in tabcat's pages (csw-studio .claude/tasks/04_ask_everything.md; the audit: tabcat .claude/tasks/67_tools_for_every_action.md).
Reads: the open tabs of their browsers, a search, the workspaces, a workspace's groups, a group's tabs, Recently deleted, the settings,
the list of browsers. Changes, each made on the board as the dashboard shows it and sent as the dashboard sends one (board.Board), each
kept as one corecat step (tabcat_undo, AskBox's Undo; see board.record): save tabs, move anything (and sort, by order), edit fields in
bulk (names, addresses, notes, symbols, colours), rename, make a workspace, category, group or folder, move to Recently deleted, put
back, delete for good, change the settings, change the list of browsers. Shared workspaces too, as the account may: a viewer reads only.
Shared workspaces and the mailbox: sharing.py; export and import: files.py; opening and closing tabs (an open dashboard does it):
page_tools.py.

Nodes are named by id (each read gives them); a name is taken too where it's the only one of its kind. Lists: at most 200, with the
total and how to see the rest. Arguments are flat (corecat's): a bulk change gives one value for all, or a list of one each."""
import time

from corecat import Result, ToolError, views as V
from fastapi import HTTPException

from . import board as B
from .plugin import _devices, app

MOST = 200
KIND_KO = {'workspace': '작업 공간', 'category': '카테고리', 'group': '그룹', 'folder': '폴더', 'link': '탭'}
KIND_EN = {'workspace': 'workspace', 'category': 'category', 'group': 'group', 'folder': 'folder', 'link': 'tab'}
TOUCH_READ = {'en': 'your tabcat board', 'ko': 'tabcat 보드'}
TOUCH_CHANGE = {'en': 'your tabcat board (each change can be undone at once)', 'ko': 'tabcat 보드 (바꾼 것은 한 번에 되돌릴 수 있음)'}


def _board(call_or_user) -> B.Board:
    uid = (call_or_user.user if hasattr(call_or_user, 'user') else call_or_user)['id']
    return B.Board(app.core, uid)


def _doc(call_or_user):
    return _board(call_or_user).doc


def _own(doc):
    """The workspaces on the board, the account's own and those shared with it (one whose data isn't here aside)"""
    return [w for w in doc['workspaces'] if not w.get('stub')]


def _shared_mark(board, w) -> dict:
    sid = w.get('share')
    return {'shared': True, 'role': board.shares[sid]['role']} if sid in board.shares else {}


def _save(board, call, label, out):
    """The board's changes sent, kept as one step to undo (Result(undo=step)); or ToolError saying why not (a viewer's, say)"""
    with call.core.step(call, label) as step:
        try:
            board.save(step.undo)
        except HTTPException as e:
            raise ToolError({403: 'not-allowed', 404: 'not-found', 413: 'too-big', 507: 'too-big'}.get(e.status_code, 'failed'),
                            str(e.detail)[:300]) from None
    return Result(data=out, undo=step)


@app.undo
def _undo(user, changes, direction):
    """A step of tabcat's tools undone or done again, part by part: what was changed since stays as it is (skipped)"""
    from .page_tools import tabs_redo
    from .sharing import share_role_redo
    done, skipped = 0, []
    tabs = [c for c in changes if c.get('part') == 'tabs']
    if tabs:  # (a page tool's: its dashboard undoes them, all at once)
        n, left = tabs_redo(user, tabs, direction)
        done += n
        skipped += left
    for c in changes:
        part = c.get('part')
        if part == 'tabs':
            continue
        n, left = (_browsers_redo(user['id'], c, direction) if part == 'browsers' else share_role_redo(user['id'], c, direction) if part == 'share-role'
                   else B.redo(app.core, user['id'], c, direction))
        done += n
        skipped += left
    return {'done': done, 'skipped': skipped}


def _marks(board) -> list:
    """The ids of what the board's changes touch (each part's): marked in the page while its card is asked about"""
    mine, theirs = board.changes()
    ids = B.touched(mine) | {i for ops in theirs.values() for i in B.touched(ops)}
    return sorted(i for i in ids if ':' not in i)[:1000]


def _card_of(fn):
    """A card (corecat's card=): fn(board, args, lang) makes the change on a board of its own and gives its words (or words and a
    view); the card marks what the change touches (V.Card marks, 1.13)"""
    def card(user, args, lang):
        board = _board(user)
        out = fn(board, args, lang)
        text, view = out if isinstance(out, tuple) else (out, None)
        return V.Card(text, view=view, marks=_marks(board))
    card.made = fn
    return card


def _shared_asks(card):
    """A light tool's asks= (corecat 1.13.0): this call asks, as an ordinary change, when what it changes is in a shared workspace (seen by
    the others in it); made on a board of its own, as its card is. Refused (a viewer's, say): it asks, and its card says why"""
    def asks(user, args):
        board = _board(user)
        try:
            card.made(board, args, 'en')
        except ToolError:
            return True
        return bool(board.changes()[1])
    return asks


def _check(board):
    try:
        board.check()
    except HTTPException as e:
        raise ToolError('not-allowed', str(e.detail)[:300]) from None


def _find(doc, ref, kinds, what='node'):
    """The node `ref` names (its id; or its name, the only one of those kinds by it) among the account's own workspaces: locate()'s"""
    ref = ' '.join(str(ref or '').split())
    if not ref:
        raise ToolError('bad-args', f'Say which {what}: its id, from the tools that list them.')
    own = {w['id'] for w in _own(doc)}
    r = B.locate(doc, ref)
    if r and r['node']['type'] in kinds and (r['node']['id'] if r['node']['type'] == 'workspace' else (r['ancestors'] or [{}])[0].get('id')) in own:
        return r
    named = [(n, a) for n, a in B.walk(_own(doc)) if n['type'] in kinds and (n.get('name') or '').strip().casefold() == ref.casefold()]
    if len(named) == 1:
        return B.locate(doc, named[0][0]['id'])
    if len(named) > 1:
        raise ToolError('bad-args', f'{len(named)} are called {ref!r}: give the id of one. '
                        + '; '.join(f"{n['id']} in {B.place(a) or 'the board'}" for n, a in named[:10]))
    raise ToolError('not-found', f'No {what} has the id or name {ref!r}.'
                    + ' Use tabcat_search or tabcat_workspaces to find it.')


def _page(items, offset, limit, key, narrow):
    total = len(items)
    offset = max(0, int(offset or 0))
    limit = min(MOST, max(1, int(limit or MOST)))
    out = {key: items[offset:offset + limit], 'total': total}
    rest = total - offset - len(out[key])
    if rest > 0:
        out['more'] = f'{rest} more: ask again with offset {offset + limit}{narrow}.'
    return out


def _tabs_in(node):
    return sum(1 for n, _ in B.walk(B.kids(node) or []) if n['type'] == 'link')


def _say(lang, en, ko):
    return ko if lang == 'ko' else en


def _quote(s):
    return f'“{s}”'


def _name_of(n, lang):
    return f"{_say(lang, KIND_EN, KIND_KO)[n['type']]} {_quote(n.get('name') or n.get('url') or '')}"


# ---------- reading ----------

@app.tool('list_tabs', "List the tabs open in the person's browsers, each with its browser, window, title and address.",
          params={'browser': {'type': 'string', 'description': "Only this browser's tabs: its name, as tabcat shows it"},
                  'offset': {'type': 'integer', 'description': 'Skip this many (to see past the first 200)'}},
          optional=('browser', 'offset'), kind='read', touches={'en': 'the tabs open in your browsers, in tabcat', 'ko': 'tabcat의 브라우저별 열린 탭'}, label={'en': 'List open tabs', 'ko': '열린 탭 보기'})
def list_tabs(call):
    """Each tab open in the account's browsers, as the open tabs panel shows them: browsers still signed in, those hidden from the
    panel left out; `window`, a browser's windows counted from 1 in their order there"""
    devices = [d for d in _devices(call.user['id'], call.core.db) if not d['hidden']]
    want = ' '.join(str(call.args.get('browser') or '').split()).casefold()
    if want:
        names = list(dict.fromkeys(d['name'] for d in devices))
        devices = [d for d in devices if d['name'].casefold() == want]
        if not devices:
            raise ToolError('not-found', f"No browser called {call.args['browser']!r} has its tabs in tabcat's open tabs panel. "
                            + (f"The browsers: {', '.join(names)}." if names else 'No browser has its tabs in tabcat now.'))
    tabs = [{'browser': d['name'], 'window': i, 'title': t['title'], 'url': t['url']}
            for d in devices for i, w in enumerate(d.get('windows') or [], 1) for t in w['tabs']]
    return _page(tabs, call.args.get('offset'), MOST, 'tabs', '' if want else ', or give one browser')


# (sites as Korean names them, and what their pages' titles and addresses have: "유튜브 탭" finds YouTube's)
SITES = {k: tuple(v.split()) for k, v in {
    '유튜브': 'youtube youtu.be', '구글': 'google', '지메일': 'gmail mail.google', '깃허브': 'github', '깃헙': 'github', '네이버': 'naver',
    '카카오': 'kakao', '노션': 'notion', '피그마': 'figma', '슬랙': 'slack', '디스코드': 'discord', '트위터': 'twitter x.com',
    '인스타그램': 'instagram', '인스타': 'instagram', '페이스북': 'facebook', '레딧': 'reddit', '넷플릭스': 'netflix', '아마존': 'amazon',
    '쿠팡': 'coupang', '위키백과': 'wikipedia', '위키피디아': 'wikipedia', '위키': 'wiki', '스택오버플로': 'stackoverflow', '링크드인': 'linkedin',
    '미디엄': 'medium', '챗지피티': 'chatgpt', '드롭박스': 'dropbox', '트렐로': 'trello', '지라': 'jira atlassian', '캐글': 'kaggle',
    '코세라': 'coursera', '아카이브': 'arxiv', '부킹닷컴': 'booking', '에어비앤비': 'airbnb', '스포티파이': 'spotify', '트위치': 'twitch',
}.items()}


@app.tool('search', 'Find saved tabs, folders, groups and workspaces on the board, and open tabs, whose title or address has all the words (a site by its name, in English or Korean: youtube, 유튜브); each with its id and place.',
          params={'words': {'type': 'string', 'description': 'Words to look for, in any case'},
                  'where': {'type': 'string', 'enum': ['all', 'saved', 'open'], 'description': 'saved: the board only; open: the browsers\' open tabs only (default all)'},
                  'limit': {'type': 'integer', 'description': 'At most this many (default 50, at most 200)'}},
          optional=('where', 'limit'), kind='read', touches=TOUCH_READ, label={'en': 'Search the board', 'ko': '보드 검색'})
def search(call):
    words = str(call.args['words']).casefold().split()
    if not words:
        raise ToolError('bad-args', 'Give some words to look for.')
    where = call.args.get('where') or 'all'
    alts = [(w, *SITES.get(w.strip('\'"“”‘’.,'), ())) for w in words]  # (a site's Korean name finds its English name and host too)
    has = lambda *texts: all(any(x in (t or '').casefold() for x in ws for t in texts) for ws in alts)
    found = []
    if where != 'open':
        for n, a in B.walk(_own(_doc(call))):
            if n['type'] == 'link':
                if has(n.get('name'), n.get('url'), n.get('description')):
                    found.append({'kind': 'tab', 'id': n['id'], 'title': n.get('name') or '', 'url': n.get('url') or '', 'place': B.place(a)})
            elif has(n.get('name')):
                found.append({'kind': n['type'], 'id': n['id'], 'title': n.get('name') or '', 'place': B.place(a)})
    if where != 'saved':
        for d in _devices(call.user['id'], call.core.db):
            if d['hidden']:
                continue
            for i, w in enumerate(d.get('windows') or [], 1):
                for t in w['tabs']:
                    if has(t['title'], t['url']):
                        found.append({'kind': 'open tab', 'title': t['title'], 'url': t['url'], 'browser': d['name'], 'window': i})
    limit = min(MOST, max(1, int(call.args.get('limit') or 50)))
    out = {'found': found[:limit], 'total': len(found)}
    if len(found) > limit:
        out['more'] = f'{len(found) - limit} more: use more words, or where saved / open' + (f', or limit up to {MOST}' if limit < MOST else '') + '.'
    return out


@app.tool('workspaces', "List the board's workspaces (its own and those shared with the person), each with its id, its categories and how many groups and tabs it has.",
          kind='read', touches=TOUCH_READ, label={'en': 'List workspaces', 'ko': '작업 공간 보기'})
def workspaces(call):
    board = _board(call)
    return {'workspaces': [{'id': w['id'], 'name': w.get('name') or '', 'symbol': w.get('symbol') or '', **_shared_mark(board, w),
                            'categories': [{'id': c['id'], 'name': c.get('name') or '', 'groups': len(c['groups'])} for c in w['categories']],
                            'tabs': _tabs_in(w)} for w in _own(board.doc)]}


@app.tool('groups', "List a workspace's groups, each with its id, its category and how many tabs it has.",
          params={'workspace': {'type': 'string', 'description': "The workspace's id (or its name)"},
                  'category': {'type': 'string', 'description': "Only this category's: its id (or its name)"},
                  'offset': {'type': 'integer', 'description': 'Skip this many (to see past the first 200)'}},
          optional=('category', 'offset'), kind='read', touches=TOUCH_READ, label={'en': 'List groups', 'ko': '그룹 보기'})
def groups_(call):
    doc = _doc(call)
    w = _find(doc, call.args['workspace'], ('workspace',), 'workspace')['node']
    cats = w['categories']
    if call.args.get('category'):
        c = _find(doc, call.args['category'], ('category',), 'category')
        if c['parent']['id'] != w['id']:
            raise ToolError('not-found', f"That category isn't in the workspace {_quote(w.get('name'))}.")
        cats = [c['node']]
    rows = [{'id': g['id'], 'name': g.get('name') or '', 'symbol': g.get('symbol') or '', 'category': c.get('name') or '', 'tabs': _tabs_in(g)}
            for c in cats for g in c['groups']]
    return {'workspace': w.get('name') or '', **_page(rows, call.args.get('offset'), MOST, 'groups', ', or give one category')}


@app.tool('group', "List a group's (or a folder's) tabs and folders in order, each with its id, title and address.",
          params={'group': {'type': 'string', 'description': "The group's or folder's id (or its name)"},
                  'offset': {'type': 'integer', 'description': 'Skip this many (to see past the first 200)'}},
          optional=('offset',), kind='read', touches=TOUCH_READ, label={'en': "List a group's tabs", 'ko': '그룹의 탭 보기'})
def group(call):
    board = _board(call)
    r = _find(board.doc, call.args['group'], ('group', 'folder'), 'group or folder')
    g = r['node']
    rows = []
    for n, a in B.walk(g['items']):
        inside = ' › '.join(x.get('name') or '' for x in a)
        row = {'id': n['id'], 'kind': 'tab' if n['type'] == 'link' else 'folder', 'title': n.get('name') or ''}
        if n['type'] == 'link':
            row['url'] = n.get('url') or ''
        if inside:
            row['in'] = inside
        rows.append(row)
    head = {'id': g['id'], 'name': g.get('name') or '', 'place': B.place(r['ancestors'])}
    if g.get('note'):
        head['note'] = g['note']
    if (role := board.role(g['id'])) != 'own':
        head.update(shared=True, role=role)
    return {**head, **_page(rows, call.args.get('offset'), MOST, 'items', '')}


@app.tool('recently_deleted', 'List what was moved to Recently deleted in the last 30 days, newest first, each with its id (for tabcat_restore) and where it was. Asked to put back what was deleted, call this first, then tabcat_restore the one meant (the newest when they say "what I just deleted"), without asking which.',
          params={'offset': {'type': 'integer', 'description': 'Skip this many (to see past the first 200)'}},
          optional=('offset',), kind='read', touches=TOUCH_READ, label={'en': 'List Recently deleted', 'ko': '최근 삭제 보기'})
def recently_deleted(call):
    rows = []
    for e in B.listed(_doc(call)):
        n = e['node']
        row = {'id': e['id'], 'kind': KIND_EN.get(n.get('type'), n.get('type')), 'title': n.get('name') or n.get('url') or '',
               'from': ' › '.join(a.get('name') or '' for a in e.get('trail') or []),
               'deleted': time.strftime('%Y-%m-%d %H:%M', time.localtime((e.get('deletedAt') or 0) / 1000))}
        if n.get('type') == 'link':
            row['url'] = n.get('url') or ''
        elif B.kids(n):
            row['tabs'] = _tabs_in(n)
        rows.append(row)
    return _page(rows, call.args.get('offset'), MOST, 'deleted', '')


# ---------- changing ----------
# (each: the change made on a Board (as the dashboard shows it), checked, and, for the tool itself, saved; its card makes the same change
# on a board of its own and says what it was)

def _new_group_in(doc, workspace, category, name):
    """A new group's (category located, its name): in `category`, or the first category of `workspace`, or of the first workspace"""
    name = ' '.join(str(name or '').split())[:200]
    if not name:
        raise ToolError('bad-args', "Give the group's name.")
    if category:
        cat = _find(doc, category, ('category',), 'category')
    else:
        w = _find(doc, workspace, ('workspace',), 'workspace')['node'] if workspace else next(iter(_own(doc)), None)
        if not w or not w['categories']:
            raise ToolError('not-found', 'No category to put a group in: make one in tabcat first.')
        cat = B.locate(doc, w['categories'][0]['id'])
    return cat, name


def _new_group(doc, cat, name, symbol=''):
    g = {'id': B.uid(), 'type': 'group', 'name': B.apart(doc, name, symbol), 'symbol': symbol, 'color': '', 'note': '', 'column': 0, 'items': []}
    cat['node']['groups'].append(g)
    return g


def _urls(args):
    urls = [' '.join(str(u).split()) for u in args['urls']]
    if not urls or any(not u for u in urls):
        raise ToolError('bad-args', 'Give one address or more, none empty.')
    if len(urls) > MOST:
        raise ToolError('too-big', f'At most {MOST} at once.')
    if any(len(u) > 4000 or ':' not in u or u.startswith('about:blank') for u in urls):
        raise ToolError('bad-args', 'Each address is whole, as a browser shows it (https://...).')
    titles = [' '.join(str(t).split())[:300] for t in (args.get('titles') or [])]
    if titles and len(titles) != len(urls):
        raise ToolError('bad-args', 'titles: one for each address, in the same order (or none).')
    return urls, titles


def _do_save(board, args):
    doc = board.doc
    urls, titles = _urls(args)
    if args.get('group') and args.get('new_group'):
        raise ToolError('bad-args', 'Give group or new_group, not both.')
    made = None
    if args.get('new_group'):
        cat, name = _new_group_in(doc, args.get('workspace'), None, args['new_group'])
        holder = made = _new_group(doc, cat, name)
    elif args.get('group'):
        holder = _find(doc, args['group'], ('group', 'folder'), 'group or folder')['node']
    else:  # (the default group, as the extension saves; else the first)
        d = doc['look'].get('defaultGroupId')
        r = d and B.locate(doc, d)
        holder = r['node'] if r and r['node']['type'] in ('group', 'folder') else next((g for w in _own(doc) for c in w['categories'] for g in c['groups']), None)
        if not holder:
            raise ToolError('not-found', 'The board has no group: give new_group to make one.')
    ids = []
    for i, u in enumerate(urls):
        link = {'id': B.uid(), 'type': 'link', 'url': u, 'name': (titles[i] if titles else '') or u, 'icon': '', 'description': '',
                'createdAt': int(time.time() * 1000)}
        holder['items'].append(link)
        ids.append(link['id'])
    _check(board)
    return holder, made, urls, ids


@_card_of
def _save_card(board, args, lang):
    holder, made, urls, _ = _do_save(board, args)
    cat = B.locate(board.doc, holder['id'])['parent'] if made else None
    where = (_say(lang, f'a new group {_quote(made["name"])} in {_quote(cat.get("name"))}', f'{_quote(cat.get("name"))}의 새 그룹 {_quote(made["name"])}')
             if made else _name_of(holder, lang))
    listed = '\n'.join(f'- {u}' for u in urls[:20]) + (f'\n- … +{len(urls) - 20}' if len(urls) > 20 else '')
    return _say(lang, f'Save {len(urls)} tab(s) into {where}:\n{listed}', f'{where}에 탭 {len(urls)}개 저장:\n{listed}')


@app.tool('save_tabs', 'Save addresses as tabs at the end of a group or folder (or of a new group); gives back their ids.',
          params={'urls': {'type': 'array', 'items': {'type': 'string'}, 'description': 'The addresses, whole (https://...)'},
                  'titles': {'type': 'array', 'items': {'type': 'string'}, 'description': 'Their titles, one each in the same order (default: the address)'},
                  'group': {'type': 'string', 'description': "Into this group or folder: its id (or its name). Neither this nor new_group: the default group, as the extension saves"},
                  'new_group': {'type': 'string', 'description': 'Into a new group of this name'},
                  'workspace': {'type': 'string', 'description': "The new group's workspace (its first category): its id (or its name); default the first"}},
          optional=('titles', 'group', 'new_group', 'workspace'), kind='light', step=True, touches=TOUCH_CHANGE, card=_save_card, asks=_shared_asks(_save_card), label={'en': 'Save tabs', 'ko': '탭 저장'})
def save_tabs(call):
    board = _board(call)
    holder, _, _, ids = _do_save(board, call.args)
    return _save(board, call, {'en': f'Save {len(ids)} tab(s)', 'ko': f'탭 {len(ids)}개 저장'},
                 {'saved': len(ids), 'into': holder.get('name') or '', 'group': holder['id'], 'ids': ids})


def _do_move(board, args):
    doc = board.doc
    to = _find(doc, args['to'], ('group', 'folder'), 'group or folder')['node']
    ids = list(dict.fromkeys(' '.join(str(i).split()) for i in args['ids']))
    if not ids:
        raise ToolError('bad-args', 'Give the ids of the tabs or folders to move.')
    if len(ids) > MOST:
        raise ToolError('too-big', f'At most {MOST} at once.')
    pos = args.get('position')
    names = []
    for k, id_ in enumerate(ids):
        n = _find(doc, id_, ('link', 'folder'), 'tab or folder')['node']
        if not B.move(doc, n['id'], to['id'], None if pos is None else max(0, int(pos)) + k):
            raise ToolError('bad-args', f"{_name_of(n, 'en')} can't go there: not into itself, and folders at most {B.MAX_FOLDER_DEPTH} deep.")
        names.append(n)
    _check(board)
    return to, names


@_card_of
def _move_card(board, args, lang):
    to, names = _do_move(board, args)
    listed = '\n'.join(f'- {_name_of(n, lang)}' for n in names[:20]) + (f'\n- … +{len(names) - 20}' if len(names) > 20 else '')
    return _say(lang, f'Move {len(names)} into {_name_of(to, lang)}:\n{listed}', f'{_name_of(to, lang)}(으)로 {len(names)}개 옮기기:\n{listed}')


@app.tool('move_tabs', 'Move saved tabs or folders, by their ids, into a group or folder, at a position or at its end.',
          params={'ids': {'type': 'array', 'items': {'type': 'string'}, 'description': 'The ids of the tabs or folders, in the order they are to be'},
                  'to': {'type': 'string', 'description': 'The group or folder: its id (or its name)'},
                  'position': {'type': 'integer', 'description': 'Where among its items, from 0 (default: the end)'}},
          optional=('position',), kind='light', step=True, touches=TOUCH_CHANGE, card=_move_card, asks=_shared_asks(_move_card), label={'en': 'Move saved tabs', 'ko': '저장한 탭 옮기기'})
def move_tabs(call):
    board = _board(call)
    to, names = _do_move(board, call.args)
    return _save(board, call, {'en': f'Move {len(names)} into {_name_of(to, "en")}', 'ko': f'{_name_of(to, "ko")}(으)로 {len(names)}개 옮기기'},
                 {'moved': len(names), 'into': to.get('name') or '', 'to': to['id']})


def _do_rename(board, args):
    doc = board.doc
    n = _find(doc, args['id'], B.KINDS, 'node')['node']
    was = n.get('name') or ''
    name = ' '.join(str(args['name']).split())[:200]
    if not name:
        raise ToolError('bad-args', 'Give the new name.')
    if n['type'] == 'group':
        name = B.apart(doc, name, n.get('symbol') or '', not_id=n['id'])
    shown = {**n}
    n['name'] = name
    _check(board)
    return shown, was, name


@_card_of
def _rename_card(board, args, lang):
    n, _, name = _do_rename(board, args)
    return _say(lang, f'Rename {_name_of(n, lang)} to {_quote(name)}', f'{_name_of(n, lang)} 이름을 {_quote(name)}(으)로 바꾸기')


@app.tool('rename', 'Rename a workspace, category, group, folder or saved tab, by its id; a group named like another gets a number.',
          params={'id': {'type': 'string', 'description': 'Its id'}, 'name': {'type': 'string', 'description': 'The new name'}},
          kind='light', step=True, touches=TOUCH_CHANGE, card=_rename_card, asks=_shared_asks(_rename_card), label={'en': 'Rename', 'ko': '이름 바꾸기'})
def rename(call):
    board = _board(call)
    n, _, name = _do_rename(board, call.args)
    return _save(board, call, {'en': f'Rename to {_quote(name)}', 'ko': f'{_quote(name)}(으)로 이름 바꾸기'}, {'id': n['id'], 'name': name})


def _do_make(board, args):
    doc = board.doc
    cat, name = _new_group_in(doc, args.get('workspace'), args.get('category'), args['name'])
    symbol = str(args.get('symbol') or '').strip()
    if len(symbol) > 32:
        raise ToolError('bad-args', 'symbol: one emoji or letter.')
    g = _new_group(doc, cat, name, symbol)
    _check(board)
    return cat['node'], g


@_card_of
def _make_card(board, args, lang):
    cat, g = _do_make(board, args)
    return _say(lang, f'Make a group {_quote(g["name"])} in the category {_quote(cat.get("name"))}', f'카테고리 {_quote(cat.get("name"))}에 그룹 {_quote(g["name"])} 만들기')


@app.tool('make_group', 'Make an empty group at the end of a category (or of a workspace\'s first category); gives back its id.',
          params={'name': {'type': 'string', 'description': "The group's name"},
                  'workspace': {'type': 'string', 'description': 'In its first category: its id (or its name); default the first workspace'},
                  'category': {'type': 'string', 'description': 'In this category: its id (or its name)'},
                  'symbol': {'type': 'string', 'description': 'An emoji or a letter shown before its name'}},
          optional=('workspace', 'category', 'symbol'), kind='light', step=True, touches=TOUCH_CHANGE, card=_make_card, asks=_shared_asks(_make_card), label={'en': 'Make a group', 'ko': '그룹 만들기'})
def make_group(call):
    board = _board(call)
    cat, g = _do_make(board, call.args)
    return _save(board, call, {'en': f'Make the group {_quote(g["name"])}', 'ko': f'그룹 {_quote(g["name"])} 만들기'},
                 {'id': g['id'], 'name': g['name'], 'category': cat.get('name') or ''})


def _do_trash(board, args):
    doc = board.doc
    ids = list(dict.fromkeys(' '.join(str(i).split()) for i in args['ids']))
    if not ids:
        raise ToolError('bad-args', 'Give the ids of what to move to Recently deleted.')
    if len(ids) > MOST:
        raise ToolError('too-big', f'At most {MOST} at once.')
    found = [_find(doc, i, B.KINDS, 'node') for i in ids]
    for r in found:
        if r['node']['type'] == 'workspace' and r['node'].get('share'):
            raise ToolError('not-allowed', f"{_quote(r['node'].get('name'))} is a shared workspace: leave it (or, its owner, delete it for everyone) in tabcat.")
    entries = []
    for r in found:
        e = B.trash_entry(doc, r['node']['id'])
        if not e:
            continue  # (inside another picked: in that one already)
        if len(_own(doc)) == 1 and e['node']['type'] == 'workspace':
            raise ToolError('not-allowed', 'The last workspace stays: the board always has one.')
        B.remove(doc, r['node']['id'])
        entries.append(e)
    B.add_trash(doc, entries)
    _check(board)
    return [e for e in entries if not any(a['id'] in {x['node']['id'] for x in entries} for a in e['trail'])]


@_card_of
def _trash_card(board, args, lang):
    entries = _do_trash(board, args)
    listed = '\n'.join(f'- {_name_of(e["node"], lang)}' + (_say(lang, f' ({_tabs_in(e["node"])} tabs)', f' (탭 {_tabs_in(e["node"])}개)') if B.kids(e['node']) else '')
                       for e in entries[:20])
    return _say(lang, f'Move {len(entries)} to Recently deleted (kept 30 days):\n{listed}', f'{len(entries)}개를 최근 삭제로 옮기기 (30일 보관):\n{listed}')


@app.tool('trash', 'Move workspaces, categories, groups, folders or saved tabs, by their ids, to Recently deleted, where they stay 30 days.',
          params={'ids': {'type': 'array', 'items': {'type': 'string'}, 'description': 'Their ids'}},
          kind='change', step=True, touches=TOUCH_CHANGE, card=_trash_card, label={'en': 'Move to Recently deleted', 'ko': '최근 삭제로 옮기기'})
def trash(call):
    board = _board(call)
    entries = _do_trash(board, call.args)
    return _save(board, call, {'en': f'Move {len(entries)} to Recently deleted', 'ko': f'{len(entries)}개를 최근 삭제로 옮기기'},
                 {'deleted': [{'entry': e['id'], 'kind': KIND_EN[e['node']['type']], 'title': e['node'].get('name') or e['node'].get('url') or ''} for e in entries],
                  'note': 'Put back with tabcat_restore and the entry id, within 30 days.'})


def _do_restore(board, args):
    doc = board.doc
    ref = str(args.get('id') or '').strip()
    shown = B.listed(doc)
    e = next((x for x in shown if x['id'] == ref), None) or next((x for x in shown if x['node'].get('id') == ref), None)
    if not e:
        raise ToolError('not-found', f'Nothing in Recently deleted has the id {ref!r}. Use tabcat_recently_deleted for the ids.')
    if B.put_back(doc, e) is None:
        raise ToolError('failed', 'There is no place left to put it back.')
    _check(board)
    return e


@_card_of
def _restore_card(board, args, lang):
    e = _do_restore(board, args)
    trail = ' › '.join(a.get('name') or '' for a in e.get('trail') or [])
    return _say(lang, f'Put back {_name_of(e["node"], lang)}' + (f' into {trail}' if trail else ''),
                f'{_name_of(e["node"], lang)} 복원' + (f' ({trail})' if trail else ''))


@app.tool('restore', 'Put something back from Recently deleted, by its id there (tabcat_recently_deleted lists them: call it first), where it was (or as near as is left). The person approves its card, so offer it rather than asking which.',
          params={'id': {'type': 'string', 'description': 'Its id in Recently deleted (tabcat_recently_deleted)'}},
          kind='light', step=True, touches=TOUCH_CHANGE, card=_restore_card, asks=_shared_asks(_restore_card), label={'en': 'Put back from Recently deleted', 'ko': '최근 삭제에서 복원'})
def restore(call):
    board = _board(call)
    e = _do_restore(board, call.args)
    after = _save(board, call, {'en': f'Put back {_name_of(e["node"], "en")}', 'ko': f'{_name_of(e["node"], "ko")} 복원'}, None)
    r = B.locate(board.doc, e['node']['id'])
    after.data = {'restored': e['node'].get('name') or e['node'].get('url') or '', 'id': e['node']['id'], 'place': B.place(r['ancestors'])}
    return after


# ---------- more of what a person can do in tabcat's pages (csw-studio .claude/tasks/04_ask_everything.md: one general tool an action,
# in bulk where a person would do many) ----------

FIELDS = {  # (what the dashboard's editor and note change on each kind: actions.ts, Editor.tsx, Note.tsx)
    'workspace': ('name', 'symbol', 'description'),
    'category': ('name',),
    'group': ('name', 'symbol', 'color', 'note'),
    'folder': ('name', 'symbol'),
    'link': ('name', 'url', 'description', 'symbol'),
}
LONGEST = {'name': 200, 'description': 2000, 'note': 100_000, 'url': 4000, 'symbol': 32}
NEW_NAME = {'workspace': ('My Workspace', '내 워크스페이스'), 'category': ('General', '일반'), 'folder': ('Folder', '폴더')}
INBOX = ('Inbox', '받은 탭')
FIELD_SAY = {'name': ('name', '이름'), 'url': ('address', '주소'), 'description': ('description', '설명'), 'note': ('note', '노트'),
             'symbol': ('symbol', '기호'), 'color': ('colour', '색')}


def _field(kind, k, v):
    """A field's value as the dashboard keeps it, or ToolError"""
    if k not in FIELDS[kind]:
        raise ToolError('bad-args', f"A {KIND_EN[kind]} has no {k}: it has {', '.join(FIELDS[kind])}.")
    v = '' if v is None else str(v)
    if k == 'note':
        v = v.replace('\r\n', '\n')
    elif k == 'description':
        v = v.strip()
    else:
        v = ' '.join(v.split())
    if len(v) > LONGEST.get(k, 200):
        raise ToolError('too-big', f'{k}: at most {LONGEST[k]} characters.')
    if k == 'color' and v == 'none':
        v = ''
    if k == 'color' and v and v not in B.COLORS:
        raise ToolError('bad-args', f"color: one of {', '.join(B.COLORS)}, or '' for none.")
    if k == 'url' and (':' not in v or v.startswith('about:blank')):
        raise ToolError('bad-args', 'url: whole, as a browser shows it (https://...).')
    if k == 'name' and not v and kind != 'link':
        raise ToolError('bad-args', 'A name can\'t be empty.')
    if k == 'symbol' and v.startswith('data:'):
        raise ToolError('bad-args', 'symbol: an emoji, a letter or a digit (a picture is chosen in tabcat itself).')
    return v


def _short(v, n=60):
    v = ' '.join(str(v).split())
    return v if len(v) <= n else v[:n - 1] + '…'


PLURAL = {'name': 'names', 'url': 'urls', 'description': 'descriptions', 'note': 'notes', 'symbol': 'symbols', 'color': 'colors'}


def _edits(args):
    """[(id, {field: value})] from the flat arguments: ids, and for each field one value for all (name) or one each in order (names)"""
    ids = [' '.join(str(i).split()) for i in args.get('ids') or []]
    if not ids:
        raise ToolError('bad-args', 'ids: what to change, by id.')
    if len(ids) > MOST:
        raise ToolError('too-big', f'At most {MOST} at once.')
    out = [(i, {}) for i in ids]
    for k, ks in PLURAL.items():
        if k in args and ks in args:
            raise ToolError('bad-args', f'Give {k} (the same for all) or {ks} (one each), not both.')
        if k in args:
            for _, f in out:
                f[k] = args[k]
        elif ks in args:
            vs = list(args[ks] or [])
            if len(vs) != len(ids):
                raise ToolError('bad-args', f'{ks}: one for each id, in the same order ({len(ids)}).')
            for (_, f), v in zip(out, vs):
                if v is not None:  # (None: that one's left as it is: the card's ticks)
                    f[k] = v
    return out


def _do_edit(board, args, keep_none=False):
    doc = board.doc
    done = []
    for id_, c in _edits(args):
        if keep_none and not c:
            continue
        n = _find(doc, id_, B.KINDS, 'node')['node']
        if n.get('stub'):
            raise ToolError('not-found', "That shared workspace's data isn't on this server.")
        shown = {**n}
        f = {k: _field(n['type'], k, v) for k, v in c.items()}
        if not f:
            raise ToolError('bad-args', f"Say what to change of {_name_of(n, 'en')}: {', '.join(FIELDS[n['type']])}.")
        if n['type'] == 'link' and 'name' in f and not f['name']:
            f['name'] = f.get('url') or n.get('url') or ''
        if n['type'] == 'group' and ('name' in f or 'symbol' in f):
            f['name'] = B.apart(doc, f.get('name', n.get('name') or ''), f.get('symbol', n.get('symbol') or ''), not_id=n['id'])
        f = {k: v for k, v in f.items() if v != (n.get(k) or '')}
        if f:
            n.update(f)
            done.append((shown, f))
    if not done:
        raise ToolError('bad-args', 'Nothing would change: each is so already.')
    _check(board)
    return done


@_card_of
def _edit_card(board, args, lang):
    done = _do_edit(board, args)
    def line(n, f):
        parts = []
        for k, v in f.items():
            what = _say(lang, *FIELD_SAY[k])
            parts.append(f'{what} → ' + (_say(lang, '(none)', '(없음)') if v == '' else _quote(_short(v)) if k != 'note' else _say(lang, f'{len(v)} characters', f'{len(v)}자')))
        return f"- {_name_of(n, lang)}: " + ', '.join(parts)
    listed = '\n'.join(line(n, f) for n, f in done[:20]) + (f'\n- … +{len(done) - 20}' if len(done) > 20 else '')
    text = _say(lang, f'Change {len(done)}:\n{listed}', f'{len(done)}개 바꾸기:\n{listed}')
    keys = [k for k in PLURAL if any(k in f for _, f in done)]
    rows = [{'id': n['id'], 'title': _name_of(n, lang), 'cells': {k: ((n.get(k) or ''), v) for k, v in f.items()}} for n, f in done]
    view = V.view(V.changes('edit', [{'key': k, 'label': _say(lang, *FIELD_SAY[k])} for k in keys], rows, lang=lang),
                  summary=_say(lang, f'Change {len(done)}', f'{len(done)}개 바꾸기'))
    return text, view


_EACH = lambda what: {'type': 'array', 'items': {'type': 'string'}, 'description': f'{what}: one for each id, in the same order'}


@app.tool('edit', "Change fields of saved things, many at once, by their ids: a tab's name, url, description or symbol; a group's name, symbol, color or note (markdown); a folder's name or symbol; a category's name; a workspace's name, symbol or description. A field given once is set on all of them (color: 'blue'); its plural gives one each, in the ids' order (names: [...]).",
          params={'ids': {'type': 'array', 'items': {'type': 'string'}, 'description': 'What to change'},
                  'name': {'type': 'string'}, 'names': _EACH('Names'), 'url': {'type': 'string'}, 'urls': _EACH("Tabs' addresses"),
                  'description': {'type': 'string'}, 'descriptions': _EACH('Descriptions'),
                  'note': {'type': 'string', 'description': "A group's whole note, in markdown (- [ ] a task, - [x] done)"}, 'notes': _EACH("Groups' notes"),
                  'symbol': {'type': 'string', 'description': "An emoji, a letter or a digit; '' for none"}, 'symbols': _EACH('Symbols'),
                  'color': {'type': 'string', 'enum': ['none', *B.COLORS], 'description': "A group's color"}, 'colors': _EACH("Groups' colors (none, " + ', '.join(B.COLORS) + ')')},
          optional=('name', 'names', 'url', 'urls', 'description', 'descriptions', 'note', 'notes', 'symbol', 'symbols', 'color', 'colors'),
          kind='change', step=True, touches=TOUCH_CHANGE, card=_edit_card, label={'en': 'Change saved things', 'ko': '저장한 항목 바꾸기'})
def edit(call):
    board = _board(call)
    keep = (call.answer.values.get('edit') or {}) if call.answer else None  # (the card's ticks: only what's still ticked, of what was shown)
    if keep is not None:
        plan = {n['id']: f for n, f in _do_edit(_board(call), call.args)}  # (the plan again, as the card made it, on a board of its own)
        ids = [i for i in plan if keep.get(i)]
        if not ids:
            raise ToolError('bad-args', 'Nothing was left ticked.')
        args = {'ids': ids}
        for k, ks in PLURAL.items():
            vals = [plan[i][k] if k in plan[i] and k in keep[i] else None for i in ids]
            if any(v is not None for v in vals):
                args[ks] = vals
        done = _do_edit(board, args, keep_none=True)
    else:
        done = _do_edit(board, call.args)
    one = done[0][0] if len(done) == 1 else None
    label = ({'en': f'Change {_name_of(one, "en")}', 'ko': f'{_name_of(one, "ko")} 바꾸기'} if one
             else {'en': f'Change {len(done)} things', 'ko': f'{len(done)}개 바꾸기'})
    return _save(board, call, label, {'changed': [{'id': n['id'], 'fields': sorted(f)} for n, f in done]})


def _do_make_node(board, args, lang='en'):
    doc = board.doc
    kind = args.get('kind')
    if kind not in ('workspace', 'category', 'folder'):
        raise ToolError('bad-args', 'kind: workspace, category or folder (a group: tabcat_make_group; tabs: tabcat_save_tabs).')
    ko = lang == 'ko'
    name = _field(kind, 'name', args.get('name') or NEW_NAME[kind][ko])
    node = {'id': B.uid(), 'type': kind, 'name': name}
    if kind == 'workspace':
        node.update(symbol=_field(kind, 'symbol', args.get('symbol')), description=_field(kind, 'description', args.get('description')),
                    categories=[{'id': B.uid(), 'type': 'category', 'name': NEW_NAME['category'][ko], 'groups': []}])
        inbox = node['categories'][0]
        parent = None
    elif kind == 'category':
        node['groups'] = []
        inbox = node
        parent = _find(doc, args.get('in'), ('workspace',), 'workspace')['node'] if args.get('in') else next(iter(_own(doc)), None)
        if not parent:
            raise ToolError('not-found', 'No workspace to put it in.')
    else:
        node.update(symbol=_field(kind, 'symbol', args.get('symbol')), items=[])
        inbox = None
        parent = _find(doc, args.get('in'), ('group', 'folder'), 'group or folder')['node'] if args.get('in') else None
        if not parent:
            raise ToolError('bad-args', 'in: the group or folder to make the folder in.')
    if inbox is not None:  # (a new workspace or category, as the dashboard makes one: with an Inbox to save into)
        inbox['groups'].append({'id': B.uid(), 'type': 'group', 'name': B.apart(doc, INBOX[ko], '📥'), 'symbol': '📥', 'color': '', 'note': '', 'column': 0, 'items': []})
    pos = args.get('position')
    if not B.insert(doc, parent['id'] if parent else None, node, None if pos is None else max(0, int(pos))):
        raise ToolError('bad-args', f'It can\'t go there: folders at most {B.MAX_FOLDER_DEPTH} deep.')
    _check(board)
    return node, parent


@_card_of
def _make_card_(board, args, lang):
    node, parent = _do_make_node(board, args, lang)
    where = f' in {_name_of(parent, lang)}' if parent and lang != 'ko' else ''
    return _say(lang, f'Make {_name_of(node, lang)}{where}', (f'{_name_of(parent, lang)}에 ' if parent else '') + f'{_name_of(node, lang)} 만들기')


@app.tool('make', "Make a workspace, a category or a folder (a new workspace or category comes with an Inbox group, as tabcat makes them); gives back its id (and that Inbox group's, as inbox).",
          params={'kind': {'type': 'string', 'enum': ['workspace', 'category', 'folder']},
                  'name': {'type': 'string', 'description': 'Its name (default as tabcat names a new one)'},
                  'in': {'type': 'string', 'description': "A category: its workspace's id (default the first); a folder: its group's or folder's id"},
                  'position': {'type': 'integer', 'description': 'Where among the others there, from 0 (default: the end)'},
                  'symbol': {'type': 'string', 'description': "A workspace's or folder's emoji or letter"},
                  'description': {'type': 'string', 'description': "A workspace's description"}},
          optional=('name', 'in', 'position', 'symbol', 'description'), kind='light', step=True, touches=TOUCH_CHANGE, card=_make_card_, asks=_shared_asks(_make_card_), label={'en': 'Make something new', 'ko': '새로 만들기'})
def make(call):
    board = _board(call)
    node, parent = _do_make_node(board, call.args, call.lang)
    return _save(board, call, {'en': f'Make {_name_of(node, "en")}', 'ko': f'{_name_of(node, "ko")} 만들기'},
                 {'id': node['id'], 'kind': node['type'], 'name': node['name'], **({'in': parent['id']} if parent else {}), **_inbox_of(node)})


def _inbox_of(node):
    """A new workspace's or category's Inbox group, to save or move into next"""
    cat = node['categories'][0] if node['type'] == 'workspace' else node if node['type'] == 'category' else None
    return {'inbox': cat['groups'][0]['id']} if cat and cat['groups'] else {}


INTO = {'workspace': (), 'category': ('workspace',), 'group': ('category', 'workspace'), 'folder': ('group', 'folder', 'workspace', 'category'),
        'link': ('group', 'folder', 'workspace', 'category')}


def _first_holder(n, kind):
    """Where a thing dropped on a workspace or category goes, as the dashboard's drop does (moves.ts): its first category, its first group"""
    while n and kind not in B.ACCEPTS[n['type']]:
        n = (B.kids(n) or [None])[0]
    return n


def _do_move_any(board, args):
    doc = board.doc
    ids = list(dict.fromkeys(' '.join(str(i).split()) for i in args.get('ids') or []))
    if not ids:
        raise ToolError('bad-args', 'Give the ids of what to move.')
    if len(ids) > MOST:
        raise ToolError('too-big', f'At most {MOST} at once.')
    nodes = [_find(doc, i, B.KINDS, 'node')['node'] for i in ids]
    kinds = {n['type'] for n in nodes}
    if len(kinds - {'link', 'folder'}) + (1 if kinds & {'link', 'folder'} else 0) > 1:
        raise ToolError('bad-args', 'Move one kind at a time: tabs and folders, groups, categories or workspaces.')
    kind = nodes[0]['type']
    column = args.get('column')
    if column is not None and kind != 'group':
        raise ToolError('bad-args', 'column: for groups only.')
    pos = args.get('position')
    if kind == 'workspace':
        if args.get('to'):
            raise ToolError('bad-args', 'Workspaces have no place to go into: give only position.')
        to = None
    else:
        to = _find(doc, args.get('to'), INTO[kind], ' or '.join(INTO[kind]))['node'] if args.get('to') else None
        if not to:
            raise ToolError('bad-args', f"to: where to, by id ({' or '.join(INTO[kind])}).")
        to = _first_holder(to, kind)
        if not to:
            raise ToolError('not-found', f'There is no {"category" if kind == "group" else "group"} in it to put them in.')
    if column is not None:
        column = int(column)
        if not 0 <= column < B.MAX_COLUMNS:
            raise ToolError('bad-args', f'column: from 0 to {B.MAX_COLUMNS - 1}.')
    for k, n in enumerate(nodes):
        if not B.move(doc, n['id'], to['id'] if to else None, None if pos is None else max(0, int(pos)) + k):
            raise ToolError('bad-args', f"{_name_of(n, 'en')} can't go there: not into itself, and folders at most {B.MAX_FOLDER_DEPTH} deep.")
        if column is not None:
            n['column'] = column
    if column is not None and column + 1 > int(doc['look'].get('columns') or B.DEFAULT_COLUMNS):
        doc['look']['columns'] = column + 1  # (as a drop past the last column opens one)
    _check(board)
    return to, nodes


@_card_of
def _move_any_card(board, args, lang):
    to, nodes = _do_move_any(board, args)
    col = args.get('column')
    where = (_name_of(to, lang) if to else _say(lang, 'the list of workspaces', '워크스페이스 목록')) + (_say(lang, f', column {int(col) + 1}', f', {int(col) + 1}열') if col is not None else '')
    if args.get('position') is not None:
        where += _say(lang, f', at {int(args["position"]) + 1}', f', {int(args["position"]) + 1}번째')
    listed = '\n'.join(f'- {_name_of(n, lang)}' for n in nodes[:20]) + (f'\n- … +{len(nodes) - 20}' if len(nodes) > 20 else '')
    return _say(lang, f'Move {len(nodes)} to {where}:\n{listed}', f'{where}(으)로 {len(nodes)}개 옮기기:\n{listed}')


@app.tool('move', "Move or reorder anything on the board, by ids, all of one kind: tabs and folders into a group or folder; groups into a category (and a column); categories into a workspace; workspaces among themselves. Into a workspace or category: its first category or group, as a drop there. In the order given, at a position or at the end (to sort, give them all in the new order at position 0).",
          params={'ids': {'type': 'array', 'items': {'type': 'string'}, 'description': 'What to move, in the order they are to be'},
                  'to': {'type': 'string', 'description': 'Into this: its id (none for workspaces)'},
                  'position': {'type': 'integer', 'description': 'Where among what is there, from 0 (default: the end)'},
                  'column': {'type': 'integer', 'description': "Groups: the board's column, from 0"}},
          optional=('to', 'position', 'column'), kind='light', step=True, touches=TOUCH_CHANGE, card=_move_any_card, asks=_shared_asks(_move_any_card), label={'en': 'Move', 'ko': '옮기기'})
def move(call):
    board = _board(call)
    to, nodes = _do_move_any(board, call.args)
    return _save(board, call, {'en': f'Move {len(nodes)}' + (f' into {_name_of(to, "en")}' if to else ''),
                               'ko': (f'{_name_of(to, "ko")}(으)로 ' if to else '') + f'{len(nodes)}개 옮기기'},
                 {'moved': len(nodes), **({'to': to['id'], 'into': to.get('name') or ''} if to else {})})


def _do_forget(board, args):
    doc = board.doc
    shown = B.listed(doc)
    if args.get('all'):
        if args.get('ids'):
            raise ToolError('bad-args', 'Give ids or all, not both.')
        gone = shown
    else:
        ids = [str(i).strip() for i in args.get('ids') or []]
        if not ids:
            raise ToolError('bad-args', 'Give the ids in Recently deleted (tabcat_recently_deleted), or all: true.')
        gone = []
        for i in dict.fromkeys(ids):
            e = next((x for x in shown if x['id'] == i), None) or next((x for x in shown if x['node'].get('id') == i), None)
            if not e:
                raise ToolError('not-found', f'Nothing in Recently deleted has the id {i!r}.')
            gone.append(e)
    if not gone:
        raise ToolError('bad-args', 'Recently deleted is empty.')
    out = {e['id'] for e in gone}
    doc['trash'] = [e for e in doc['trash'] if e.get('id') not in out]
    _check(board)
    return gone


@_card_of
def _forget_card(board, args, lang):
    gone = _do_forget(board, args)
    listed = '\n'.join(f'- {_name_of(e["node"], lang)}' for e in gone[:20]) + (f'\n- … +{len(gone) - 20}' if len(gone) > 20 else '')
    return _say(lang, f'Delete {len(gone)} from Recently deleted for good:\n{listed}', f'최근 삭제에서 {len(gone)}개 영구 삭제:\n{listed}')


@app.tool('delete_forever', 'Delete things in Recently deleted for good (by their ids there), or empty it (all: true).',
          params={'ids': {'type': 'array', 'items': {'type': 'string'}, 'description': 'Their ids in Recently deleted'},
                  'all': {'type': 'boolean', 'description': 'Empty Recently deleted'}},
          optional=('ids', 'all'), kind='change', step=True, touches=TOUCH_CHANGE, card=_forget_card, label={'en': 'Delete for good', 'ko': '영구 삭제'})
def delete_forever(call):
    board = _board(call)
    gone = _do_forget(board, call.args)
    return _save(board, call, {'en': f'Delete {len(gone)} for good', 'ko': f'{len(gone)}개 영구 삭제'}, {'deleted': len(gone)})


# ---------- settings (the synced ones: doc.look, as Settings changes them) ----------

SETTINGS = {
    'language': ('auto', 'en', 'ko'), 'theme': ('auto', 'light', 'dark'), 'motion': ('on', 'system'),
    'font_scale': (0, 1, 2, 3, 4), 'columns': tuple(range(1, B.MAX_COLUMNS + 1)),
    'close_on_save': (True, False), 'group_tabs': (True, False),
}
LOOK_OF = {'font_scale': 'fontScale', 'close_on_save': 'closeOnSave', 'group_tabs': 'groupTabs', 'default_group': 'defaultGroupId'}  # (the tool's names, doc.look's)
SETTING_SAY = {'language': ('language', '언어'), 'theme': ('theme', '테마'), 'motion': ('motion', '움직임'), 'fontScale': ('text size', '글자 크기'),
               'columns': ('board columns', '보드 열'), 'closeOnSave': ('close tabs after saving', '저장 뒤 탭 닫기'),
               'groupTabs': ('open all as a tab group', '모두 열 때 탭 그룹으로'), 'defaultGroupId': ('default group', '기본 그룹')}  # (by doc.look's names)


@app.tool('settings', "tabcat's settings (synced to all the person's browsers): language, theme, motion, text size, board columns, the default group, closing tabs after saving, opening all as a tab group.",
          kind='read', touches=TOUCH_READ, label={'en': 'Read settings', 'ko': '설정 보기'})
def settings(call):
    doc = _doc(call)
    look = doc['look']
    out = {k: look.get(LOOK_OF.get(k, k), B.DEFAULT_LOOK.get(LOOK_OF.get(k, k))) for k in SETTINGS}
    d = look.get('defaultGroupId')
    r = d and B.locate(doc, d)
    out['default_group'] = {'id': d, 'name': r['node'].get('name') or ''} if r else None
    out['choices'] = {k: list(v) for k, v in SETTINGS.items()}
    return out


def _do_settings(board, args):
    doc = board.doc
    f = {}
    for k, v in args.items():
        if k == 'default_group':
            if v in (None, ''):
                f['defaultGroupId'] = None
            else:
                f['defaultGroupId'] = _find(doc, v, ('group', 'folder'), 'group or folder')['node']['id']
        elif k in SETTINGS:
            if v not in SETTINGS[k] or isinstance(v, bool) != isinstance(SETTINGS[k][0], bool):
                raise ToolError('bad-args', f"{k}: one of {', '.join(map(str, SETTINGS[k]))}.")
            f[LOOK_OF.get(k, k)] = v
        else:
            raise ToolError('bad-args', f"No setting {k!r}: {', '.join([*SETTINGS, 'default_group'])}.")
    f = {k: v for k, v in f.items() if doc['look'].get(k) != v}
    if not f:
        raise ToolError('bad-args', 'Nothing would change: each is so already.')
    doc['look'].update(f)
    return f


@_card_of
def _settings_card(board, args, lang):
    f = _do_settings(board, args)
    def shown(k, v):
        if k == 'defaultGroupId':
            return _say(lang, '(none)', '(없음)') if not v else _name_of(B.locate(board.doc, v)['node'], lang)
        if isinstance(v, bool):
            return _say(lang, 'on', '켬') if v else _say(lang, 'off', '끔')
        return str(v)
    return _say(lang, 'Change settings:\n', '설정 바꾸기:\n') + '\n'.join(f'- {_say(lang, *SETTING_SAY[k])} → {shown(k, v)}' for k, v in f.items())


@app.tool('change_settings', "Change tabcat's settings (synced to all the person's browsers). Only those given change.",
          params={'language': {'type': 'string', 'enum': list(SETTINGS['language'])}, 'theme': {'type': 'string', 'enum': list(SETTINGS['theme'])},
                  'motion': {'type': 'string', 'enum': list(SETTINGS['motion'])},
                  'font_scale': {'type': 'integer', 'description': 'Text size, 0 (smallest) to 4; 2 is the default'},
                  'columns': {'type': 'integer', 'description': f'The board\'s columns, 1 to {B.MAX_COLUMNS}'},
                  'close_on_save': {'type': 'boolean', 'description': 'Close tabs once saved'},
                  'group_tabs': {'type': 'boolean', 'description': "Open a group's tabs all at once as a browser tab group"},
                  'default_group': {'type': 'string', 'description': "Where the extension saves: a group's or folder's id; '' for none"}},
          optional=(*SETTINGS, 'default_group'), kind='change', step=True, touches=TOUCH_CHANGE, card=_settings_card, label={'en': 'Change settings', 'ko': '설정 바꾸기'})
def change_settings(call):
    board = _board(call)
    f = _do_settings(board, call.args)
    return _save(board, call, {'en': 'Change settings', 'ko': '설정 바꾸기'}, {'changed': sorted(f)})


# ---------- the list of the person's browsers (the open tabs panel's: Your devices) ----------
# (not on the board: kept in device_tabs, each change undone by its own record: part 'browsers')

def _browser(call, ref):
    devices = _devices(call.user['id'], call.core.db)
    ref = ' '.join(str(ref or '').split())
    hit = [d for d in devices if d['device'] == ref] or [d for d in devices if d['name'].casefold() == ref.casefold()]
    if len(hit) > 1:
        raise ToolError('bad-args', f'{len(hit)} browsers are called {ref!r}: give its id: ' + ', '.join(d['device'] for d in hit))
    if not hit:
        raise ToolError('not-found', f"No browser {ref!r}: " + (', '.join(f"{d['name']} ({d['device']})" for d in devices) or 'none signed in now') + '.')
    return hit[0]


def _row(db, uid, device):
    r = db.one('select rowid as row_, * from device_tabs where user_id = ? and device = ?', uid, device)  # (its rowid too: its place in the list)
    return dict(r) if r else None


@app.tool('browsers', "List the person's browsers whose open tabs tabcat shows (Your devices): each with its id, name, whether it's hidden from the open tabs panel, and how many tabs it has open.",
          kind='read', touches={'en': 'the list of your browsers, in tabcat', 'ko': 'tabcat의 내 브라우저 목록'}, label={'en': 'List your browsers', 'ko': '내 브라우저 보기'})
def browsers(call):
    return {'browsers': [{'id': d['device'], 'name': d['name'], 'hidden': d['hidden'], 'tabs': sum(len(w['tabs']) for w in d.get('windows') or [])}
                         for d in _devices(call.user['id'], call.core.db)]}


def _plan_browsers(call):
    a = call.args
    which = [_browser(call, b) for b in dict.fromkeys(a.get('browsers') or [])]
    if 'name' in a and len(which) != 1:
        raise ToolError('bad-args', 'name: for one browser at a time.')
    f = {}
    if 'name' in a:
        f['label'] = ' '.join(str(a['name'] or '').split())[:30]
    if 'hidden' in a:
        f['hidden'] = bool(a['hidden'])
    if a.get('forget'):
        if f:
            raise ToolError('bad-args', 'forget takes it out of the list: nothing else with it.')
        f = {'forget': True}
    if which and not f:
        raise ToolError('bad-args', 'Say name, hidden or forget.')
    if f and not which:
        raise ToolError('bad-args', 'browsers: which, by id or name (tabcat_browsers).')
    out = [(d, f) for d in which]
    order = [_browser(call, b)['device'] for b in call.args.get('order') or []]
    if not out and not order:
        raise ToolError('bad-args', 'Give changes, or an order.')
    return out, order


def _browsers_card(user, args, lang):
    from types import SimpleNamespace
    call = SimpleNamespace(user=user, args=args, core=app.core)
    out, order = _plan_browsers(call)
    lines = []
    for d, f in out:
        if f.get('forget'):
            lines.append(_say(lang, f'- {_quote(d["name"])}: out of the list (it comes back as new if heard from again)', f'- {_quote(d["name"])}: 목록에서 빼기 (다시 연결되면 새 브라우저로 나타남)'))
            continue
        parts = []
        if 'label' in f:
            parts.append(_say(lang, 'name → ', '이름 → ') + (_quote(f['label']) if f['label'] else _say(lang, 'its own', '원래 이름')))
        if 'hidden' in f:
            parts.append(_say(lang, 'hidden from the open tabs panel', '열린 탭 패널에서 숨김') if f['hidden'] else _say(lang, 'shown in the open tabs panel', '열린 탭 패널에 보임'))
        lines.append(f'- {_quote(d["name"])}: ' + ', '.join(parts))
    if order:
        names = {d['device']: d['name'] for d in _devices(user['id'], app.core.db)}
        lines.append(_say(lang, '- in this order: ', '- 이 순서로: ') + ', '.join(_quote(names[x]) for x in order))
    return _say(lang, 'Change the list of your browsers:\n', '내 브라우저 목록 바꾸기:\n') + '\n'.join(lines)


@app.tool('change_browsers', "Change the list of the person's browsers (Your devices): rename one (name '' for its own again), hide it from the open tabs panel or show it again, take it out of the list (forget), or put them in an order. Nothing is opened or closed in a browser.",
          params={'browsers': {'type': 'array', 'items': {'type': 'string'}, 'description': 'Which: ids or names (tabcat_browsers)'},
                  'name': {'type': 'string', 'description': "A new name (one browser); '' for its own again"},
                  'hidden': {'type': 'boolean', 'description': 'Hidden from the open tabs panel (false: shown again)'},
                  'forget': {'type': 'boolean', 'description': 'Out of the list'},
                  'order': {'type': 'array', 'items': {'type': 'string'}, 'description': 'Browsers (ids or names) in the order to show them; the rest after'}},
          optional=('browsers', 'name', 'hidden', 'forget', 'order'), kind='change', step=True, touches={'en': 'the list of your browsers, in tabcat (each change can be undone at once)', 'ko': 'tabcat의 내 브라우저 목록 (바꾼 것은 한 번에 되돌릴 수 있음)'},
          card=_browsers_card, label={'en': 'Change the list of your browsers', 'ko': '내 브라우저 목록 바꾸기'})
def change_browsers(call):
    out, order = _plan_browsers(call)
    db, uid = call.core.db, call.user['id']
    touched_ = list(dict.fromkeys([d['device'] for d, _ in out] + ([r['device'] for r in db.q('select device from device_tabs where user_id = ?', uid)] if order else [])))
    with call.core.step(call, {'en': 'Change the list of your browsers', 'ko': '내 브라우저 목록 바꾸기'}) as step:
        before = {x: _row(db, uid, x) for x in touched_}
        with db.lock:
            for d, f in out:
                if f.get('forget'):
                    db.run('delete from device_tabs where user_id = ? and device = ?', uid, d['device'])
                    continue
                if 'label' in f:
                    db.run('update device_tabs set label = ? where user_id = ? and device = ?', f['label'], uid, d['device'])
                if 'hidden' in f:
                    db.run('update device_tabs set forgotten = ? where user_id = ? and device = ?', time.time() if f['hidden'] else None, uid, d['device'])
            for i, x in enumerate(order):
                db.run('update device_tabs set position = ? where user_id = ? and device = ?', i, uid, x)
        after = {x: _row(db, uid, x) for x in touched_}
        step.undo({'part': 'browsers', 'before': _kept(before), 'after': _kept(after), 'rows': before})
    call.core.notify([uid], 'tabs')
    return Result(data={'changed': len(out), 'ordered': len(order)}, undo=step)


def _kept(rows):
    """What an undo compares of each row: its name, hidden or not, its place, there or not"""
    return {k: r and {'label': r['label'], 'hidden': r['forgotten'] is not None, 'position': r['position']} for k, r in rows.items()}


def _browsers_redo(uid, c, direction):
    db = app.core.db
    want, put = (c['after'], c['before']) if direction == 'undo' else (c['before'], c['after'])
    now = _kept({k: _row(db, uid, k) for k in want})
    stale = {k for k in want if now.get(k) != want[k]}
    with db.lock:
        for k, v in put.items():
            if k in stale:
                continue
            if v is None:
                db.run('delete from device_tabs where user_id = ? and device = ?', uid, k)
            elif now.get(k) is None:  # (forgotten: its row back as it was)
                r = c['rows'].get(k)
                if r:
                    cols = [x for x in r if x not in ('user_id', 'row_')]
                    db.run(f"insert or ignore into device_tabs (rowid, user_id, {', '.join(cols)}) values (?, ?, {', '.join('?' for _ in cols)})",
                           r['row_'] if not db.one('select 1 from device_tabs where rowid = ?', r['row_']) else None, uid, *[r[x] for x in cols])
            else:
                db.run('update device_tabs set label = ?, forgotten = case when ? then coalesce(forgotten, ?) else null end, position = ? where user_id = ? and device = ?',
                       v['label'], v['hidden'], time.time(), v['position'], uid, k)
    app.core.notify([uid], 'tabs')
    return len(set(want) - stale), [{'id': k, 'why': 'changed since'} for k in sorted(stale)]
