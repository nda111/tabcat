# Changelog

What changed in each release of the tabcat extension (the server's: [server/CHANGELOG.md](server/CHANGELOG.md)). The full notes, with how to install and update, are on [GitHub Releases](https://github.com/nda111/tabcat/releases).

## 1.3.0

- **The CSW Studio family**: pdfcat, bibcat and tabcat find each other without updating the extension. Their pages at
  *.ghyeok.com ask tabcat whether it's installed and what it can do; on a server of your own, an app asks once to be
  linked (**Link this app with tabcat?**). **Server ▸ Linked addresses** on the toolbar button's menu links the site
  you're on, finds the family's apps through the servers you've linked or connected to, and lists them (ignore or
  unlink any). Nothing you keep in tabcat is shared with them.
- **A new logo**: a cat holding its cards, in your accent colour everywhere (the toolbar button, the dashboard's tab,
  its pages and the server's), as one flat shape.

Dashboard (live once deployed, no extension update needed):

- At an address another app used before (a server's port that was bibcat's, say), its leftover service worker no
  longer hands the dashboard that app's files (its icon in the tab, and tabcat's own files kept as they were).

## 1.2.0

- **Installed by hand? Export first.** From this version, a copy installed by hand (unzipped, Load unpacked) has an id of its own, the same everywhere, so it is a new extension to Chrome and doesn't see the old copy's data. Before replacing the folder: Settings (Data) → **Export data** (and **Export settings**, for your look and language); after reloading: **Import data** (and **Import settings**) from those files. Connected to a server, connect again and your data comes back from it. Installed from the Chrome Web Store: nothing to do, it updates with everything kept.
- **Safer recovery after a crash**: if the browser's storage reads empty after a crash, tabcat no longer fills it with the starter data or sends that to the server as "everything deleted"; connected to a server, it takes back what was synced. The starter data is put in only on a first install.
- **Open tabcat** (toolbar, shortcut, menu) goes to your server's dashboard whenever you're connected to one.
- Links opened from the dashboard open in the window it's in now, not the one it was in before you brought it over.
- **The dashboard comes with you**: bring another browser window to the front and the pinned dashboard moves there (the tab you're on stays shown). There's only ever one: a second pinned dashboard closes. Rather have it a plain tab? Turn off **Keep the dashboard as a pinned tab** in Settings (Tabs): it then stays where it is, brought to the front there when you open it (this browser's own setting).
- **A window left with only the dashboard closes**, as a window left with no tab does: close its last other tab, or drag it to another window (the pinned dashboard goes along there). Tabs closed from the dashboard itself leave it open: you're looking at it.
- The popup's **Save to** list shows a group's or folder's picture (an uploaded image, an image's address, a site's icon) as its symbol, as the dashboard does; one that won't load shows the default.
- A page on this computer (localhost) not allowed is asked about once: closed without allowing, the window doesn't come back as its pages load or the extension wakes up, until you click **Ask again** on the page. A tabcat server running on this computer is offered **Connect** there instead of Allow (allowed only, it showed the browser's own data, not the server's, with nothing to disconnect).
- The toolbar button's menu has a **Server** menu: Connect to a server (or Disconnect, or Switch to), and below it **Find servers** (the explore page), greyed while connected. In the connect window, Enter another address turns the question into the form smoothly.
- The connect and allow windows open in the middle of the browser window they're about (and stay centred as they fit what they hold), with the question right above its buttons, in your accent from the first moment (opened by a server's page, they showed orange first).
- **Switch servers in one step**: connected to one server and looking at another's dashboard (which says it isn't connected), the toolbar button's menu says **Switch to** that server, rather than only disconnecting from the one you're on. **Connect to a server** fills in the address of a tabcat server on this computer (localhost) too, as it does for others (whatever the server's version: its page is asked).
- A page on this computer you allowed can be allowed no longer: **Stop allowing this page** in its Settings (Data).
- **Connect from the explore page**: a server found there connects in one click: the connect window asks "Connect to this tabcat server?" about it (another address can still be entered). The connect window has **Find servers nearby** below it, to the explore page.
- **On a server not connected**, its pages (the dashboard, sign-in, setup) say only to install tabcat when it isn't there; with tabcat installed (from the Chrome Web Store, or by hand: a copy installed by hand now has an id of its own, the same everywhere, for pages to find it by), they ask only **Use tabcat on this server?**, with **Connect to this server** and, below it, **Find other servers**.

Dashboard (live once deployed, no extension update needed):

- **Any symbol for anything**: links, folders, groups and workspaces each take an emoji, a letter, the logo, or a picture: an image uploaded (the button beside the search), the image at an address, or a site's icon (paste an address into the search). A link left empty shows its page's icon as before. The pictures you've used are offered again, and an image can be dropped on the field (a file, or one dragged from a page). Tabs over the symbols: suggested, your pictures, letters and digits, and each kind of emoji (smileys to flags).
- The accent-coloured buttons answer the pointer too (a shade deeper, a soft glow), and buttons give a little when pressed; in the extension's windows and the server's pages as well.
- Moving a card, link or category to another category or workspace, it flies there (and back when undone).
- Holding a dragged card over a category's tab or a workspace for a second opens it, to drop it exactly where you want.
- A card dropped at the board's left edge takes the first column, pushing the others right.
- In an empty category, its New group card glides to its new size as the number of columns changes, as cards do.
- Adding a link: the name fills in from the site's address ("Overleaf"), until you type your own.
- **Find servers**: tabcat.ghyeok.com/explore lists the tabcat servers on your network and tailnet, searchable, as it opens. Add your own networks (a campus's) to look in; the extension asks the addresses the page can't.
- On the explore page, an address checked by hand can be an http one beyond the local network too: from tabcat.ghyeok.com (https), the extension asks it, as it does for the networks added there (waiting longer for it).
- On the explore page, each server's addresses go nearest first (this computer, the local network, the tailnet; https before http, names before numbers, numbers in order), and each opens in a tab when clicked.
- The explore page's Connect works on a page on this computer not allowed (the explore page your server serves, say): opening the connect window is for any page, as it asks you itself.
- On the explore page, connected to a server already, it says to disconnect first to connect to another (Connect greyed). Its fields, messages and networks move: a focus ring growing in, a message rising in (shaking when something's wrong), a network popping in and shrinking away.
- Emoji search in your language too ("고양이" finds 🐱), whatever the dashboard's language for Korean, Japanese and Chinese letters.
- Selected text is highlighted in your accent, not the browser's blue: on the dashboard, its pages, the extension's windows and the server's pages.
- The symbol picker's search moves: symbols that stay slide to their new places, new ones pop in, those gone fade out. "한국" (or "korea", "미국", "영국"…) finds the flag, as the country is called. Its scrollbar is tabcat's own, with nothing sideways.
- Disconnected from a server, its dashboard shows what anyone first coming to it sees (Use tabcat on this server?), not a window asking to allow it; it rises in as an opening does, also when the page loads again onto it.
- The symbol picker keeps its size as you search: a few results, none or still looking, the dialog no longer jumps (what it says shows in the symbols' area).
- Flags in the symbol picker: search "flag" (or "국기"); on Windows, where flags show as two letters, they're drawn from a font of their own.
- Your other devices: one unheard from for over a day is dimmed ("last seen 2 days ago"); after a week it's out of the list (its sign-in kept: it comes back once heard from). Any can be removed from the list (its menu, or the list's bin), signed in or not; one signed out leaves the list at once.
- On a server, a dashboard whose sign-in ran out (after a laptop's sleep, say) goes to the sign-in page and says so.

## 1.1.0

Connect tabcat to a tabcat server of your own: your tabs in step across browsers, and workspaces shared with others.

- **Connect to a server**: from the toolbar button's menu. Run [tabcat server](https://github.com/nda111/tabcat/releases?q=server-v) on a computer of yours, and tabcat keeps each account's groups, Recently deleted, look and settings the same in every browser signed in to it, live; shows the tabs open in your other browsers; and shares workspaces with others. Without a server, nothing is sent anywhere. See the server's release for everything it does.
- **Several servers, several accounts**: each server and each account on it has its data and look of its own; disconnecting brings back the browser's own.
- **Pages on this computer** (localhost) link up with the extension only once you allow them, in a window of the extension's own.
- **New tabs** are listed with the open tabs, and can be saved.
- **Open tabs** move where you drop them, into or out of tab groups.
- **Default group**: set it in the dashboard; the popup, the right-click menu and the shortcuts save there.
- After an update, open dashboards load again by themselves (not one you're editing in).

The dashboard changes are live already; connecting to a server needs this release.

## 1.0.4

Recently deleted, undoable closing, and scrolling that feels better.

- **Recently deleted**: what you delete stays here for 30 days, at the bottom of the sidebar. Put things back one by one (where they were, or as near as is left), delete them for good, or empty it all.
- **Closing is undoable**: <kbd>Ctrl</kbd>+<kbd>Z</kbd> brings back the tabs or window you closed from the dashboard, in their tab groups.
- **Adding and editing are undoable** too: new groups, links, folders, categories and workspaces, edits and notes.
- **Shortcut check**: if another extension took <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>X</kbd>, the dashboard says so and links to where you can set it.
- **Toolbar popup**: the groups to save to are listed in board order.
- **Scrolling**: lists give a little at their ends and spring back, and a slim scrollbar takes the accent colour under the pointer. With touch, a finger scrolls, a tap clicks, and a finger held still draws a box selection.
- Notices that didn't fit a short window now scroll.

The dashboard changes are live already; Recently deleted, undoable closing and the shortcut check need this release.

## 1.0.3

A small update, before tabcat goes to the Chrome Web Store.

- **Privacy policy opens**: the link in About used to take you back to the dashboard. Now it opens the policy.
- **Privacy policy** in all 8 languages, with a language menu, in your theme and accent colour, at [tabcat.ghyeok.com/privacy](https://tabcat.ghyeok.com/privacy).
- **About** shows when the dashboard was last updated, and asks for extension 1.0.0 or newer.

The dashboard changes are live already; the first one needs this release.

## 1.0.2

A small update, getting tabcat ready for the Chrome Web Store.

- **Chrome Web Store ready**: installed from the store, tabcat updates itself, so the dashboard stops looking for new versions here.
- **Checkbox** in the popup in your accent colour, like everywhere else.
- **Categories**: the underline slides over to the one you pick.
- **New group**: in an empty category, the grey card in the first column steps aside while another column shows its own.
- **Privacy**: what tabcat keeps, and what leaves your browser, at [tabcat.ghyeok.com/privacy](https://tabcat.ghyeok.com/privacy). About links to it.

The dashboard changes are live already; the first two need this release.

## 1.0.1

A small update: tabcat now tells you when there's a new version, and a pinned dashboard keeps its place.

- **Stays first**: pinned, the dashboard stays the window's first tab, even when you pin another tab or drag one in front of it.
- **New versions**: when one is out, a dot appears on **About**, and About links to it. Check any time with **Check for updates** in About, or turn the automatic check off in Settings.
- **Tasks in notes**: write `[ ]` at the start of a line, no `- ` needed. Ticking one animates, and the strike sweeps across the text.
- **Checkboxes** in your accent colour everywhere.
- **Tour**: it says hello now, and the buttons glide from step to step.

The dashboard changes are live already; the first one needs this release.

## 1.0.0

The first release of tabcat 🐱, a tab manager for Chromium-based browsers (Chrome, Edge, Brave, Whale, …).

- **Workspaces, categories and groups**: a board of group cards with links and nested folders, drag and drop for everything.
- **Open tabs panel**: drag a tab or a whole window into a group; open saved links, groups or folders as tabs or tab groups.
- **Light on memory**: close tabs after saving, put inactive tabs to sleep (automatically after a while, if you like), close duplicates.
- **Notes** in markdown with task checkboxes and math; search everything with `Ctrl+F`.
- **Undo and redo** across every open dashboard, including saving from the popup and closing duplicates.
- **Install as an app** for its own window, plus a short tour on first visit.
- Export and import as JSON; light and dark themes with accent colours; 8 languages.
