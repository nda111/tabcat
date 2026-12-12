# APIs (2.0)

tabcat 2.0 has three interfaces: the **extension bridge** (the dashboard asking the extension), the **plugin's HTTP API**
on the user's server (asked by the dashboard through the hub), and the **sync body**, the form a change takes on its way
to the server. How they fit together: [structure.md](structure.md). What's kept where: [database.md](database.md).

## 1. The extension bridge

Source: `apps/extension/lib/bridge.ts` (the extension), `apps/web/src/ext.ts` (the dashboard).

### Connecting

The dashboard page opens a port straight to the extension: `chrome.runtime.connect(<extension id>)`. It tries the ids in
`@corecat/client/apps` in order (the Chrome Web Store's `ojkddimicblompbmfelkfocpgmeflaib`, then the hand-installed
build's `hfokoomgbkgbhioifhmcdgnkblnaidhl`), sending `hello` to each and waiting up to 1.5 s.

- The manifest's `externally_connectable` lets `https://*.ghyeok.com/*` connect (and `http://localhost/*` in a `test` or
  `development` build only). The bridge then accepts only the dashboard's origin (`https://tabcat.ghyeok.com`; in a test
  or development build, `WXT_DASHBOARD_URL`'s, and any `http://localhost:<port>`): any other page's port is disconnected.
- No content script and no host permission take part: the page and the extension talk directly.
- One port per dashboard tab; the extension keeps a set of them, to tell them all its events.

None answers, and the page is marked `data-tabcat-relay` (on `<html>`: the connection script is in it), the same
`hello` goes through the script (below). Either way, the messages are the same and are answered by the same handler.

### At a server's own site: the relay

A server's own site (corecat-server's `site` setting) serves the hub and the dashboard at addresses of its own. The
dashboard there reads `GET /_corecat/site.json` from its own origin, `{ hub, apps: { <name>: <origin> }, server }`, for
its hub (`@corecat/client/site`; at `*.ghyeok.com` it isn't read). `externally_connectable` can't name such a site, so
once the person allows it, the extension puts its connection script there (`content-scripts/tabcat-bridge.js`) and the
page talks to it with `window.postMessage`, to and from its own origin only:

```ts
{ tabcat: 'relay', to: 'extension', n, op: 'open' | 'send' | 'close', msg? }   // the page → the script
{ tabcat: 'relay', to: 'page', n, op: 'opened' | 'message' | 'closed', msg? }   // the script → the page
```

- `n`: the page's number for one port (one per `findExtension` try).
- `open`: the script opens `chrome.runtime.connect({ name: 'tabcat-dashboard' })` and says `opened` (or `closed` if
  it can't: the extension updated since the script was put in).
- `send`: `msg` (a bridge message, as above) posted on that port. `message`: one from the extension, `msg` as above.
- `close`: the page lets go; `closed`: the extension let go (the site taken back, the extension reloaded), or no such
  port. Either way, the page fails what was waiting with `gone`.
- The script also runs corecat's `runBridge('tabcat')`: family protocol 1's one-shot asks, `{ corecat: 'family-ask',
  app: 'tabcat', id, message }` → `{ corecat: 'family-answer', app, id, answer }` (below).

In the extension (`onConnect`), a `tabcat-dashboard` port is taken only from a tab's top frame (`frameId` 0) whose
origin is one of the sites allowed (`corecat:sites`, corecat's `siteAllowed`); its asks wait until that's checked, and
any other is disconnected. A site taken back disconnects its ports open at once.

### Allowing a site

- `allow.html?site=<origin>` (web accessible, any page): the extension's allow window. The dashboard opens it from the
  card's button with `family.allow('tabcat')` (`@corecat/client`: `window.open`, a popup window, from the click). `site`
  must be a bare origin (`http(s)://host[:port]`, no path); else nothing can be allowed.
- **Allow** (the click is needed: `chrome.permissions.request`): the host `<scheme>://<host>/*` (every port; the origin
  itself is what's checked), the script registered for it (`chrome.scripting.registerContentScripts`, `document_start`,
  kept across restarts), the site added to `corecat:sites`, made the dashboard (`tabcat:dashboard`), and its open tabs
  loaded again.
- Whether to offer it: `family.extension('tabcat')` → `{ state: 'ready' | 'needs-allow' | 'none' }` (`needs-allow`:
  installed, as `hello.json` answers, but not reachable here).
- Taking back (the popup's **Take back**, or the browser's site settings: `chrome.permissions.onRemoved`): out of
  `corecat:sites`; the script unregistered and the host given back once no allowed origin is on that host.

### Messages

| Direction | Shape |
|---|---|
| Dashboard → extension | `{ id: number, cmd: string, args?: object }` |
| Extension → dashboard, an answer | `{ re: id, result: any }` (`undefined` becomes `null`) or `{ re: id, error: string }` (`unknown command <cmd>` too) |
| Extension → dashboard, an event | `{ event: string, data?: any }` |

The dashboard's `hello` goes with `id: 0`. After it, `ext.ask(cmd, args)` numbers requests from 1. A closed port fails
every request waiting with `gone`.

### `hello` and caps

`hello` → `{ app: 'tabcat', version: '<manifest version>', caps: [...] }`

The dashboard turns its features on by `caps`, never by version (`ext.can(cap)`). 2.0.0's caps:

| Cap | Commands it stands for |
|---|---|
| `tabs` | `getTabs`, the `tabs` event |
| `moveTabs` | `moveTabs`, `moveToNewWindow`, `activateTab` |
| `openUrls` | `openUrls` |
| `tabGroups` | `tabGroupLooks` |
| `closeTabs` | `closeTabs`, `closeWindow` |
| `reopen` | `reopen` |
| `suspend` | `suspendTabs`, `discardTabs`, `wakeTabs` |
| `dedupe` | `closeDuplicates` |
| `outbox` | `outbox`, `taken`, the `outbox` event |
| `view` | `setView` |
| `shortcuts` | `getShortcuts` |
| `legacy` | `legacy` |
| `editing` | `editing` |

(`openDashboard` and `dashboardHere` have no cap of their own.)

### Commands

`TabInfo` (a tab closed, as it was, to reopen it):
`{ id, url, windowId, index, pinned, groupId, group?: { title, color } }` (`group`: its tab group's look, to make it again
if it's gone).

| Command | Args | Result |
|---|---|---|
| `hello` | — | `{ app, version, caps }` |
| `getTabs` | — | `{ currentWindowId, windows: [{ id, focused, incognito, tabs: [{ id, windowId, url, title, favIconUrl, active, pinned, discarded, audible, groupId, index, lastAccessed }], groups: [{ id, title, color, collapsed }] }] }`: normal windows only; the asking dashboard's own tab, and any dashboard tab, left out. `currentWindowId`: the asking dashboard's window |
| `moveTabs` | `{ tabIds, windowId, index }` | `true` (`false`: none of the tabs exist). Moved in order before the tab now at `index` (`-1`: the end); landing between two tabs of one tab group they join it, otherwise they leave theirs |
| `openUrls` | `{ sets: [{ urls, id?, title?, color? }], newWindow?, windowId?, active?, index? }` | `{ opened, groups: { <set id>: <tab group id> } }`. Only `http(s)`, `ftp`, `file`, `chrome`, `edge`, `brave`, `about` addresses. In a new window, or in `windowId`, or the dashboard's window (the last browser window if the dashboard is the installed app's), from `index`. A set with a `title` becomes a tab group with that title and colour, and is remembered as following the group or folder `id` |
| `tabGroupLooks` | `{ looks: { <node id>: { title, color? } \| null }, saved?: boolean }` | `true`. Tab groups opened for these nodes are renamed and recoloured; `null`: deleted (its tab groups are left as they are); `saved: false`: an edit in progress, shown but not remembered |
| `activateTab` | `{ tabId }` | `true`: the tab and its window brought to the front |
| `closeTabs` | `{ tabIds }` | `TabInfo[]`: those closed (dashboard tabs are never closed) |
| `closeWindow` | `{ windowId }` | `TabInfo[]`: the window's tabs, then the window closed |
| `reopen` | `{ tabs: TabInfo[] }` | `TabInfo[]` with their new ids: each in its window and place (a window gone: a new one for them), in its tab group (gone: made again with its look) |
| `closeDuplicates` | — | `TabInfo[]`: tabs whose address (without `#...`) another tab has; each address's active one kept; new tab pages and the dashboard ignored |
| `suspendTabs` | `{ windowId?, olderThanMs? }` | number discarded: tabs not active, not audible, not pinned, `http(s)` only (and not looked at for `olderThanMs`) |
| `discardTabs` | `{ tabIds }` | number discarded |
| `wakeTabs` | `{ tabIds }` | number reloaded (without going to them) |
| `moveToNewWindow` | `{ tabIds }` | the new window's id, or `null` |
| `openDashboard` | — | `null`: the dashboard brought to the window in front (as the toolbar menu does) |
| `dashboardHere` | — | `null`: the dashboard brought to the asking dashboard's window |
| `getShortcuts` | — | `{ <command name>: <shortcut or ''> }`: `_execute_action`, `open-dashboard`, `save-tab`, `save-window` |
| `setView` | `{ workspaces: Outline[], settings: ViewSettings }` | `true`. Kept as `tabcat:view` (with `at`). If `pinnedDashboard` changed, the open dashboard is pinned or unpinned now; if `language` changed, the menus are made again |
| `outbox` | — | `Sent[]`: everything waiting (see below) |
| `taken` | `{ ids }` | `true`: these are on the board; out of the outbox |
| `editing` | `{ on }` | `true`: the asking dashboard tab is being edited in (or not): it isn't closed or moved from under the user |
| `legacy` | — | 1.x's storage, `{ tabcat, 'tabcat:settings', 'tabcat:trash', 'tabcat:history', 'tabcat:sync', 'tabcat:device' }` (those present), or `null`. Read only: nothing is deleted |

`Outline`: `{ id, type: 'workspace' | 'category' | 'group' | 'folder', name, symbol?, color?, kids?: Outline[] }` (no links).
`ViewSettings`: `{ closeOnSave, pinnedDashboard, language: 'en' | 'ko', theme: 'system' | 'light' | 'dark', defaultGroupId }`.

`Sent`, an outbox item:

```ts
{ id, at, kind: 'save', to: string | null, newGroup?: true, tabs: [{ url, title, icon }] }  // to: a group or folder id; null: the default group
{ id, at, kind: 'undo', of: string }                                                       // the save `of`, already taken: take it out
```

`newGroup` (a window saved without a group picked): a new group named "Saved <date time>" in the default group's category.

### Events

| Event | When | Data |
|---|---|---|
| `tabs` | 150 ms after tabs, windows or tab groups change (created, removed, moved, attached, detached, activated, replaced; a tab's url, title, icon, pinned, group, discarded or audible; window focus) | none: the dashboard asks `getTabs` |
| `outbox` | `tabcat:outbox` changed (something saved from the popup, the menu or a shortcut, or undone) | none: the dashboard asks `outbox` |

### The popup and the worker

The extension's own pages talk to its worker with `chrome.runtime.sendMessage({ cmd, args })` (`lib/own.ts`; messages
from anywhere but the extension's own pages are ignored). `args.windowId` is the popup's window.

| Command | Args | Result |
|---|---|---|
| `popupState` | `{ windowId }` | `{ view, last: boolean, dupes: number, sleepy: number, shortcut }` |
| `saveTab` | `{ windowId, to, closeAfter }` | `{ id, n }` or `null` |
| `saveWindow` | `{ windowId, to, closeAfter }` | `{ id, n }` or `null` (unpinned tabs; no `to`: a new group) |
| `undo` | — | `true` if a save was undone |
| `suspend` | `{ windowId }` | number discarded |
| `dedupe` | — | number closed |
| `openDashboard` | — | — |

### Family protocol 1

The CSW Studio apps' pages (`https://*.ghyeok.com`) may also send a one-off `chrome.runtime.sendMessage(id, { type: 'hello' })`
(`@corecat/extension/family`; at a site allowed, `family-ask` to the connection script, which passes it on): answered `{ app: 'tabcat', version, protocol: 1, caps: ['hello'] }`; any other type
`{ ok: false, reason: 'unknown' }`. `hello.json`, readable by any page, holds the same.

## 2. The plugin's HTTP API

Source: `apps/plugin/tabcat_server/plugin.py`, on corecat's server (`corecat/server/corecat/plugin.py`). Every route is
under `/api/tabcat/` and needs a signed-in account (401 otherwise). The dashboard asks through the hub
(`hub.api(method, path, body)`), which sends the hub's own token; the hub lets an app's page ask only that app's
`/api/<app>/...` and `GET /api/core/me`.

### Each browser's open tabs

A browser's windows and tabs, the latest only. Each change is told live to the account's pages as the server event
`tabs` (on the hub: `hub.on('server', kind => ...)`).

**`PUT /api/tabcat/tabs`**: this browser's tabs.

```json
{ "device": "<this browser's id, ≤ 64>", "name": "Chrome on Windows",
  "windows": [{ "focused": true,
                "tabs": [{ "url": "...", "title": "...", "icon": "https://...", "pinned": false, "active": true, "group": -1 }],
                "groups": [{ "id": 12, "title": "Work", "color": "blue" }] }] }
```

→ `{ "ok": true }`. Cleaned: up to 50 windows, 500 tabs each, 100 tab groups; url ≤ 4000, title ≤ 300, icon ≤ 1000 and
`http(s)` only, group title ≤ 100; windows with no tabs dropped; name ≤ 60. 400 `which browser?` without `device`.
The same sign-in under a new device id (the browser's data lost) takes over the old row's name, place and hidden state.
The same browser signed in to another account before: blanked there.

**`GET /api/tabcat/tabs`** → the account's browsers still signed in and heard from in the last 7 days, in the user's
order:

```json
{ "devices": [{ "device": "...", "name": "<given or own>", "own": "<its own name>", "at": 1765500000.0,
                "hidden": false, "session": "<its sign-in, 16 chars>", "windows": [...] }] }
```

**`PUT /api/tabcat/tabs/order`** `{ "devices": ["id", ...] }` → `{ "ok": true }`: in this order (up to 200), the rest after.

**`PUT /api/tabcat/tabs/{device}/name`** `{ "name": "..." }` → `{ "ok": true }`: ≤ 30, spaces collapsed; empty: its own
name again.

**`PUT /api/tabcat/tabs/{device}/hidden`** `{ "hidden": true | false }` → `{ "ok": true }`: kept out of the open tabs
panel (shown again by itself once it signs in again).

**`DELETE /api/tabcat/tabs/{device}`** → `{ "ok": true }`: forgotten; heard from again, it comes back as new.

Hooks: `tidy` (rows unheard from in 30 days deleted), `signout` (a browser signed out: its tabs blanked, its name kept,
`tabs` told), `session_ended` (`tabs` told).

### Sync (corecat's engine)

`sync=True` mounts corecat's sync engine for tabcat (`corecat/server/corecat/routes/sync.py`). The server keeps the
bodies as they come and never reads them.

| Route | Body | Answer |
|---|---|---|
| `GET /api/tabcat/sync/state` | — | `{ snapshot: { seq, at, body: Doc } \| null, ops: [{ seq, id, device, body }], head }`: the latest whole copy and every change after it |
| `GET /api/tabcat/sync/ops?after=<seq>` | — | `{ ops, head, more }` (1000 at most), or `{ reload: true, head }` if `after` is older than what's kept |
| `POST /api/tabcat/sync/ops` | `{ device, ops: [{ id, body }] }` | `{ acked: [{ id, seq }], head }`: each change kept once by its `id`; `head` told live to the account |
| `PUT /api/tabcat/sync/snapshot` | `{ seq, body: Doc, first?: true }` | `{ ok, seq }`. 400 for a bad `seq`/body; 409 for one older than kept, or `first` when the account has data already |

Shares and mail come with `sync=True` too (corecat's `routes/shares.py`); the dashboard uses them through
`@corecat/client/share` (`shareApi`, given in `apps/web/src/data/shares.ts`):

| Route | What |
|---|---|
| `GET /api/tabcat/sync/shares` | the shares the account is in: `[{ id, root, role, head }]` (the sync's list) |
| `POST /api/tabcat/sync/shares` | `{ root, body: { workspaces: [it], trash: [], look: {} } }`: a workspace shared from now on → `{ id, created }` |
| `GET` / `POST /api/tabcat/sync/shares/<id>/ops`, `GET .../state`, `PUT .../snapshot` | one share's data, as the account's (a viewer's changes: 403) |
| `DELETE /api/tabcat/sync/shares/<id>` | the owner: deleted for everyone; anyone else: leaving |
| `GET /api/tabcat/shares`, `GET /api/tabcat/shares/<id>` | the list for the screen (role, how many in it, invited, owner); one's members and invites |
| `POST /api/tabcat/shares/<id>/invites`, `DELETE .../invites/<mail>` | asking someone (`{ username, role }`), taking it back |
| `PUT` / `DELETE /api/tabcat/shares/<id>/members/<user>` | a role changed (owner: handing it on); someone let go, or leaving |
| `POST /api/tabcat/shares/<id>/end` | the owner removes everyone |
| `GET /api/tabcat/mail`, `POST .../mail/seen`, `.../mail/<id>/answer`, `.../mail/delete`, `.../mail/restore` | the Mailbox |
| `GET /api/core/users/search?q=` | accounts to invite |

The server tells `shares` and `mail` on the bus when they change (the hub's `server` event).

### Answers to the other apps

`caps=['open']` says tabcat can open tabs asked by another app or device on the bus; the server only passes it on and
has no route for it. Nothing in the 2.0 dashboard answers it yet.

## 3. The sync body

Source: `apps/web/src/data/steps.ts`. A change is sent as `{ "v": 1, "ops": [Step, ...] }`, tabcat 1.x's format
unchanged, so what a 1.x server kept (moved by `hubcat-server migrate`) reads as it is. Steps are found by comparing
the doc before and after a change (`diff`), and done in order (`apply`); a step that can't be done any more (its parent
deleted meanwhile, say) is skipped, the same way in every browser.

| Step | Fields | Does |
|---|---|---|
| `add` | `id`, `p`, `a`, `f` | A new node `id` with its own fields `f` (no children: each child is an `add` of its own, after it) in parent `p` (`null`: a workspace), after sibling `a` (`null`: first; not found: last). If `id` exists already: a `move` and a `set` |
| `move` | `id`, `p`, `a` | Node `id` to parent `p`, after `a` |
| `set` | `id`, `f` | Some of node `id`'s own fields (never `id`, `type`, the children, or `collapsed`) |
| `del` | `id` | Node `id`, with everything in it |
| `trash+` | `e` | A Recently deleted entry `{ id, node, parentId, index, trail, deletedAt }` in (once; newest first) |
| `trash-` | `id` | A Recently deleted entry out |
| `look` | `f` | Settings: any of `theme`, `accent`, `language`, `columns`, `closeOnSave`, `groupTabs`, `autoSuspendMinutes`, `checkUpdates`, `defaultGroupId`, `fontScale` |

- A node's own fields are all but `id`, its children (`categories`, `groups`, `items`) and `collapsed`. `collapsed` (a
  card or folder open or shut) is each browser's own and never sent.
- Moves are kept few: in each list, the longest run already in order stays; only the others get a `move`.
- A node whose type changed is sent as a `del` and an `add`.
- `accent`, `autoSuspendMinutes` and `checkUpdates` are 1.x settings 2.0 no longer uses; they're kept and passed on as
  they are.
- A snapshot's `body` is the whole doc, `{ workspaces, trash, look }` ([database.md](database.md)).
