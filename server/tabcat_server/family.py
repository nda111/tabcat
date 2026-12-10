"""The CSW Studio family's apps on this computer (tabcat, bibcat, pdfcat, …): each server writes itself into ~/.csw-studio/apps/ as it
starts (<app>-<port>.json) and takes itself out as it stops; any of them says what's there, at /.well-known/csw-studio.json, so that
an extension linked with one of them finds the rest (the same as bibcat's server does: see its family.py). Nothing of anyone's: names, versions,
addresses. (CSW_STUDIO_HOME moves the folder: for the tests.)"""
import json
import os
import secrets
import tempfile
import threading
import time
from pathlib import Path

from . import __version__


def folder() -> Path:
    return Path(os.environ.get('CSW_STUDIO_HOME') or Path.home() / '.csw-studio') / 'apps'


def alive(pid) -> bool:
    if not isinstance(pid, int) or pid <= 0:
        return False
    if os.name == 'nt':  # (os.kill there would end it: asked of the system instead)
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)  # (PROCESS_QUERY_LIMITED_INFORMATION)
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259  # (STILL_ACTIVE)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:  # (another user's: there)
        return True
    return True


_mine = {}  # (what this process wrote in: its port, scheme and address, for readdress and the heartbeat)
BEAT = 60  # (seconds between heartbeats: `seen` written anew)
STALE = 180  # (one not heard from for longer is taken for stopped)


def _write(me: dict, path: Path):
    where = path.parent
    fd, tmp = tempfile.mkstemp(dir=where, prefix='.tabcat-', suffix='.tmp')
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        json.dump(me, f)
    os.replace(tmp, path)


def register(port: int, address: str = '', scheme: str = 'http', beat: bool = True):
    """Written in (atomically: to a file beside it, then renamed), and a function that takes it out again; None if it couldn't be
    (no such folder it may write to: in a container without it, say, where only this goes missing).
    It says when it was last heard from (`seen`, written again every minute while it runs, `beat`): a server in a container
    can't be told running by its pid from outside it, nor one outside from within. The pid stays, for readers from before."""
    _mine.update(port=port, scheme=scheme, address=address)
    _mine.setdefault('token', secrets.token_hex(8))  # (which process wrote it: pids may be the same in two containers)
    try:
        where = folder()
        where.mkdir(parents=True, exist_ok=True)
        for d in (where.parent, where):  # (its own: only its user's; another's it may write to, as it is)
            try:
                os.chmod(d, 0o700)
            except PermissionError:
                pass
        path = where / f'tabcat-{port}.json'
        _mine['path'] = path
        _write(_me(), path)
    except OSError:
        return None
    if beat and not _mine.get('beating'):
        _mine['beating'] = threading.Event()
        threading.Thread(target=_beat, args=(_mine['beating'],), daemon=True, name='csw-studio-heartbeat').start()

    def gone():
        if _mine.get('beating'):
            _mine.pop('beating').set()
        try:  # (only if it's still this one's: another started on the port since keeps it)
            if json.loads(path.read_text(encoding='utf-8')).get('token') == _mine['token']:
                path.unlink()
        except (OSError, ValueError):
            pass
    return gone


def _me() -> dict:
    address = _mine.get('address') or ''
    return {'app': 'tabcat', 'version': __version__, 'port': _mine['port'], 'scheme': _mine['scheme'],
            **({'address': address.rstrip('/')} if address else {}), 'pid': os.getpid(), 'token': _mine['token'], 'seen': int(time.time())}


def heartbeat():
    """`seen` written anew (if this process wrote itself in, and it's still its own there)"""
    path = _mine.get('path')
    if not path:
        return
    try:
        if json.loads(path.read_text(encoding='utf-8')).get('token') in (None, _mine['token']):
            _write(_me(), path)
    except FileNotFoundError:  # (taken out meanwhile, by a reader that took it for stopped: written in again)
        try:
            _write(_me(), path)
        except OSError:
            pass
    except (OSError, ValueError):
        pass


def _beat(stop: threading.Event):
    while not stop.wait(BEAT):
        heartbeat()


def readdress(address: str):
    """Its address changed (served at Tailscale's HTTPS address, or no more): written in again, if this process wrote itself in"""
    if _mine.get('path'):
        _mine['address'] = address
        heartbeat()


def running(one: dict, now: float) -> bool:
    """Heard from in the last STALE seconds, if it says when (`seen`); else (one from before) its pid alive"""
    seen = one.get('seen')
    if isinstance(seen, (int, float)) and not isinstance(seen, bool):
        return now - seen <= STALE
    return alive(one.get('pid'))


def apps() -> list:
    """What's there now, those whose server is running (the rest, left by one that stopped without saying, taken out), without
    their pids, tokens or when they were seen."""
    out = []
    try:
        files = sorted(folder().glob('*.json'))
    except OSError:
        return out
    for f in files:
        try:
            one = json.loads(f.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if not isinstance(one, dict) or not isinstance(one.get('app'), str):
            continue
        if not running(one, time.time()):
            # (taken out only when it says when it was seen, long ago: a pid not alive here may be alive elsewhere, in a
            # container or on the host, whose folder this one shares)
            if isinstance(one.get('seen'), (int, float)):
                try:
                    f.unlink(missing_ok=True)
                except OSError:
                    pass
            continue
        said = {'app': one['app'], 'version': str(one.get('version', ''))}
        if isinstance(one.get('address'), str) and one['address']:
            said['address'] = one['address']
        if isinstance(one.get('port'), int):
            said['port'] = one['port']
        if one.get('scheme') in ('http', 'https'):
            said['scheme'] = one['scheme']
        out.append(said)
    return out
