"""tabcat's export and import as tools (Settings > Data; the dashboard's io.ts), with the person's files (corecat's store): an export is
put in My files (core.store.put_file) and given back as a file; an import reads a file the person attached (or one of theirs, by its
node) and adds its workspaces beside what's there, with fresh ids, as one step; a settings file sets those settings, as one step.

The files are the dashboard's own: data {app: 'tabcat', kind: 'data', exportedAt, version: 1, workspaces}, settings {app: 'tabcat',
kind: 'settings', exportedAt, settings: {language, closeOnSave, groupTabs, theme, columns, fontScale}}; 1.x's read as they are."""
import copy
import json
import re
from datetime import datetime, timezone

from corecat import File, Result, ToolError, views as V

from . import board as B
from .plugin import app
from .tools import SETTING_SAY, TOUCH_CHANGE, _board, _find, _marks, _own, _quote, _save, _say, _tabs_in

DATA_VERSION = 1
SETTINGS_IO = {   # (io.ts SETTINGS_IO: what a settings file holds, each with what it may be)
    'language': lambda v: v in ('auto', 'en', 'ko'), 'closeOnSave': lambda v: isinstance(v, bool), 'groupTabs': lambda v: isinstance(v, bool),
    'theme': lambda v: v in ('auto', 'light', 'dark'),
    'columns': lambda v: isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= B.MAX_COLUMNS,
    'fontScale': lambda v: isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 4,
}
TOUCH_FILES = {'en': 'your files (a new file in My files)', 'ko': '내 파일 (내 파일에 새 파일)'}


def _today():
    return datetime.now(timezone.utc).strftime('%Y-%m-%d')


def _slug(s):
    return re.sub(r'[\\/:*?"<>|\s]+', '-', str(s).strip()).strip('-')[:40]


def _strip(w):
    return {k: v for k, v in w.items() if k not in ('share', 'stub', 'collapsed')}


# ---------- export ----------

def _export_plan(board, args):
    if args.get('settings'):
        return None, 'tabcat-settings-' + _today() + '.json'
    refs = args.get('workspaces') or []
    ws = [_find(board.doc, r, ('workspace',), 'workspace')['node'] for r in refs] if refs else _own(board.doc)
    ws = list({w['id']: w for w in ws}.values())
    if not ws:
        raise ToolError('not-found', 'There is no workspace to export.')
    one = len(ws) == 1 and _slug(ws[0].get('name') or '')
    return ws, f'tabcat-{one}-{_today()}.json' if one else f'tabcat-{_today()}.json'


def _export_card(user, args, lang):
    ws, name = _export_plan(_board(user), args)
    if ws is None:
        return _say(lang, f'Save tabcat\'s settings as {_quote(name)} in My files.', f'tabcat 설정을 내 파일에 {_quote(name)}(으)로 저장하기.')
    listed = ', '.join(_quote(w.get('name') or '') for w in ws[:10]) + (f' … (+{len(ws) - 10})' if len(ws) > 10 else '')
    tabs = sum(_tabs_in(w) for w in ws)
    many = 'a workspace' if len(ws) == 1 else f'{len(ws)} workspaces'
    return _say(lang, f'Save {many} ({listed}; {tabs} tabs) as {_quote(name)} in My files.',
                f'작업 공간 {len(ws)}개({listed}, 탭 {tabs}개)를 내 파일에 {_quote(name)}(으)로 저장하기.')


@app.tool('export', "Export workspaces (all of them if none are given) as a tabcat data file, or the settings as a settings file, into the person's files (My files); gives back the file.",
          params={'workspaces': {'type': 'array', 'items': {'type': 'string'}, 'description': "The workspaces' ids (or names); none: all of them"},
                  'settings': {'type': 'boolean', 'description': 'true: the settings instead'}},
          optional=('workspaces', 'settings'), kind='change', touches=TOUCH_FILES, card=_export_card,
          label={'en': 'Export to My files', 'ko': '내 파일로 내보내기'})
def export(call):
    board = _board(call)
    ws, name = _export_plan(board, call.args)
    at = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    if ws is None:
        look = board.doc['look']
        body = {'app': 'tabcat', 'kind': 'settings', 'exportedAt': at, 'settings': {k: look.get(k, B.DEFAULT_LOOK.get(k)) for k in SETTINGS_IO}}
    else:
        body = {'app': 'tabcat', 'kind': 'data', 'exportedAt': at, 'version': DATA_VERSION, 'workspaces': [_strip(copy.deepcopy(w)) for w in ws]}
    if call.store is None:
        raise ToolError('no-storage', "The server can't keep files now.")
    got = call.store.put_file(call.who, name, json.dumps(body, ensure_ascii=False, indent=2).encode(), 'application/json')
    return Result(data={'file': got['name'], 'workspaces': len(ws) if ws else 0}, files=[File(got['id'], name=got['name'], type='application/json')])


# ---------- import ----------

def _read(user, node):
    """The file's JSON, read as tabcat may (attached, or one of the person's): (its name, the JSON)"""
    lent = app.core.tools.lend(user, 'tabcat')
    try:
        info = lent.info(str(node or ''))
        if info['size'] > 32 * 1024 * 1024:
            raise ToolError('too-big', 'The file is bigger than a tabcat file can be (32 MB).')
        raw = lent.open(info['node']).read()
    finally:
        lent.close()
    try:
        return info['name'], json.loads(raw.decode('utf-8-sig'))
    except (UnicodeDecodeError, ValueError):
        raise ToolError('bad-args', f"{_quote(info['name'])} is not a tabcat file (not JSON). tabcat imports its own data and settings files.") from None


def _reid(n):
    out = {k: v for k, v in n.items() if k not in ('share', 'stub')}
    out['id'] = B.uid()
    k = B.KIDS_OF.get(out['type'])
    if k:
        out[k] = [_reid(c) for c in out.get(k) or []]
    return out


def _do_import(board, args, user):
    name, raw = _read(user, args.get('file'))
    if not isinstance(raw, dict):
        raise ToolError('bad-args', f'{_quote(name)} is not a tabcat file.')
    if raw.get('kind') == 'settings':
        s = raw.get('settings') if isinstance(raw.get('settings'), dict) else {}
        f = {k: s[k] for k, ok in SETTINGS_IO.items() if k in s and ok(s[k]) and board.doc['look'].get(k) != s[k]}
        if not f:
            raise ToolError('bad-args', f'{_quote(name)} holds no settings unlike those now.')
        board.doc['look'].update(f)
        return name, 'settings', f
    ws = [w for w in (B.normalize(x) for x in (raw.get('workspaces') if isinstance(raw.get('workspaces'), list) else [])) if w and w['type'] == 'workspace' and not w.get('stub')]
    if not ws:
        raise ToolError('bad-args', f'{_quote(name)} has no workspaces in it.')
    added = [_reid(w) for w in ws]
    for w in added:
        board.doc['workspaces'].append(w)
        for c in w['categories']:
            for g in c['groups']:
                g['name'] = B.apart(board.doc, g.get('name') or '', g.get('symbol') or '', not_id=g['id'])
    return name, 'data', added


def _import_card(user, args, lang):
    board = _board(user)
    name, kind, what = _do_import(board, args, user)
    if kind == 'settings':
        lines = '\n'.join(f'- {_say(lang, *SETTING_SAY[k])} → {v}' for k, v in what.items())
        text = _say(lang, f'Set these from {_quote(name)}:\n', f'{_quote(name)}의 설정 적용하기:\n') + lines
    else:
        lines = '\n'.join(f"- {_quote(w.get('name') or '')}: " + _say(lang, f"{sum(len(c['groups']) for c in w['categories'])} groups, {_tabs_in(w)} tabs",
                                                                       f"그룹 {sum(len(c['groups']) for c in w['categories'])}개, 탭 {_tabs_in(w)}개") for w in what[:20])
        text = _say(lang, f"Add {'a workspace' if len(what) == 1 else f'{len(what)} workspaces'} from {_quote(name)}, beside yours:\n", f'{_quote(name)}의 작업 공간 {len(what)}개를 내 것 옆에 추가하기:\n') + lines
    return V.Card(text, marks=_marks(board))


@app.tool('import_file', "Import a tabcat data file (its workspaces added beside the person's, with new ids) or a settings file (its settings set): one the person attached, or one of their files, by its node id.",
          params={'file': {'type': 'string', 'description': "The file's node id (an attached file's, as given)"}},
          kind='change', step=True, touches=TOUCH_CHANGE, card=_import_card, label={'en': 'Import a file', 'ko': '파일 가져오기'})
def import_file(call):
    board = _board(call)
    name, kind, what = _do_import(board, call.args, call.user)
    label = {'en': f'Import {name}', 'ko': f'{name} 가져오기'}
    out = {'file': name, 'settings': sorted(what)} if kind == 'settings' else {'file': name, 'workspaces': [{'id': w['id'], 'name': w.get('name') or ''} for w in what]}
    return _save(board, call, label, out)

