# Permission changes: 1.3.0 → 2.0.0

For the Chrome Web Store review of 2.0.0 (and Edge's). 1.3.0 is 1.x's `manifest.json` at commit `dfac348` (as its `tools/release.py` packed it
for the store: no `key`, no `localhost`/`127.0.0.1` matches). 2.0.0 is what `npx wxt build` makes from
`apps/extension/wxt.config.ts` with corecat's `familyManifest` (checked on 2026-12-12: `.output/chrome-mv3/manifest.json`).

**In short: three permissions are taken away, none added; the host access to tabcat.ghyeok.com and the content script
in its manifest are gone. `scripting` and the optional access to sites stay, for a new use: a server's own site the
person allows (below). Updating shows no new warning, so Chrome doesn't turn the extension off on update.**

## The two manifests

| | 1.3.0 (store package) | 2.0.0 (store package) |
|---|---|---|
| `permissions` | `tabs`, `storage`, `unlimitedStorage`, `contextMenus`, `alarms`, `favicon`, `tabGroups`, `scripting` | `tabs`, `tabGroups`, `contextMenus`, `storage`, `scripting` |
| `host_permissions` | none | none (a `test` build only: `http://*.own.localhost/*`, the tests' own site, as a test can't click the browser's prompt) |
| `optional_host_permissions` | `https://*/*`, `http://*/*` | `https://*/*`, `http://*/*` (the same; asked for one site at a time) |
| `content_scripts` | `content.js` on `https://tabcat.ghyeok.com/*` (and `http://localhost/*`, `http://127.0.0.1/*` outside the store package), at `document_start` | none in the manifest. `content-scripts/tabcat-bridge.js` is registered at run time (`chrome.scripting.registerContentScripts`), on a site the person allowed only |
| `externally_connectable` | `https://*.ghyeok.com/*` | `https://*.ghyeok.com/*` (unchanged; test and development builds add `http://localhost/*`) |
| `web_accessible_resources` | `_favicon/*` (tabcat.ghyeok.com, localhost); `icons/icon16.png`, `connect.html` (any http/https page); `hello.json`, `link.html` (`<all_urls>`) | `hello.json`, `allow.html` (`<all_urls>`) |
| `background` | `background.js`, `type: module` | `background.js` (WXT's bundle) |
| `action` | popup `popup.html` | popup `popup.html` |
| `commands` | `_execute_action` Alt+Shift+C, `open-dashboard` Ctrl+Shift+X (⌘+Shift+X), `save-tab` Alt+Shift+S, `save-window` Alt+Shift+A | the same |
| `minimum_chrome_version` | none | `123` |
| `default_locale`, `_locales` | `en`; en, ko, ja, zh_CN, es, de, fr, pt_BR | `en`; en, ko |
| `key` | in the repository's manifest, taken out for the store | only in `test`, `development` and `hand` builds (`dev-key.pub`: id `hfokoomgbkgbhioifhmcdgnkblnaidhl`, the same as a 1.2.0+ copy installed by hand); none in the store build, which keeps the store's id `ojkddimicblompbmfelkfocpgmeflaib` |

What WXT and corecat add to `wxt.config.ts`'s own manifest: `manifest_version: 3`, `background.service_worker`,
`action.default_popup` (from `entrypoints/`), and, from `familyManifest(mode)`, `externally_connectable` and
`web_accessible_resources` for `hello.json` (made at build time by `familyHooks`) and `allow.html`; and
`SITE_PERMISSIONS` (`@corecat/extension/wxt`): `scripting` and the optional hosts. corecat's `SERVER_PERMISSIONS`
(`identity`, optional hosts) is **not** used: the extension doesn't connect to a server.

(The `hand` build's `externally_connectable` extra for the tailnet preview is gone: a hand build's dashboard at another
address is allowed like any server's own site.)

## Removed

| Permission / entry | Why it was there in 1.x | Why it's gone in 2.0 |
|---|---|---|
| `unlimitedStorage` | The user's data was kept in `chrome.storage.local` | The data is kept by the dashboard (tabcat.ghyeok.com's IndexedDB); the extension keeps only a small outline and the outbox |
| `alarms` | Automatic sleep after idle minutes | The feature is removed (putting tabs to sleep by hand stays: `chrome.tabs.discard`, under `tabs`) |
| `favicon` | Icons from Chrome's favicon cache, served to the dashboard via `_favicon/*` | The dashboard shows a link's icon from its tab's icon address or the site's `/favicon.ico` |
| Content script on tabcat.ghyeok.com (and its host warning) | The bridge between the dashboard page and the extension | The dashboard connects with `chrome.runtime.connect(id)` (`externally_connectable`, already there since 1.3.0) |
| `web_accessible_resources`: `_favicon/*`, `icons/icon16.png`, `connect.html`, `link.html` | Icons for the dashboard; the connect and link windows opened from server pages | Those features are gone |

## Kept

| Permission | What it's for in 2.0 |
|---|---|
| `tabs` | Reading open tabs' titles, URLs and icons (the open tabs panel, saving); opening, moving, closing, reopening and discarding tabs; bringing the dashboard forward |
| `tabGroups` | Opening a group as a tab group, keeping it named and coloured like its group, showing tab groups on the dashboard |
| `contextMenus` | Open tabcat, save this tab / link / window, put inactive tabs to sleep, close duplicates |
| `storage` | `chrome.storage.local`: the board's outline for the popup, the outbox, tab groups' looks. `chrome.storage.session`: which tab group is which group, the shortcut's way back, the popup's undo |
| `externally_connectable` `https://*.ghyeok.com/*` | The dashboard's port (tabcat.ghyeok.com only is answered: other origins are disconnected), and the CSW Studio apps' `hello` (family protocol 1) |
| `web_accessible_resources` `hello.json` | `{ app, version, protocol, caps }`, readable by any page, so the other CSW Studio apps can tell tabcat is installed. Nothing of the user's |
| `scripting` | Kept, for another use. 1.x: the content script on the user's server and on linked addresses (both gone). 2.0: the connection script on a server's own site the person allowed (`registerContentScripts`, `persistAcrossSessions`; taken out with `unregisterContentScripts` when the site is taken back) |
| `optional_host_permissions` (`https://*/*`, `http://*/*`) | Kept, for another use. 1.x: the user's server (sync from the extension), linked addresses, the explore page's checks (all gone). 2.0: one site at a time, `<scheme>://<host>/*`, asked from the extension's own allow window when the person clicks **Allow**; given back when the site is taken back from the popup (or removed in the browser's site settings) |
| `web_accessible_resources` `allow.html` | The allow window: the dashboard at a server's own site opens it (`?site=<its origin>`). It shows the site and does nothing until the person clicks **Allow** in it |

## Warnings

Checked with `chrome.management.getPermissionWarningsByManifest` in Chromium 159 (as 1.x's `tests/test_permission_warnings.py`
does), on both store manifests:

| | Install warnings |
|---|---|
| 1.3.0 | *Read and change your data on tabcat.ghyeok.com* · *Read your browsing history* · *View and manage your tab groups* |
| 2.0.0 | *Read your browsing history* · *View and manage your tab groups* |

(Checked again on 2026-12-12 with `scripting` and the optional hosts in, by `tests/extension/test_bridge.py`: the same two.
Its 1.3.0 side is the tag's manifest with localhost still in the content script, so its host warning reads *127.0.0.1,
localhost, and tabcat.ghyeok.com*; the store package's said tabcat.ghyeok.com only.)

- **On install**, 2.0.0 shows the two warnings above (*Read your browsing history* comes from `tabs`, *View and manage
  your tab groups* from `tabGroups`; `contextMenus`, `storage` and `scripting` show none, and optional host permissions
  are not warned of at install).
- **On update from 1.x**, nothing new is asked: 2.0.0's warnings are a subset of 1.3.0's, so Chrome updates it silently
  and doesn't disable it. The host warning for tabcat.ghyeok.com simply goes.
- An optional permission is asked for only when the person allows a server's own site, from the extension's allow
  window: the browser's own prompt names that one site (*Read and change your data on <site>*). Someone who uses
  tabcat.ghyeok.com is never asked. (1.x asked the same way for a server's or a linked address's host.)
- `externally_connectable` and `web_accessible_resources` give no warning.
- `minimum_chrome_version: 123`: browsers older than Chrome 123 (March 2024) stay on 1.3.0.

## If the reviewer asks

**Why does the extension need `tabs` when it has no host permissions?**
```
tabcat's dashboard (https://tabcat.ghyeok.com) shows the user's open tabs (titles, URLs, icons) so they can be dragged into groups and saved, and the toolbar button saves the current tab's title and URL. Those need the tabs permission; tabcat never reads or changes page content, so it needs no host permission for them.
```

**externally_connectable `https://*.ghyeok.com/*`**
```
tabcat's dashboard is the web page https://tabcat.ghyeok.com. It connects to the extension with chrome.runtime.connect to list, open, move, close and discard tabs and to receive the tabs saved from the toolbar button. The extension answers only https://tabcat.ghyeok.com on that port and disconnects any other origin. The other apps by the same developer at *.ghyeok.com (pdfcat, bibcat) may only ask which version is installed and what it can do (hello). This replaces 1.x's content script on tabcat.ghyeok.com, so the host permission it needed is gone.
```

**Why does the extension need `scripting`?**
```
tabcat's dashboard can also be served by the person's own server, at the server's own address (a self-hosted server can serve tabcat's pages itself). When the person opens it there, the dashboard offers "Allow tabcat on this site"; the extension's own window (allow.html) shows that site, and only when the person clicks Allow there (and then accepts the browser's own prompt for that site) does the extension register one content script, with chrome.scripting.registerContentScripts, for that site only. The script is part of the extension package (no remote code). It only passes messages between tabcat's dashboard page on that site and the extension, the same messages tabcat.ghyeok.com sends through externally_connectable. Nothing is read from the page or from any other page. Taking the site back (from the extension's popup, or the browser's site settings) unregisters the script.
```

**Why `optional_host_permissions` `https://*/*`, `http://*/*`?**
```
They are never asked for at install or update. They exist because the address of a person's own server cannot be known in advance: when the person allows their server's site from the extension's own window, the extension asks the browser for that one host (chrome.permissions.request, from the click), so the connection script above can run there. One site at a time, only for sites the person allows; given back (chrome.permissions.remove) when the site is taken back. The extension collects no data and sends nothing anywhere: it keeps only the list of sites allowed and which address its dashboard opens at.
```

**Where did the user's data go?**
```
From 2.0 the data is kept by the dashboard page in the browser's own storage for tabcat.ghyeok.com (IndexedDB). On its first start, the dashboard asks the extension once for the data 1.x kept in chrome.storage.local and keeps it from then on; the extension's 1.x copy is left untouched for now, so nothing can be lost, and will be removed in a later version. Nothing is sent off the user's computer.
```

## Checking it again

```sh
cd apps/extension && npx wxt build      # .output/chrome-mv3/manifest.json (the store build: no key)
```

Then compare its `permissions`, `optional_host_permissions`, `content_scripts`, `externally_connectable` and
`web_accessible_resources` with the table above. `tests/extension/test_bridge.py` then checks the warnings: this
build's are fewer than 1.3.0's, none new (it needs that store build in `.output/chrome-mv3`, or it skips the check).
