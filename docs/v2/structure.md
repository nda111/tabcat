# Code structure (2.0)

A map of tabcat 2.0's code, for anyone about to change it: the three parts, the modules in each, and how a change
travels between them. The messages themselves are in [api.md](api.md), what each part keeps in [database.md](database.md).

```
tabcat/
  package.json              the version (one for all three parts), npm workspaces, dev / build / typecheck
  pyproject.toml  uv.lock   the development environment (uv): Node.js, Playwright, corecat's server, the plugin
  apps/
    web/                    the dashboard, tabcat.ghyeok.com (React, TypeScript, Vite, @corecat/ui, @corecat/client)
      index.html  welcome.html  privacy.html  404.html  public/ (icons, manifest.webmanifest, preview.png)
      src/
        boot.ts  ext.ts  i18n.ts  App.tsx  main.tsx  app.css
        data/               the doc and everything that changes it, keeps it or sends it
        ui/                 the screens
        pages/              welcome, privacy, 404
    extension/              the extension (WXT, TypeScript; the popup in React)
      wxt.config.ts  dev-key.pub
      entrypoints/          background.ts, popup/, allow/ (allow.html), tabcat-bridge.content.ts (the connection script)
      lib/                  what the service worker does
      public/               icon/, _locales/ (en, ko)
    plugin/                 tabcat-server: the plugin for corecat's server (hubcat-server bundles it)
      tabcat_server/plugin.py  hatch_build.py (the dashboard's build into the wheel, as tabcat_server/web/)
  tests/
    all.py                  the whole suite
    extension/              harness.py (builds and serves), the extension's tests
    web/                    common.py, server.py (a corecat server with the plugin, and a hub), the dashboard's tests
    plugin/                 corecat_tests.py (corecat's server tests with the real plugin)
```

## How the parts sit

```
 tabcat.ghyeok.com (the dashboard: the data, in IndexedDB)
   │  chrome.runtime.connect(extension id)          ┌─ hidden iframe: hubcat.ghyeok.com/hub (@corecat/client)
   │  { id, cmd, args } / { re, result } / { event } │     │ https, the hub's token
   ▼                                                 │     ▼
 the extension (tabs, tab groups, popup, menus)      │   the user's server: hubcat-server + tabcat-server
   storage: the board's outline, the outbox          │   /api/tabcat/sync/*, /api/tabcat/tabs*
                                                     └─ only the dashboard talks to the server
```

- **The dashboard owns the data.** The doc (workspaces, Recently deleted, settings) is kept in the browser's IndexedDB
  for tabcat.ghyeok.com. Every change goes through one function (`store.change`), which works out the change as steps,
  keeps the doc, and tells everyone who listens.
- **The extension owns nothing but the tabs.** It does what needs a browser API (`chrome.tabs`, `chrome.windows`,
  `chrome.tabGroups`, `chrome.commands`, `chrome.contextMenus`), and decides nothing about the board: the dashboard says
  what to open, close or name, and it does it. It keeps a copy of the board's outline (for the popup) and what was saved
  while no dashboard was open (the outbox).
- **The server is reached only by the dashboard**, through the hub's hidden iframe (`@corecat/client`); the extension has
  no server code and no host permissions (but a server's own site the person allowed, for the connection script). The server holds the account, the synced doc (corecat's sync engine) and each
  browser's open tabs (the plugin).
- **At a server's own site** (the server serves the hub and the dashboard at addresses of its own: below), the same
  dashboard runs; the extension is reached through a connection script once the person allows that site.
- **Without the extension** (a phone, another browser), the dashboard works alone: `ext.can(cap)` is false for every
  cap, and the parts that need one hide themselves. Links open with `window.open`.

## The dashboard (`apps/web/src`)

### Starting (`boot.ts`)

1. `ext.findExtension()`: tries each tabcat extension id (`@corecat/client/apps`: the store's, then the hand-installed
   one) with `chrome.runtime.connect` and `hello`, 1.5 s each; none, and the page marked `data-tabcat-relay` (the
   connection script is in it), through the script the same way. None: no extension.
2. `store.load()`: the doc kept here (IndexedDB `doc`).
3. No doc yet, or the starter doc still untouched (`pristine`): `legacy.takeLegacy()` asks the extension for 1.x's data
   (once, marked by `legacy`). Got some: that's the doc. Otherwise the starter doc (`model.defaultDoc()`), marked
   `pristine`.
4. The language set; a listener that sends the popup's outline (`view.sendView`) after each change and drops
   `pristine` after the user's first change.
5. `trash.tidyTrash()` (entries over 30 days old go), `sync.startSync()` (the hub, the server), `tabgroups.watchTabGroups()`,
   `outbox.takeOutbox()` now and on each `outbox` event.

### The data (`data/`)

| Module | What it does |
|---|---|
| `model.ts` | The doc's shape, 1.x's unchanged (`Doc`, `Workspace` → `Category` → `Group` → `Folder`/`Link`, `TrashEntry`, `Look`); makers, `normalize*` (any input made sound; unknown fields kept), `locate`, `insertNode`/`moveNode`/`removeNode`, `defaultDoc`, `counts` |
| `store.ts` | The doc in memory and in IndexedDB. `change(fn, how)`: `fn` edits a copy; the difference is found as steps (`steps.diff`); the copy is kept, every listener told `(doc, steps, how, before)`, the other dashboards here told on BroadcastChannel `tabcat:doc`. `replace` (the whole doc), `docFrom`, `local()` (this browser's own settings, localStorage) |
| `steps.ts` | A change as steps, 1.x's sync format: `diff(a, b)`, `apply(doc, steps)` (a step that can't be done is skipped, everywhere alike), `lost(a, b)` (the guard against sending an empty doc), `body(ops)` = `{ v: 1, ops }` |
| `history.ts` | Undo and redo: each change by `user`, `outbox` or `import` is an entry with its steps back and forward (`diff(after, before)`), up to 100. Tabs closed with a change are reopened on undo (`reopen`) and closed again on redo. Every dashboard here shares the history: an entry's id travels with the change |
| `actions.ts` | What the user does to the board, as `store.change` calls (one undo step each) |
| `moves.ts` | Moves made by dragging: links and folders into groups, groups into columns, merging groups, to another category or workspace |
| `trash.ts` | The Trash (`doc.trash`, synced like the rest): put back, delete for good, tidy after 30 days; how many days each has left (`daysLeft`) |
| `missed.ts` | What's in this browser and never reached the server (missed before 2.1): found once for each account before its engine starts, kept for that account (`missed:<account>` in IndexedDB), sent as the person picks (`ui/Missed.tsx`) |
| `tabs.ts` | The browser's open tabs (the extension's `getTabs`, again on each `tabs` event), and what's done to them that touches the doc or the history: saving tabs, closing tabs, windows and duplicates (undoable) |
| `tabgroups.ts` | Groups and folders whose look changed (name, symbol, colour) or that were deleted: the extension is told (`tabGroupLooks`) so the tab groups it opened follow |
| `outbox.ts` | What was saved from the popup, the menu or a shortcut: taken from the extension (`outbox`), put on the board as one change (`by: 'outbox'`), then confirmed (`taken`). An `undo` item takes out what its save added (`outbox:added` remembers which) |
| `view.ts` | The board's outline (no links) and the settings the extension acts on, sent with `setView` when they change |
| `legacy.ts` | 1.x's data from the extension, once |
| `io.ts` | Export and import of data and settings files (1.x's format; imported workspaces are added with fresh ids) |
| `sample.ts` | Sample workspaces (Help) |
| `idb.ts` | IndexedDB `tabcat`, one store `kv`: `get`, `set`, `del` |
| `hub.ts` | The hub (`@corecat/client`): connected or not, to which server, as whom (`GET /api/core/me`), the sync's status; `api(method, path, body)` |
| `sync.ts` | Sync with the server (`createSync` from `@corecat/client/sync`), the first connect, data kept aside |
| `devices.ts` | The account's browsers and their open tabs (`/api/tabcat/tabs*`), this browser's sent up |

### A change, from start to end

```
 user action ─▶ store.change(fn, { by: 'user', label })
                  │ steps = diff(before, after); doc kept in IndexedDB 'doc'
                  ├─▶ listeners: the screens (useDoc), history.ts (an undo entry), boot.ts (sendView → the extension),
                  │              sync.ts (steps → { v: 1, ops } → the server, if this dashboard leads)
                  └─▶ BroadcastChannel 'tabcat:doc' { from, steps, how } ─▶ every other dashboard here:
                        apply(steps) as change(..., { ...how, peer: true }) (not kept again: the first one did)
```

`how.by` says what a change was: `user`, `outbox`, `import` (each an undo step); `view` (folding a card: not recorded, not
sent); `remote` (the server's); `undo`, `redo`; `tidy`. `how.closed` / `how.reopened` carry the tabs closed or reopened
with it, for the history.

### Sync (`data/sync.ts`, `data/hub.ts`, `data/devices.ts`)

These were being finished while this page was written: check them against the code.

- The hub is put in once (`hub.startHub`). Its address is corecat's to say (`@corecat/client/site` `hubOrigin`): at
  `*.ghyeok.com`, hubcat.ghyeok.com's `/hub`; at a server's own site, the `hub` its `/_corecat/site.json` names (read as
  the page runs: nothing is built in, and the build variable `VITE_TABCAT_HUB` is gone); elsewhere none, "web only". On
  this computer only (`localhost`, `127.0.0.1`, `*.localhost`), localStorage `tabcat:hub` comes first, for the tests.
- One dashboard per browser talks to the server: the one holding the Web Lock `tabcat:sync` (the first opened; it passes
  on when that one closes). It sends its own changes and the other dashboards' (they reach it through `tabcat:doc`),
  and applies the server's (`by: 'remote'`), which reach the others the same way. The others only show the status
  (BroadcastChannel `tabcat:sync`).
- The engine is `createSync({ app: 'tabcat', local, keep, every: 60_000 })`: what's kept (`sync:kept`: whose data, how far
  it has caught up, changes not yet sent) survives a reload; changes made while offline wait there.
- **The first connect** to an account (or another account than before): the account has no data, this browser's starts
  it (`PUT /api/tabcat/sync/snapshot` with `first: true`); this browser has none (the starter doc), it takes the
  account's; both have some: the user picks `import` (a new workspace, *Imported from this browser*), `keep` (the
  account's; this browser's kept aside), `merge` or `replace` (asked twice). The dialog is corecat's
  (`@corecat/ui/first-connect` `FirstConnectDialog`, tabcat's nouns and a few words of its own). Whatever a choice could
  lose is kept aside in this browser (corecat's `createAside`: `sync:aside`, BroadcastChannel `tabcat:aside`), shown in
  Settings and the account dialog (`ui/FirstConnect.tsx` `KeptData`, on corecat's `KeptAside`). Before `replace`, the
  account's data is also saved on the server (`POST /api/tabcat/sync/saved {why: 'replace'}`; the server keeps the last
  10, 30 days); Settings lists those (`SavedOnServer`) to put back (one undo step; what it replaces saved first, `why:
  'restore'`) or delete. The choice is one undo step.
- **The guard** (1.x's data-wipe incident): a change that leaves none of the workspaces there were and puts none in
  Recently deleted (`steps.lost`) is not sent; the account's copy is taken again instead. An empty whole copy is never
  sent. Only `replace`, confirmed, may remove every workspace.
- **Other devices** (`devices.ts`, `ui/DeviceTabs.tsx`): the leading dashboard sends this browser's tabs
  (`PUT /api/tabcat/tabs`, the extension's `getTabs` without incognito windows) 1.5 s after they change and every 5
  minutes; the list is fetched again when the server says `tabs` (the hub's `server` event). Naming, hiding, ordering
  and forgetting a browser go to the plugin's routes. This browser's id is corecat's (`corecat:device`).

### Shared workspaces (`@corecat/client/share`, `@corecat/ui/share`, `data/shares.ts`, `ui/Sharing.tsx`)

The generic part is corecat's (made in tabcat 2.0, for any CSW Studio app with synced data). `@corecat/client/share`:
`shareApi` (the server's share and mail routes), `createShareStreams` (one corecat sync engine per share, at
`sync/shares/<id>`, the list followed on the bus), `shares` (the doc shown and its parts, given a `Shape`: the roots that
may be shared), `createShareLive` (the shares and mailbox for the screen). `@corecat/ui/share`: the Mailbox and Share
dialogs, the people button, the role chip, `useShareLive`, their words in English and Korean; tabcat gives them its
symbols, confirm dialog and scrolling dialog box (`ScrollingDialogContent`) through `ShareUiConfig`.

- `data/shares.ts` gives tabcat's shape (a workspace is the root; a stub `{ id, type, share }`), the guard (a viewer
  changes nothing in a shared workspace; a shared workspace is only left or deleted for everyone: `store.guard`), and
  sharing, leaving and deleting for everyone (the owner's copy to Recently deleted).
- `data/sync.ts`: the account's engine sees the account's part (stubs); each share's engine its part. A change made here
  is split (`diff` of each part before and after); the server's changes to a part are done on that part alone. The share
  engines start after the account's (leader only) and stop with it. Each keeps `share:<id>:kept`; the list `shares:list`.
- `ui/Sharing.tsx`, `ui/SharingDialogs.tsx`: where 1.x had them: the Mailbox button (sidebar, above Recently deleted), the
  workspaces shared with this account apart below a line, the people button and the role chip in the heading, Share… and
  Leave in a workspace's menu, a viewer's board without its editing tools (`#app.viewing`).

### The screens (`ui/`)

| Module | What |
|---|---|
| `App.tsx` | The page: the sidebar (a drawer on a phone), the open tabs panel (with the extension, not on a phone), the board, the dialogs, the tour, the toasts |
| `Sidebar.tsx`, `Board.tsx`, `GroupCard.tsx`, `Items.tsx`, `Symbol.tsx`, `Favicon.tsx` | The board as 1.x laid it out |
| `boardDrag.ts`, `selection.ts`, `urls.ts` | Dragging (the page's one corecat `createDrag`, its `Payload`, and the board's, category tabs' and workspaces' resolvers; corecat `dwell`, `travel`), picking (box: corecat `marquee`), addresses dropped from elsewhere |
| `TabsPanel.tsx`, `DeviceTabs.tsx` | The browser's windows and tabs; the account's other browsers |
| `Editor.tsx`, `SymbolField.tsx`, `Note.tsx`, `notes.ts`, `math.ts`, `emoji.ts` | Editing, symbols, Markdown notes with checkboxes and math (MathJax) |
| `Search.tsx`, `hangul.ts` | Search (Korean by first consonants too) |
| `Settings.tsx`, `Help.tsx`, `About.tsx`, `Trash.tsx`, `Account.tsx`, `FirstConnect.tsx`, `Picker.tsx` | The dialogs (`panels.ts`: one open at a time, `Dialogs.tsx` shows it) |
| `Tour.tsx`, `install.tsx`, `NoExtension.tsx` | The tour, *Install app*, the card offering the extension |
| `state.ts` | What this browser shows (localStorage `tabcat:ui`), `useNarrow()` (767 px and below: the phone layout) |
| `open.ts`, `menus.tsx`, `undo.ts`, `Confirm.tsx`, `look.ts`, `text.ts`, `doc.ts`, `lang.ts`, `links.ts` | Opening links, right-click menus, undo toasts, confirmations, the text size, small helpers |

The look is corecat's only (`@corecat/ui/styles.css`, `themes/tabcat.css`, `@corecat/ui/motion`); the app's own CSS uses
corecat's variables.

### The extension, two ways (`ext.ts`)

The rest of the dashboard sees one port (`postMessage`, `onMessage`, `onDisconnect`, `disconnect`) and never knows which
way it goes:

- **Straight**: `chrome.runtime.connect(<id>)`, where `externally_connectable` lets the page (`https://*.ghyeok.com/*`;
  a test or development build, `http://localhost/*` too). tabcat.ghyeok.com's way.
- **Relayed**: at a server's own site the person allowed, through the connection script in the page
  (`window.postMessage`, the page's own origin, `{ tabcat: 'relay', ... }`: [api.md](api.md)). The script marks the page
  (`data-tabcat-relay` on `<html>`) as it's put in, so a page without it doesn't wait.

`ext.reach()` says what the no-extension card shows: `'ready'` (found), `'needs-allow'` (installed, this site not
allowed: corecat's `family.extension('tabcat')`), `'none'`. With `'needs-allow'`, `ui/NoExtension.tsx` (the same card,
in the same place) offers *Allow tabcat on this site*; its button opens the extension's allow window
(`ext.allowHere()` = corecat's `family.allow('tabcat')`). Put away, it stays away in this browser at this site
(`tabcat:allowLater`).

## The extension (`apps/extension`)

`entrypoints/background.ts` starts each part; each lives in `lib/`.

| Module | What it does |
|---|---|
| `env.ts` | The dashboard's address, live: by default `https://tabcat.ghyeok.com/` (a test, development or hand build: `WXT_DASHBOARD_URL`); a server's own site allowed takes its place (`tabcat:dashboard`, read as the worker starts and followed). `dashboardUrl()`, `dashboardOrigin()`, `setDashboard`, `isDashboard`, `isNewTab`, after `dashboardKnown` |
| `bridge.ts` | The dashboard's port, either way, one handler: `onConnectExternal` (the default dashboard's origin only; localhost too in test and development builds) and `onConnect` named `tabcat-dashboard` (the connection script's: a tab's top frame only, its origin one of the sites allowed, corecat's `siteAllowed`). Its commands, and `tell(event)` to every dashboard (`tabs` 150 ms after tabs or tab groups change; `outbox` when the outbox changes). A site taken back: its ports let go at once |
| `sites.ts` | A server's own site: `allowHere(site)` (corecat's `allowSite`: the browser's prompt for that host, the connection script registered; then that site is the dashboard), `takeBack(site)`, `watchSites()` (the worker following `corecat:sites` and `chrome.permissions.onRemoved`: the dashboard back to another site still allowed, the last, or the default) |
| `tabs.ts` | Reading windows and tabs; opening (in tab groups), moving, closing (given back as they were, for undo), reopening where they were, sleeping and waking, duplicates |
| `tabgroups.ts` | Which tab group is which group or folder (session storage), following their look, linking a restored tab group again when exactly one group or folder looks like it |
| `dashboard.ts` | Bringing the dashboard: the shortcut (and back again), the toolbar menu, its address typed; the pinned dashboard following the window in front; a window left with only the dashboard closing |
| `outbox.ts` | What's saved for the dashboard, until it says it has it; undo of a save |
| `saving.ts` | Saving a tab or a window into the outbox, closing it after (the `closeOnSave` setting), the popup's last save and its undo |
| `view.ts` | The outline and settings the dashboard left (`setView`) |
| `menus.ts` | The right-click and toolbar menus (in the dashboard's language) |
| `own.ts` | The popup's messages to the worker (`chrome.runtime.sendMessage` from the extension's own pages only) |
| `legacy.ts` | 1.x's storage, read and handed over, not deleted |
| `i18n.ts` | The menus' and popup's words (en, ko) |

`answerFamily` (`@corecat/extension/family`) answers the CSW Studio apps' `hello` (family protocol 1), and
`familyManifest`/`familyHooks` put `externally_connectable`, `web_accessible_resources` (`hello.json`, `allow.html`) and
`hello.json` in the build; `SITE_PERMISSIONS` adds `scripting` and the optional hosts.

### A server's own site

- **The allow window** (`entrypoints/allow/`, `allow.html?site=<origin>`, web accessible; React, corecat's UI, en/ko):
  the dashboard there opens it. It shows the site as given and does nothing until **Allow** is clicked in it; then the
  browser's own prompt for that host, the result shown, and that site's open tabs loaded again (with the script).
- **The connection script** (`entrypoints/tabcat-bridge.content.ts`, built to `content-scripts/tabcat-bridge.js`,
  `registration: 'runtime'`): registered for the allowed host only, at `document_start`. It runs corecat's
  `runBridge('tabcat')` (family protocol 1's one-shot asks) and the port relay: one
  `chrome.runtime.connect({ name: 'tabcat-dashboard' })` per port the page opens, messages passed both ways. Only a way
  through: it reads nothing of the page, and the origin is checked by the worker.
- **The dashboard's address** follows: allowing makes that site the dashboard (`tabcat:dashboard`), so the toolbar,
  the shortcut, the dashboard coming to you, the lone dashboard and saving all use it. Taken back (the popup's *Take
  back*, or the browser's own site settings): the script unregistered, the host permission given back, the dashboard
  another site still allowed or the default.
- **The popup** lists the sites allowed (*Allowed sites*, each with *Take back*) and, when it isn't the default, where the
  dashboard opens.
- Data stays where it was: the extension keeps only the sites allowed and the dashboard's address.

### The popup and the outbox

- The popup (`entrypoints/popup`) shows *Save to* from the outline the dashboard last sent (`tabcat:view`), never the
  data itself. With no outline yet (a 1.x user before the dashboard opened once): "Open the dashboard once".
- *Save this tab* / *Save window* add to the outbox (`tabcat:outbox`): `{ id, at, kind: 'save', to, newGroup?, tabs }`.
  The tab is closed after if the setting says so. A dashboard open is told (`outbox`) and takes it now; none open, it
  takes it next time.
- *Undo* takes the last save back: not taken yet, it's dropped from the outbox; taken, an `{ kind: 'undo', of }` item asks
  the dashboard to take it out. Closed tabs open again either way.
- The dashboard removes items only after they're on the board (`taken`), so nothing is lost if it closes meanwhile.

## The plugin (`apps/plugin`)

`tabcat_server/plugin.py` is one corecat `App`: `App(name='tabcat', caps=['open'], volatile=['device_tabs'], sync=True, web=...)`,
named in the `corecat.apps` entry point, so hubcat-server finds it. `sync=True` gives it corecat's sync engine under
`/api/tabcat/sync/...` (and shares and mail, which the 2.0 dashboard doesn't use yet). Its own part is each browser's
open tabs (`device_tabs`, `/api/tabcat/tabs*`), told live as `tabs`; the hooks `tidy` (tabs unheard from in 30 days
go), `signout` and `session_ended`; and `from_1x`, used by `hubcat-server migrate --from tabcat`, which copies a 1.x
server's browsers and counts each account's workspaces, categories, groups, folders and links for the report.

`web=` is the dashboard's build, which a server with its own site on serves at tabcat's address there (corecat's
`site.py`): in the wheel, `tabcat_server/web/` (put in by `hatch_build.py` from `apps/web/dist`, which must be built
first: `npm run build -w @tabcat/web`, then `uv build --wheel apps/plugin`); installed editable (development, the tests),
`apps/web/dist` beside it; neither, none.

## Tests (`tests/`)

- `tests/all.py`: typecheck, build, the plugin's tests, then the browser tests several at once (ports from 8800, two
  each). `python tests/all.py web/test_drag` runs some.
- `tests/extension/harness.py`: builds the extension's test build (`wxt build --mode test`, `WXT_DASHBOARD_URL` the
  test's page on localhost) and the dashboard when their sources change, under a lock, a copy per port; launches
  Chromium with the extension.
- `tests/web/common.py`: the real dashboard with seeded 1.x-shaped data. `tests/web/server.py`: a corecat server with
  the plugin, and a hub of corecat's code, for sync tests. `Server(own_site=True)` turns its own site on: the hub at
  `http://hub.own.localhost:<port>`, the dashboard at `http://tabcat.own.localhost:<port>` (`tests/web/test_own_site.py`;
  the test build has `http://*.own.localhost/*` granted, as a test can't click the browser's prompt).
- Playwright turns Chrome's storage partitioning off; a test that depends on storage partitioning needs a browser
  launched without Playwright's default flags.
