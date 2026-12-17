<p align="center"><img src="apps/web/public/icons/app-192.png" width="96" alt=""></p>

<h1 align="center">tabcat</h1>

<p align="center">
Save your tabs into groups and open them again whenever you need.<br>
Tabs you're not using are put to sleep to keep things light.
</p>

<p align="center">
<a href="https://chromewebstore.google.com/detail/tabcat/ojkddimicblompbmfelkfocpgmeflaib"><img src="https://img.shields.io/chrome-web-store/v/ojkddimicblompbmfelkfocpgmeflaib?label=Chrome%20Web%20Store&logo=googlechrome&logoColor=white&color=8b5cf6" alt="Chrome Web Store version"></a>
<a href="https://github.com/nda111/tabcat/releases/latest"><img src="https://img.shields.io/github/v/release/nda111/tabcat?label=release&logo=github&color=8b5cf6" alt="Latest release"></a>
<a href="https://tabcat.ghyeok.com/"><img src="https://img.shields.io/website?url=https%3A%2F%2Ftabcat.ghyeok.com%2F&label=tabcat.ghyeok.com&color=8b5cf6" alt="The site"></a>
<a href="LICENSE"><img src="https://img.shields.io/github/license/nda111/tabcat?color=8b5cf6" alt="Licence: AGPL-3.0"></a>
</p>

<p align="center">
<a href="https://tabcat.ghyeok.com/"><b>Open tabcat</b></a> ·
<a href="https://chromewebstore.google.com/detail/tabcat/ojkddimicblompbmfelkfocpgmeflaib"><b>Chrome Web Store</b></a> ·
<a href="https://hubcat.ghyeok.com/"><b>Your own server</b></a> ·
<a href="https://github.com/nda111/tabcat/issues">Report a problem</a>
</p>

<p align="center"><picture>
<source media="(prefers-color-scheme: dark)" srcset="store/v2/demo-dark.webp">
<img src="store/v2/demo-light.webp" width="860" alt="tabcat in use: a tab dragged from the open tabs panel into a group on the board, the panel folded to its rail and opened again, a search, and another workspace">
</picture></p>

---

Keep as many tabs open as you like. tabcat saves them as links in groups you arrange on a board, opens them again in
one click, and puts the ones you aren't using to sleep so your browser stays quick. It's free, there's no account, and
your data stays in your browser (or, connected to your own CSW Studio server, the same in all your browsers).

It's one of the CSW Studio family: [pdfcat](https://github.com/nda111/pdfcat) reads and edits PDFs,
[bibcat](https://github.com/nda111/bibcat) keeps your papers, [dbcat](https://github.com/nda111/dbcat) keeps your files, and
[hubcat](https://hubcat.ghyeok.com) is the server they share.

## Getting started

Install tabcat from the [Chrome Web Store](https://chromewebstore.google.com/detail/tabcat/ojkddimicblompbmfelkfocpgmeflaib)
(Chrome, Edge, Brave, Whale and others). A welcome page opens; then press <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>X</kbd>
(<kbd>⌘</kbd>+<kbd>Shift</kbd>+<kbd>X</kbd> on macOS) any time to bring up the dashboard, and again to go back to your tab.

tabcat has two parts you use:

- **The dashboard**, at [tabcat.ghyeok.com](https://tabcat.ghyeok.com/): the board, and where your data is kept, in this
  browser. It works on its own, on a computer or a phone.
- **The extension** for Chromium-based browsers: what only the browser can do. It reads your open tabs and windows;
  opens, moves and closes tabs and puts them to sleep; keeps tab groups looking like their group; brings the dashboard
  up with a shortcut; and saves the tab you're on from its toolbar button or the right-click menu. It keeps none of
  your data.

More ways in:

- **Without the extension.** Open <https://tabcat.ghyeok.com/> in any browser, a phone's included: the board, editing,
  search and opening links all work. What needs the extension (the open tabs, tab groups, saving from the toolbar) is
  left out.
- **As an app.** Install the dashboard from your browser's address bar (or *Install app* in the sidebar) to give it a
  window of its own.
- **Coming from 1.x.** tabcat 1.x kept your data in the extension. The first time the 2.0 dashboard opens with the
  extension there, it takes that data over, once; the extension keeps its copy for now, untouched.

### Installing the extension by hand

Each [release](https://github.com/nda111/tabcat/releases/latest) has the extension as `tabcat-extension-<version>.zip`,
sometimes newer than the store's. Unzip it, open `chrome://extensions`, turn on **Developer mode**, and choose
**Load unpacked** with the unzipped folder.

## What you can do

**Save tabs.** Drag a tab from *Open tabs* onto a group, or a window's header to save every tab in it. From any page,
the toolbar button saves the tab to the group you pick, and <kbd>Alt</kbd>+<kbd>Shift</kbd>+<kbd>S</kbd> /
<kbd>A</kbd> saves the tab or the whole window. Saved with the dashboard closed, they wait in the extension and land
on the board the next time it opens.

**Keep them in order.** Workspaces, each split into categories. Groups are cards on a board; they hold links and
folders, up to four levels deep. Drag anything anywhere, give anything a symbol (an emoji, a letter, the logo or a
picture of yours), give groups a colour, and write notes in Markdown with checkboxes and math.

**Open them again.** Click a link to open it, or open a whole group or folder at once, as tabs or as a tab group that
keeps the group's name and colour.

**Stay light.** Put tabs you aren't looking at to sleep, and close duplicate tabs in one click.

**Find anything.** <kbd>Ctrl</kbd>+<kbd>F</kbd> searches links, folders, groups and notes (Korean by its first
consonants too).

**Change your mind.** <kbd>Ctrl</kbd>+<kbd>Z</kbd> undoes adding, editing, deleting, moving and saving, and closing
tabs, in every dashboard open in the browser; closed tabs come back where they were. What you delete stays in the
**Trash** for 30 days, and each thing there says how many are left.

**Make it yours.** Light and dark themes, text size, the number of columns, English and 한국어.

## Your data

Without a server, everything stays in your browser: the dashboard keeps it in tabcat.ghyeok.com's storage on your
device, and the extension keeps only the outline of your board (no links) so its toolbar button can show where to
save. There's no account, no analytics, no ads. Connected to a server of your own, your data is kept there too, and
nowhere else. Opened at a server's own site, the dashboard keeps it in that address's storage instead. Export it to a
file, and import it again, in Settings. The full [privacy policy](https://tabcat.ghyeok.com/privacy) is on the
dashboard's site.

## Your own server

When you want the same board in every browser, run **hubcat server** on a computer of yours: one server for all the
CSW Studio apps, with tabcat's plugin in it (`tabcat-server`, which hubcat's server comes with; you don't install it
on its own). See [hubcat](https://github.com/nda111/hubcat#getting-started): that's where to start. The plugin's wheel
on tabcat's [releases](https://github.com/nda111/tabcat/releases) is what hubcat's release is built with, not
something to install by hand.

Then, in the dashboard, open **Account** in the sidebar and connect: the connection is made through the hub at
[hubcat.ghyeok.com](https://hubcat.ghyeok.com/), once for every app in that browser. tabcat's pages are still opened at
tabcat.ghyeok.com (or at your server's own site, below); your server only holds your account and your data.

- **The same board in every browser** signed in to your account, live. Changes made offline wait and go once the server
  is back.
- **Your other browsers' tabs.** What's open in each of your account's browsers, in the open tabs panel, to open here.
  A browser's tabs are sent while a tabcat dashboard is open in it.
- **Shared workspaces.** Share a workspace with other accounts on your server (**Share…** in its menu) as managers,
  editors or viewers. They accept in their **Mailbox** in the sidebar, and from then on the workspace changes for all of
  you at once. The people button in the board's heading shows who's in it; leave one shared with you from its menu.
  A link whose address is a script (`javascript:` and the like) isn't opened, whoever put it there.
- **Your files in dbcat.** With dbcat on the server, Settings can save an export to your files there, and import one from
  there.
- **Connecting a browser that has data of its own** to an account that has some too: you choose whether to import it as
  a new workspace, keep it aside, merge the two, or replace the account's. Anything a choice could lose is kept aside in
  Settings, and the choice can be undone.
- **Left behind before 2.1.** Earlier versions could miss sending some changes (tabs saved with the dashboard closed,
  mostly). 2.1 finds them, once in each browser, and you pick what to send; the list is in **Settings** too. Open each of
  your browsers once before you disconnect it.

Coming from tabcat server 1.x: its accounts and data move into hubcat server with
`hubcat-server migrate --from tabcat ~/.tabcat` (try `--dry-run` first).

### Your server's own site

The server can also serve the hub and tabcat's pages itself, at addresses of its own: subdomains of one domain
(`hub.example.com`, `tabcat.example.com`) or ports of one host. Turn it on with the server's `site` setting (see
hubcat's [Your own site](https://github.com/nda111/hubcat/blob/main/server/README.md#your-own-site)). The pages it
serves are the dashboard's own build, carried in the plugin's wheel (`tabcat_server/web/`); at that address the
dashboard finds its hub from the server's `/_corecat/site.json`, so nothing is built in for it. The browser keeps that
address's data apart from tabcat.ghyeok.com's.

- **The extension there.** It talks to tabcat.ghyeok.com directly, but to your site only once you allow it: the
  dashboard there shows **Allow tabcat on this site**. Its button opens the extension's own window; click **Allow** there
  and accept the browser's prompt for that one site. The extension then puts a small connection script in that site's
  pages, which only passes messages between the dashboard and the extension, and opens the dashboard at that site from
  then on. It stays allowed when the extension updates.
- **Taking it back.** The toolbar button's popup lists the sites allowed, each with **Take back** (or remove the site's
  access in the browser's extension settings). The script goes, and the dashboard opens at tabcat.ghyeok.com again.

## Questions and problems

Found a bug or have an idea? Tell us in [Issues](https://github.com/nda111/tabcat/issues). Every shortcut and gesture
is in **Help** on the dashboard.

## Working on it

tabcat's shared parts (its UI, its client of the hub and the server, the extension's kit, the server itself) are
[corecat](https://github.com/nda111/corecat)'s.

| Folder | What |
|---|---|
| `apps/web/` | The dashboard, tabcat.ghyeok.com (React, TypeScript, Vite, `@corecat/ui`, `@corecat/client`): the board, the data and its sync, the welcome, privacy and 404 pages |
| `apps/extension/` | The extension (WXT, TypeScript; its popup in React): tabs, tab groups, the shortcuts, the menus, the popup; the allow window and the connection script for a server's own site |
| `apps/plugin/` | `tabcat-server`, the plugin for corecat's server (hubcat-server bundles it): each browser's open tabs, tabcat's synced data, moving a 1.x server in; its wheel carries the dashboard's build, for a server's own site |
| `tests/` | `all.py` (the whole suite), `extension/`, `web/`, `plugin/` |
| `store/v2/` | The Chrome Web Store listing and the permission changes, for 2.0 |
| `docs/v2/` | The code's structure, its APIs and what it keeps |

The code, how its parts talk and what each keeps: [docs/v2/structure.md](docs/v2/structure.md),
[docs/v2/api.md](docs/v2/api.md), [docs/v2/database.md](docs/v2/database.md). (1.x, its extension, server and
dashboard, is in the history up to commit `dfac348`.)

The dashboard, the extension and the plugin take corecat from its [release files](https://github.com/nda111/corecat/releases)
(the URLs in `apps/*/package.json` and `pyproject.toml`; moving to a new corecat means changing the version in each, and
`CORECAT_REF` in `.github/workflows/release.yml`). The plugin's tests also run corecat's own server tests, from corecat's
folder beside this one (`../corecat`, at the same release). To try corecat's unreleased work, point at that folder
locally (`npm i ../../../corecat/ui` in an app) and put the release URL back before committing.
Python is managed with [uv](https://docs.astral.sh/uv/); `uv sync` here puts Node.js, npm, Playwright, corecat's server
and the plugin (editable) in `.venv`.

```sh
uv sync && export PATH=$PWD/.venv/bin:$PATH && npm install
npm run dev                        # the dashboard at http://localhost:5175
npm run dev:extension              # the extension, in a browser of WXT's
npm run typecheck
npm run build                      # apps/web/dist, and apps/extension/.output/chrome-mv3

# the extension's test build: localhost may talk to it, the dashboard at the address given
cd apps/extension && WXT_DASHBOARD_URL=http://localhost:5175/ npx wxt build --mode test && cd ../..

# the plugin's wheel, with the dashboard in it (for a server's own site): the dashboard first
npm run build -w @tabcat/web && uv build --wheel apps/plugin

python tests/all.py                # everything: typecheck, build, the plugin's tests, the browser tests
python tests/all.py web/test_drag  # some (their paths under tests/, no .py)
```

- The browser tests (`tests/extension/`, `tests/web/`, Playwright in Python) build the extension's test build and the
  dashboard when their sources change, and use ports from 8800 up, two each (`TABCAT_TEST_PORT`). The dashboard's
  tests of the server run a corecat server with the plugin and a hub of their own (`tests/web/server.py`).
- The plugin's tests are corecat's server tests run with the real plugin (`tests/plugin/corecat_tests.py`).
- `THIRD_PARTY_NOTICES.txt` (the licences of the fonts and libraries tabcat is made with) is written by the build.
- **Releases.** The version is in the root `package.json` only: the dashboard, the extension and the plugin share it.
  Work goes on a branch named for the next version, merged into `main`; pushing `main` publishes tabcat.ghyeok.com. A
  `vX.Y.Z` tag runs `.github/workflows/release.yml`, which puts the extension's zip and the plugin's wheel on the GitHub
  release, with the version's part of [CHANGELOG.md](CHANGELOG.md) as its notes.

## Licence

© 2026 Yu Geunhyeok. [AGPL-3.0-only](LICENSE).

Anyone may use, change and distribute it. Who distributes a changed version, or offers it as a service over a network, has to
publish its source under the same licence. What you keep in tabcat, and what you export from it, comes with no conditions at all.

The name tabcat and its logo are not given by this licence: a changed version that's distributed has another name and logo.

The licences of the fonts and libraries tabcat is made with are in [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt).
