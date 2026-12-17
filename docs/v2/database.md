# What's kept where (2.0)

tabcat 2.0 keeps its data in three places: the **dashboard's browser storage** (the data itself), the **extension's
storage** (a copy of the board's outline and what waits for the dashboard), and, if the user connects one, **the
user's server** (corecat's tables, and the plugin's one). Nothing is kept anywhere else.
The messages between them: [api.md](api.md). The modules: [structure.md](structure.md).

## 1. The dashboard (tabcat.ghyeok.com)

Opened at a server's own site, the dashboard keeps the same things, in that address's storage: the browser keeps each
address's apart, so the two don't share data (connected to the same account, sync keeps them alike).

### IndexedDB: database `tabcat`, version 1, object store `kv`

One store of values by key (`apps/web/src/data/idb.ts`). Every dashboard tab of the browser shares it.

| Key | Written by | Value |
|---|---|---|
| `doc` | `data/store.ts` | The doc: `{ workspaces, trash, look }` (below). Written after every change, by the dashboard that made it |
| `pristine` | `boot.ts` | `true` while the doc is the starter one, untouched: 1.x's data (or the account's, at the first connect) may still take its place. Gone after the user's first change |
| `legacy` | `data/legacy.ts` | `{ at, counts: { workspace, category, group, folder, link }, trash }`: 1.x's data was taken from the extension then (it's never asked again) |
| `outbox:added` | `data/outbox.ts` | `{ <outbox item id>: [<node ids it added>] }`: for an undo of a save that's already on the board |
| `sync:kept` | `data/sync.ts` (corecat's `createSync`) | `{ account, seq, copied, pending: [{ id, body }] }`: whose data this is (the account's `space`, or its id), the last server change applied, the seq of the last whole copy, and the changes not yet acknowledged by the server |
| `sync:aside` | `data/sync.ts` | `[{ id, kind: 'browser' \| 'account', at, doc, server, who }]`: data kept aside at the first connect (this browser's, or the account's before it was replaced), shown in Settings until put in or deleted |
| `sync:early` | `data/sync.ts` | `[{ id, account, parts: [{ share, body }] }]`: changes made while no dashboard talked to the server yet, till the one that does has handed them on (usually empty) |
| `missed:<account>` | `data/missed.ts` | `{ scopes, items: [{ id, scope, sure, node, trail, after, here, later }], letGo }`: what never reached the server (before 2.1), for that account alone: `scopes` looked through, `here` on the board still or gone from it, `later` said no to |

(`sync:kept` and `sync:aside` are written by code that was being finished while this page was written: check them
against `data/sync.ts`.)

### The doc

1.x's data format, unchanged (`apps/web/src/data/model.ts`): what a 1.x extension kept, a 1.x export file and a 1.x
server's synced changes all read as they are.

```
Doc        { workspaces: Workspace[], trash: TrashEntry[], look: Look }
Workspace  { id, type: 'workspace', name, symbol, description, categories: Category[] }
Category   { id, type: 'category', name, groups: Group[] }
Group      { id, type: 'group', name, symbol, color, note, collapsed, column, items: (Folder | Link)[] }
Folder     { id, type: 'folder', name, symbol, collapsed, items: (Folder | Link)[] }
Link       { id, type: 'link', url, name, icon, description, createdAt }
TrashEntry { id, node, parentId, index, trail: [{ id, type, name, symbol? }], deletedAt }
```

- `id`: 8 random base-36 characters and 4 of the time. Unique across the doc.
- `symbol`: an emoji, a letter or digit, `:tabcat:` (the logo), or a picture (a `data:` address, made small); ≤ 32
  characters for text symbols.
- `color`: a group's: `red`, `orange`, `yellow`, `green`, `cyan`, `blue`, `purple`, `pink` or `''` (1.x's `lime`, `teal`,
  `sky` read as `green`, `cyan`, `blue`). A folder takes its group's.
- `column`: the board column a group is in (0–63), or `null` (placed by order).
- `collapsed`: the card or folder is shut. This browser's own: never synced (see `steps.ts`, `LOCAL`).
- `note`: Markdown, with `[ ]` / `[x]` checkboxes and `$...$` math.
- `icon`: a link's icon address (from its tab), or `''`.
- `createdAt`, `deletedAt`: milliseconds since 1970.
- A workspace may also carry `share`: it's a shared workspace, that share's id (as 1.x had it). In the account's own
  data a shared workspace is only a stub, `{ id, type: 'workspace', share }`, where it goes in the list; its content is
  the share's data (`{ workspaces: [it], trash: [], look: {} }`), kept in step by itself. The doc shown has the content
  in the stub's place (`@corecat/client/share`'s split.ts; `S.fill` in `apps/web/src/data/shares.ts`). A stub whose share's data isn't here yet is shown as nothing:
  `stub: true`, this browser's own (never sent).
- Any field this version doesn't know (a newer version's) is kept as it is.
- Folders go four levels deep at most; a board has 1–8 columns.

`Look`, the settings kept in step between browsers:

| Key | Default | Meaning |
|---|---|---|
| `theme` | `'auto'` | `auto` (the system's), `light`, `dark` |
| `language` | `'auto'` | `auto` (the browser's), `en`, `ko` (1.x's other languages read as English) |
| `columns` | `5` | The board's columns, 1–8 |
| `closeOnSave` | `true` | Close tabs once they're saved |
| `groupTabs` | `true` | *Open all* opens a group or folder as a tab group |
| `defaultGroupId` | `null` | Where tabs saved without a group go (`null`: the last one used) |
| `fontScale` | `2` | Text size, 0–4 |
| `accent`, `autoSuspendMinutes`, `checkUpdates` | (1.x's) | 1.x settings 2.0 doesn't use: kept and passed on, not shown |

Recently deleted keeps entries 30 days (`data/trash.ts`).

### localStorage (tabcat.ghyeok.com)

What this browser alone shows or knows; never synced.

| Key | Written by | Value |
|---|---|---|
| `tabcat:local` | `data/store.ts`, `data/legacy.ts` | `{ pinnedDashboard }`: keep the dashboard as a pinned tab (this browser's own setting; 1.x's taken over once) |
| `tabcat:ui` | `ui/state.ts` | `{ workspace, categories: { <workspace id>: <category id> }, sidebar, tabsPanel }`: what's open and shown |
| `tabcat:tabsFolded` | `ui/TabsPanel.tsx` | `[<window id>]`: windows folded in the open tabs panel |
| `tabcat:devOpen` | `ui/DeviceTabs.tsx` | `[<device id>]`: other browsers opened in the panel |
| `tabcat:tourOffered` | `ui/Tour.tsx` | `'1'`: the tour was offered |
| `tabcat:noExtension` | `ui/NoExtension.tsx` | `'1'`: the card offering the extension was put away |
| `tabcat:allowLater` | `ui/NoExtension.tsx` | `'1'`: the card offering to allow the extension at this site (a server's own site) was put away |
| `tabcat:installHidden`, `tabcat:installable` | `ui/install.tsx` | *Install app* hidden from the sidebar; Chrome offered to install it before |
| `tabcat:hub` | (tests) | The hub's address. Read only on `localhost`, `127.0.0.1` and `*.localhost` (`data/hub.ts`), before `/_corecat/site.json` |
| `corecat:device` | `@corecat/client/sync`, `data/devices.ts` | This browser's id: sent with its changes and its open tabs |

The hub's own storage (the server's address, its token) is hubcat.ghyeok.com's, inside its iframe; the dashboard never
sees the token.

### BroadcastChannel and Web Locks

Not stored, but how the dashboards open in one browser stay one:

| Name | What |
|---|---|
| BroadcastChannel `tabcat:doc` | Every change: `{ from, steps, how }`, applied by the others (`store.ts`) |
| BroadcastChannel `tabcat:sync` | The sync status from the leading dashboard; `{ ask }`, `{ again }` (`sync.ts`) |
| BroadcastChannel `tabcat:aside` | Data kept aside changed (`sync.ts`) |
| Web Lock `tabcat:sync` | Held by the one dashboard that talks to the server (`sync.ts`) |

## 2. The extension

`chrome.storage`, the extension's own (`apps/extension/lib/`). None of it is the user's data: losing it loses nothing.

### `chrome.storage.local`

| Key | Module | Value |
|---|---|---|
| `tabcat:view` | `view.ts` | `{ at, workspaces: Outline[], settings: { closeOnSave, pinnedDashboard, language, theme, defaultGroupId } }`: the board's outline (no links) and the settings the extension acts on, as the dashboard last sent them |
| `tabcat:outbox` | `outbox.ts` | `Sent[]`: saves (and undos of saves) waiting for the dashboard (see [api.md](api.md)) |
| `tabcat:tabGroupLooks` | `tabgroups.ts` | `{ <node id>: { title, color } }`: how each group's or folder's tab group should look, to link a restored one again |
| `corecat:sites` | `sites.ts` (corecat's `@corecat/extension/sites`) | `[<origin>]`: the servers' own sites allowed, in the order allowed (`https://tabcat.example.com`, an origin with its port if any). Only these may use the `tabcat-dashboard` port |
| `tabcat:dashboard` | `env.ts` | `<origin>/`: the dashboard's address, an allowed site's; none: the default (tabcat.ghyeok.com, or a test build's `WXT_DASHBOARD_URL`). Set when a site is allowed; a site taken back: another still allowed (the last) or removed |

1.x's keys stay as 1.x left them, read once by `legacy` and not deleted yet: `tabcat` (the data), `tabcat:settings`,
`tabcat:trash`, `tabcat:history`, `tabcat:sync`, `tabcat:device`, and 1.x's others (`tabcat:look`, `tabcat:popupLook`,
`tabcat:linked`, `tabcat:allowedOrigins`, `tabcat:declinedOrigins`, `tabcat:ignored`, `tabcat:snap:*`...), which 2.0
neither reads nor writes. A later version removes them.

### Registered content scripts (`chrome.scripting`)

Not storage, but kept by the browser across restarts (`persistAcrossSessions`): one per host allowed, id
`corecat-bridge-<the host's pattern, its other characters as ->`, `matches: ['<scheme>://<host>/*']`,
`js: ['content-scripts/tabcat-bridge.js']`, `runAt: 'document_start'`. Its host permission is the optional one the
person granted. Both go when the host's last allowed site is taken back. The script keeps nothing.

### `chrome.storage.session` (gone when the browser closes)

| Key | Module | Value |
|---|---|---|
| `tabcat:tabGroups` | `tabgroups.ts` | `{ <tab group id>: <node id> }`: tab groups opened for a group or folder (ids don't outlive the browser) |
| `tabcat:lastSave` | `saving.ts` | `{ id, closed: TabInfo[] }`: the popup's last save, for its undo |
| `tabcat:cameFrom` | `dashboard.ts` | The tab the shortcut was pressed on, to go back to |
| `tabcat:tabUrls` | `dashboard.ts` | `{ <tab id>: <url> }`: what each tab showed, to send a tab that went to the dashboard's address back |
| `tabcat:editing` | `dashboard.ts` | `[<tab id>]`: dashboard tabs being edited in (never closed or moved) |

## 3. The server

The user's own server: hubcat-server, which is corecat's server with each app's plugin. corecat's tables (accounts,
sign-ins, tokens, sync, shares, mail, the security record, settings) are described in corecat
(`corecat/server/corecat/db.py`). tabcat's data in them:

| Table | tabcat's rows |
|---|---|
| `sync_ops` | `(user_id, app = 'tabcat', seq, op_id, device, at, body)`: each change, its `body` a `{ v: 1, ops }` ([api.md](api.md#3-the-sync-body)), numbered per account; `op_id` unique per account |
| `sync_snapshots` | `(user_id, app = 'tabcat', seq, at, body)`: the account's latest whole copy, its `body` a `Doc`. Changes long before it are let go |
| `shares`, `share_members`, `share_ops`, `share_snapshots`, `mail` | Shared workspaces (`app = 'tabcat'`): each share's data (a `Doc` with its one workspace, changed by `{ v: 1, ops }` bodies as an account's), who's in it as what, and the Mailbox (invites, their answers, `removed`, `left`) |

### `device_tabs` (the plugin's own, `apps/plugin/tabcat_server/plugin.py` `app.schema`)

Each of an account's browsers and what it has open, as it last said. `volatile`: its changes alone don't make a backup differ from the one before.

```sql
create table if not exists device_tabs (
  user_id integer not null references users(id) on delete cascade,
  device text not null,
  name text not null default '',
  at real not null,
  body text not null,
  label text not null default '',
  forgotten real,
  position integer,
  session text,
  primary key (user_id, device)
);
create index if not exists device_tabs_session on device_tabs(session);
create index if not exists device_tabs_device on device_tabs(device);
```

| Column | Meaning |
|---|---|
| `user_id` | The account |
| `device` | The browser's id (`corecat:device`), ≤ 64 |
| `name` | What the browser calls itself ("Chrome on Windows"), ≤ 60 |
| `at` | When it last sent its tabs (Unix seconds). Rows older than 30 days are deleted; older than 7 days, not listed |
| `body` | `{"windows": [{ focused, tabs: [{ url, title, icon, pinned, active, group }], groups: [{ id, title, color }] }]}`, cleaned (see [api.md](api.md)) |
| `label` | The name the user gave it, ≤ 30 (`''`: none) |
| `forgotten` | When it was hidden from the open tabs panel (`null`: shown) |
| `position` | Its place in the user's order (`null`: after the others, as they came) |
| `session` | The first 16 characters of the sign-in it sent with (a hub's token or a cookie): listed only while that sign-in lasts; `null` after it signs out (its tabs blanked, its name kept) |

### Moving a 1.x server in

`hubcat-server migrate --from tabcat ~/.tabcat` (corecat's `migrate.py`, read only on the 1.x side) moves the accounts,
the synced data (`sync_ops`, `sync_snapshots`, as they are), shares and mail. The plugin's `from_1x` copies
`device_tabs`' `name`, `label`, `forgotten`, `position`, `at` and `body` (its `session` left empty: each browser signs in
again), and reports each account's workspaces, categories, groups, folders and links.
