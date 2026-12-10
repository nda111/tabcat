# An update that asks for more (a new permission warning) is turned off by the browser until each user agrees again: the
# store's package of this version warns of nothing the last release's (its git tag) didn't, as Chrome itself words
# the warnings (chrome.management.getPermissionWarningsByManifest), and the extension's id doesn't change.
import json, os, re, subprocess
from harness import *
from harness import ROOT

LOCAL = ('http://localhost/', 'http://127.0.0.1/')
def store_manifest(m):  # (as tools/release.py packs it for the store)
    m = dict(m); m.pop('key', None)
    for entry in m.get('content_scripts', []) + m.get('web_accessible_resources', []) + ([m['externally_connectable']] if 'externally_connectable' in m else []):
        entry['matches'] = [x for x in entry['matches'] if not x.startswith(LOCAL)]
    return m

now = json.load(open(os.path.join(ROOT, 'manifest.json')))
tags = subprocess.run(['git', '-C', ROOT, 'tag', '--list', 'extension-v*', '--sort=-v:refname'], capture_output=True, text=True, check=True).stdout.split()
last = next(t for t in tags if t != f"extension-v{now['version']}")
before = json.loads(subprocess.run(['git', '-C', ROOT, 'show', f'{last}:manifest.json'], capture_output=True, text=True, check=True).stdout)

with sync_playwright() as p:
    ctx, sw = launch(p)
    warn = lambda m: sw.evaluate("m => chrome.management.getPermissionWarningsByManifest(m)", json.dumps(store_manifest(m)))
    was, is_ = warn(before), warn(now)
    check(was, f'{last} warns as before (the check works) {was}')
    more = warn({**now, 'permissions': now['permissions'] + ['bookmarks']})
    check(set(more) - set(was), f'(a permission that warns, added, would be caught: {sorted(set(more) - set(was))})')
    check(set(is_) <= set(was), f"this version's package ({now['version']}): no warning {last}'s hadn't ({sorted(set(is_) - set(was))})")
    check(store_manifest(now).get('optional_host_permissions') == store_manifest(before).get('optional_host_permissions'), 'the optional permissions as they were')
    ctx.close()
done()
