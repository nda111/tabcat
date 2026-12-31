"""tabcat's tools for shared workspaces and the mailbox (corecat 1.13's core.share_*, mail_answer), as the Share dialog and the Mailbox do
them: who a workspace is shared with, sharing one with someone, changing what someone may do (a step, undone at once), letting someone
go, leaving, taking an invite back, stopping sharing, and answering an invite. corecat checks who may (a refusal: not-allowed or
not-found); what can't be undone is kind 'lasting'.
Who is in a share and what's in the mailbox: core.share_people and core.mail_read (corecat 1.13)."""
import copy

from corecat import Result, ToolError
from fastapi import HTTPException

from . import board as B
from .plugin import app
from .tools import _board, _find, _quote, _say

ROLES = ('owner', 'manager', 'editor', 'viewer')
ASKED = ('manager', 'editor', 'viewer')    # (what someone is invited as)
ROLE_KO = {'owner': '소유자', 'manager': '관리자', 'editor': '편집자', 'viewer': '보기만'}
TOUCH = {'en': 'who your tabcat workspaces are shared with', 'ko': 'tabcat 작업 공간을 함께 쓰는 사람'}
TOUCH_MAIL = {'en': 'your tabcat mailbox', 'ko': 'tabcat 메일함'}


def _role(lang, r):
    return ROLE_KO.get(r, r) if lang == 'ko' else r


def _err(e: HTTPException) -> ToolError:
    words = {'hand it on to someone else': 'The owner can\'t change their own role: make someone else the owner.',
             'hand it on first': 'The owner can\'t leave: make someone else the owner first.',
             'owners only': 'Only the owner may do that.', 'not in it': 'That person is not in this shared workspace.',
             'already in it': 'That person is in it already.', 'already asked': 'That person is invited already.',
             'that is you': "That is the person's own account.", 'no such account': 'No account has that username.',
             'no such invite': 'No such invite.', 'answered already': 'That invite was answered already.',
             'the share is gone': 'That workspace is shared no more.', 'too many shares': 'Too many workspaces are shared already.',
             'too many invites waiting': 'Too many invites are waiting for an answer.'}
    detail = str(e.detail)
    code = {400: 'bad-args', 403: 'not-allowed', 404: 'not-found', 410: 'not-found', 429: 'busy'}.get(e.status_code, 'failed')
    return ToolError(code, words.get(detail, detail)[:300])


def _people(sid: str, uid: int) -> dict:
    """A share's members and its invites waiting, as its page has them (core.share_people)"""
    try:
        p = app.core.share_people(uid, 'tabcat', sid)
    except HTTPException as e:
        raise _err(e) from None
    return {'members': [{'id': m['id'], 'username': m['username'], 'name': m['name'], 'role': m['role']} for m in p['members']],
            'invites': [{'invite': i['mail'], 'username': i['user']['username'], 'name': i['user']['name'], 'role': i['role']} for i in p['invites']]}


def _invites(user) -> list:
    """The invites waiting in the account's mailbox (core.mail_read)"""
    return app.core.mail_read(user['id'], 'tabcat', unanswered_invites=True)


def _workspace(board, ref, shared=True):
    """The workspace `ref` names: (its node, its share or None). shared: it must be shared"""
    w = _find(board.doc, ref, ('workspace',), 'workspace')['node']
    sid = w.get('share') if w.get('share') in board.shares else None
    if shared and not sid:
        raise ToolError('not-found', f"The workspace {_quote(w.get('name') or '')} is not shared. Use tabcat_shares to see those that are.")
    return w, sid


def _member(sid, username, uid):
    want = ' '.join(str(username or '').split()).lstrip('@').casefold()
    hit = [m for m in _people(sid, uid)['members'] if m['username'].casefold() == want]
    if not hit:
        raise ToolError('not-found', f'No one called {username!r} is in it. Use tabcat_shares to see who is.')
    return hit[0]


# ---------- reading ----------

@app.tool('shares', "List the person's shared workspaces: each with its id, the person's role, who is in it (username, role) and who is invited and hasn't answered.",
          kind='read', touches=TOUCH, label={'en': 'List shared workspaces', 'ko': '공유 작업 공간 보기'})
def shares(call):
    board = _board(call)
    out = []
    for w in board.doc['workspaces']:
        sid = w.get('share')
        if sid not in board.shares:
            continue
        out.append({'workspace': w['id'], 'name': w.get('name') or board.shares[sid]['name'], 'role': board.shares[sid]['role'], **_people(sid, call.user['id'])})
    return {'shares': out}


@app.tool('mailbox', "List the invites to shared workspaces waiting in the person's tabcat mailbox: each with its id (for tabcat_answer_invite), who sent it, the workspace and the role.",
          kind='read', touches=TOUCH_MAIL, label={'en': 'Read the mailbox', 'ko': '메일함 보기'})
def mailbox(call):
    return {'invites': [{'invite': m['id'], 'from': m['from']['username'], 'workspace': m['workspace']['name'], 'symbol': m['workspace']['symbol'], 'role': m['role']}
                        for m in _invites(call.user)]}


# ---------- sharing one with someone ----------

def _share_plan(board, args):
    w, sid = _workspace(board, args.get('workspace'), shared=False)
    role = args.get('role') or 'editor'
    if role not in ASKED:
        raise ToolError('bad-args', f"role: one of {', '.join(ASKED)}.")
    username = ' '.join(str(args.get('username') or '').split()).lstrip('@')
    if not username:
        raise ToolError('bad-args', "Say whom: their username.")
    if sid and board.shares[sid]['role'] != 'owner':
        raise ToolError('not-allowed', 'Only the owner of a shared workspace may invite someone.')
    return w, sid, role, username


def _share_card(user, args, lang):
    w, sid, role, username = _share_plan(_board(user), args)
    name = _quote(w.get('name') or '')
    head = _say(lang, f'Invite @{username} to the workspace {name} as {role}.', f'@{username}님을 작업 공간 {name}에 {_role(lang, role)}(으)로 초대하기.')
    more = '' if sid else _say(lang, '\nThe workspace becomes shared: it stays on your board, and those you invite see it on theirs.',
                               '\n이 작업 공간이 공유돼요. 내 보드에 그대로 있고, 초대한 사람의 보드에도 보여요.')
    return head + more + _say(lang, '\nThey get an invite in their mailbox, to accept or decline.', '\n상대 메일함에 초대가 가고, 수락하거나 거절할 수 있어요.')


@app.tool('share', "Share a workspace with someone, by their username: invited as a manager, an editor or a viewer (mailed to them, to accept). A workspace not shared yet becomes shared.",
          params={'workspace': {'type': 'string', 'description': "The workspace's id (or its name)"},
                  'username': {'type': 'string', 'description': 'Their username'},
                  'role': {'type': 'string', 'enum': list(ASKED), 'description': 'What they may do (editor if not given)'}},
          optional=('role',), kind='lasting', touches=TOUCH, card=_share_card,
          label={'en': 'Share a workspace', 'ko': '작업 공간 공유'})
def share(call):
    board = _board(call)
    w, sid, role, username = _share_plan(board, call.args)
    core, uid = call.core, call.user['id']
    try:
        if not sid:
            own = {k: v for k, v in copy.deepcopy(w).items() if k not in ('share', 'stub')}
            sid = core.share_start(uid, 'tabcat', w['id'], {'workspaces': [own], 'trash': [], 'look': {}}, w.get('name') or '', w.get('symbol') or '')['id']
            # (the account's own data keeps a stub for it, as the dashboard's sync does: the share's copy is the workspace from now on)
            mine = copy.deepcopy(board.mine)
            mine['workspaces'] = [{'id': x['id'], 'type': 'workspace', 'share': sid} if x['id'] == w['id'] else x for x in mine['workspaces']]
            if (ops := B.diff(board.mine, mine)):
                core.sync_put(uid, 'tabcat', {'v': 1, 'ops': ops})
        core.share_invite(uid, 'tabcat', sid, username, role)
    except HTTPException as e:
        raise _err(e) from None
    return Result(data={'workspace': w['id'], 'invited': username, 'role': role})


# ---------- what someone may do (a step) ----------

def _role_plan(board, args):
    w, sid = _workspace(board, args.get('workspace'))
    m = _member(sid, args.get('username'), board.uid)
    role = args.get('role')
    if role not in ROLES:
        raise ToolError('bad-args', f"role: one of {', '.join(ROLES)}.")
    if m['role'] == role:
        raise ToolError('bad-args', f"@{m['username']} is {role} already.")
    return w, sid, m, role


def _role_card(user, args, lang):
    w, sid, m, role = _role_plan(_board(user), args)
    name = _quote(w.get('name') or '')
    text = _say(lang, f"In {name}: @{m['username']} {m['role']} → {role}.", f"{name}에서 @{m['username']}: {_role(lang, m['role'])} → {_role(lang, role)}.")
    if role == 'owner':
        text += _say(lang, '\nThey become the owner, and you a manager: only they can undo this.', '\n그 사람이 소유자가 되고 나는 관리자가 돼요. 되돌리기는 그 사람만 할 수 있어요.')
    return text


@app.tool('share_role', "Change what someone in a shared workspace may do (owner, manager, editor, viewer); making someone the owner hands it on (the person becomes a manager).",
          params={'workspace': {'type': 'string', 'description': "The shared workspace's id (or its name)"},
                  'username': {'type': 'string', 'description': 'Their username, as tabcat_shares lists it'},
                  'role': {'type': 'string', 'enum': list(ROLES)}},
          kind='change', step=True, touches=TOUCH, card=_role_card, label={'en': 'Change a role', 'ko': '역할 바꾸기'})
def share_role(call):
    w, sid, m, role = _role_plan(_board(call), call.args)
    with call.core.step(call, {'en': f"@{m['username']} → {role}", 'ko': f"@{m['username']} → {ROLE_KO[role]}"}) as step:
        try:
            got = call.core.share_role(call.user['id'], 'tabcat', sid, m['id'], role)
        except HTTPException as e:
            raise _err(e) from None
        step.undo({'part': 'share-role', 'share': sid, 'member': m['id'], 'username': m['username'], 'was': got['was'], 'role': role})
    return Result(data={'username': m['username'], 'role': role, 'was': got['was']}, undo=step)


def share_role_redo(uid, c, direction):
    """A role change undone (its role before put back) or done again: (1 or 0, skipped)"""
    want, put = (c['role'], c['was']) if direction == 'undo' else (c['was'], c['role'])
    try:
        now = next((m['role'] for m in _people(c['share'], uid)['members'] if m['id'] == c['member']), None)
    except ToolError as e:
        return 0, [{'id': c['username'], 'why': e.message}]
    if now != want:
        return 0, [{'id': c['username'], 'why': 'changed since' if now else 'not in it now'}]
    try:
        app.core.share_role(uid, 'tabcat', c['share'], c['member'], put)
    except HTTPException as e:
        return 0, [{'id': c['username'], 'why': _err(e).message}]
    return 1, []


# ---------- letting go, leaving, taking an invite back, stopping (none of them undone) ----------

def _remove_card(user, args, lang):
    board = _board(user)
    w, sid = _workspace(board, args.get('workspace'))
    m = _member(sid, args.get('username'), board.uid)
    name = _quote(w.get('name') or '')
    return _say(lang, f"Remove @{m['username']} from {name}: it goes from their board, and they are told.",
                f"{name}에서 @{m['username']}님을 내보내기: 그 사람의 보드에서 사라지고, 알림이 가요.")


@app.tool('share_remove', "Remove someone from a shared workspace the person owns (it goes from their board).",
          params={'workspace': {'type': 'string', 'description': "The shared workspace's id (or its name)"},
                  'username': {'type': 'string', 'description': 'Their username, as tabcat_shares lists it'}},
          kind='lasting', touches=TOUCH, card=_remove_card, label={'en': 'Remove someone', 'ko': '내보내기'})
def share_remove(call):
    board = _board(call)
    w, sid = _workspace(board, call.args.get('workspace'))
    m = _member(sid, call.args.get('username'), call.user['id'])
    if m['id'] == call.user['id']:
        raise ToolError('bad-args', 'That is the person themselves: use tabcat_leave_share.')
    try:
        call.core.share_remove(call.user['id'], 'tabcat', sid, m['id'])
    except HTTPException as e:
        raise _err(e) from None
    return Result(data={'removed': m['username']})


def _leave_card(user, args, lang):
    w, _ = _workspace(_board(user), args.get('workspace'))
    name = _quote(w.get('name') or '')
    return _say(lang, f'Leave the shared workspace {name}: it goes from your board; its owner is told, and can invite you again.',
                f'공유 작업 공간 {name}에서 나가기: 내 보드에서 사라지고, 소유자에게 알림이 가요. 다시 초대받을 수 있어요.')


@app.tool('leave_share', "Leave a workspace someone else shared with the person (it goes from their board).",
          params={'workspace': {'type': 'string', 'description': "The shared workspace's id (or its name)"}},
          kind='lasting', touches=TOUCH, card=_leave_card, label={'en': 'Leave a shared workspace', 'ko': '공유 작업 공간 나가기'})
def leave_share(call):
    board = _board(call)
    w, sid = _workspace(board, call.args.get('workspace'))
    if board.shares[sid]['role'] == 'owner':
        raise ToolError('not-allowed', 'The owner can\'t leave: make someone else the owner first (tabcat_share_role), or stop sharing it (tabcat_stop_sharing).')
    uid = call.user['id']
    try:
        call.core.share_remove(uid, 'tabcat', sid, uid)
    except HTTPException as e:
        raise _err(e) from None
    mine = copy.deepcopy(board.mine)  # (its stub gone from the account's own data, as the dashboard's leave does)
    mine['workspaces'] = [x for x in mine['workspaces'] if x.get('share') != sid]
    if (ops := B.diff(board.mine, mine)):
        call.core.sync_put(uid, 'tabcat', {'v': 1, 'ops': ops})
    return Result(data={'left': w.get('name') or ''})


def _invite_of(sid, username, uid):
    want = ' '.join(str(username or '').split()).lstrip('@').casefold()
    hit = [i for i in _people(sid, uid)['invites'] if i['username'].casefold() == want]
    if not hit:
        raise ToolError('not-found', f'No invite to {username!r} is waiting. Use tabcat_shares to see those that are.')
    return hit[0]


def _cancel_card(user, args, lang):
    w, sid = _workspace(_board(user), args.get('workspace'))
    i = _invite_of(sid, args.get('username'), user['id'])
    name = _quote(w.get('name') or '')
    return _say(lang, f"Take back the invite to @{i['username']} for {name}.", f"{name}에 보낸 @{i['username']}님 초대를 거두기.")


@app.tool('cancel_invite', "Take back an invite to a shared workspace the person owns, not answered yet.",
          params={'workspace': {'type': 'string', 'description': "The shared workspace's id (or its name)"},
                  'username': {'type': 'string', 'description': 'Who was invited: their username'}},
          kind='lasting', touches=TOUCH, card=_cancel_card, label={'en': 'Take back an invite', 'ko': '초대 거두기'})
def cancel_invite(call):
    w, sid = _workspace(_board(call), call.args.get('workspace'))
    i = _invite_of(sid, call.args.get('username'), call.user['id'])
    try:
        call.core.share_cancel_invite(call.user['id'], 'tabcat', sid, i['invite'])
    except HTTPException as e:
        raise _err(e) from None
    return Result(data={'cancelled': i['username']})


def _end_card(user, args, lang):
    w, sid = _workspace(_board(user), args.get('workspace'))
    p = _people(sid, user['id'])
    n = len([m for m in p['members'] if m['role'] != 'owner'])
    name = _quote(w.get('name') or '')
    return _say(lang, f'Stop sharing {name}: {n} people lose it, and {len(p["invites"])} invites are taken back. It stays on your board.',
                f'{name} 공유 멈추기: {n}명이 더는 볼 수 없고, 초대 {len(p["invites"])}개를 거둬요. 내 보드에는 그대로 있어요.')


@app.tool('stop_sharing', "Stop sharing a workspace the person owns with everyone (it stays on their board; the others lose it, invites are taken back).",
          params={'workspace': {'type': 'string', 'description': "The shared workspace's id (or its name)"}},
          kind='lasting', touches=TOUCH, card=_end_card, label={'en': 'Stop sharing', 'ko': '공유 멈추기'})
def stop_sharing(call):
    w, sid = _workspace(_board(call), call.args.get('workspace'))
    try:
        call.core.share_end(call.user['id'], 'tabcat', sid)
    except HTTPException as e:
        raise _err(e) from None
    return Result(data={'workspace': w['id'], 'shared': False})


# ---------- the mailbox ----------

def _mail(user, ref):
    try:
        mid = int(str(ref).strip())
    except (TypeError, ValueError):
        raise ToolError('bad-args', 'invite: its id, as tabcat_mailbox gives it.') from None
    m = next((m for m in _invites(user) if m['id'] == mid), None)
    if not m:
        raise ToolError('not-found', 'No such invite waiting. Use tabcat_mailbox to see those that are.')
    return {'id': m['id'], 'from_name': m['from']['username'], 'ws_name': m['workspace']['name'], 'role': m['role']}


def _answer_card(user, args, lang):
    r = _mail(user, args.get('invite'))
    name = _quote(r['ws_name'])
    if args.get('accept'):
        return _say(lang, f"Accept @{r['from_name']}'s invite to {name} as {r['role']}: it comes onto your board.",
                    f"@{r['from_name']}님의 {name} 초대를 {_role(lang, r['role'])}(으)로 수락하기: 내 보드에 들어와요.")
    return _say(lang, f"Decline @{r['from_name']}'s invite to {name}: they are told.", f"@{r['from_name']}님의 {name} 초대를 거절하기: 상대에게 알림이 가요.")


@app.tool('answer_invite', "Accept or decline an invite in the person's mailbox (accepted: the workspace comes onto their board).",
          params={'invite': {'type': 'string', 'description': "The invite's id, as tabcat_mailbox gives it"},
                  'accept': {'type': 'boolean', 'description': 'true: accept; false: decline'}},
          kind='lasting', touches=TOUCH_MAIL, card=_answer_card, label={'en': 'Answer an invite', 'ko': '초대에 답하기'})
def answer_invite(call):
    r = _mail(call.user, call.args.get('invite'))
    accept = call.args.get('accept') is True
    try:
        call.core.mail_answer(call.user['id'], 'tabcat', r['id'], accept=accept)
    except HTTPException as e:
        raise _err(e) from None
    return Result(data={'workspace': r['ws_name'], 'accepted': accept})

