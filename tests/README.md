# Browser tests

End-to-end checks in Chromium with the extension loaded: the dashboard (the `pages` worktree in `web/`,
or `TABCAT_WEB`) is served on :8765 and each test starts a fresh profile.

```sh
pip install playwright && python -m playwright install chromium
python tests/run.py              # all of them
python tests/test_tab_groups.py  # one
```

| Test | Covers |
|---|---|
| `test_boot.py` | start-up: blank → spinner → board, the extension / browser notices |
| `test_any_symbol.py` | any symbol for any kind: a link an emoji, a group a site's icon by its address, a folder an uploaded image, a workspace an image's address; one kept, cleared back to the page's icon |
| `test_board.py` | collapse, select, delete, notes, category switches, search, language |
| `test_tab_groups.py` | "Open all" as a tab group: title, colour, symbol, rename sync, setting |
| `test_summon.py` | the dashboard comes to the current window: its address, the popup |
| `test_popup.py` | the toolbar popup: counts, undo, saving a window undone, the dashboard line |
| `test_tour.py` | installed fresh: the dashboard opens and offers its tour; the tour |
| `test_app.py` | the dashboard as an installable app: manifest, install offers; the default shortcut |
| `test_look.py` | the logo in the accent colour, the logo symbol, symbol picking with Enter, flags, folder indent |
| `test_column_edge.py` | a card dropped at the board's left edge: the first column, the others shifted right |
| `test_travel.py` | moved to another category or workspace: it flies there, and back when undone; held over a tab while dragging, it opens |
| `test_empty_columns.py` | an empty category, the columns changed: its New group card glides to its new size |
| `test_explore.py` | the explore page: servers found, searched, Connect, an address checked by hand |
| `test_lone_dashboard.py` | a window left with the dashboard alone closes (its last tab closed, or dragged away: pinned, the dashboard goes along); not when tabcat closed them |
| `test_local_server.py` | a server at localhost: connected, its dashboard has the Account button (the dashboard alone there, none) |
| `test_link_name.py` | adding a link: its name follows the address (the site's name) until typed by hand |
| `test_history.py` | one undo / redo history across open dashboards |
| `test_compat.py` | the features the extension reports; it keeps what a newer dashboard sends |
