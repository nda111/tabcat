# Changelog

What changed in each release of tabcat. From 2.0, the dashboard, the extension and the server plugin have one version
together; before it, these are the extension's (the 1.x server's: [server/CHANGELOG.md](https://github.com/nda111/tabcat/blob/dfac348/server/CHANGELOG.md)). The full
notes, with how to install and update, are on [GitHub Releases](https://github.com/nda111/tabcat/releases).

## 2.3.0 (2027-01-01)

Built on corecat 1.13.0.

**Asking askcat**

- With askcat on your server, askcat's cat sits at the bottom right, holding tabcat's cards. Click it, or press Ctrl+K (⌘K), and its
  box opens about what you picked, the category you're looking at, the workspace or your whole board, with a few suggestions and what
  you asked before. The search's results end with **Ask askcat about these**, about the links found. The search keeps Ctrl+F and `/`, and Ctrl+K where askcat isn't.
- What askcat would change is shown first as a card from the cat's bubble, and marked on the board till you answer; a change of many
  fields shows each as it was and as it would be, to untick any. Once done, the bubble says so with its Undo.
- On a phone, the box opens as a sheet without bringing up the keyboard, and Back closes it (or puts a card back into the bubble)
  before leaving the page.
- When askcat isn't on the server or isn't on for your account, there's no cat. What you asked before is forgotten here as you sign out.

**The server plugin**

- Tools for an app on the same server that asks a model for the person (corecat's). They read the board and the open tabs, and change
  the board as the person could in tabcat. To read: `list_tabs` (the tabs open in their browsers, or one browser's), `search` (titles
  and addresses across the board and the open tabs), `workspaces`, `groups` (a workspace's), `group` (a group's or a folder's tabs) and
  `recently_deleted`, `settings` and `browsers` (the list of the person's browsers). To change: `save_tabs` (addresses into a group or
  folder, or a new group), `move` (anything, all of one kind: tabs and folders, groups into a category and a column, categories,
  workspaces; sorting is a move in the new order), `move_tabs`, `edit` (many fields of many things at once: names, addresses,
  descriptions, notes, symbols, colours), `rename`, `make` (a workspace, a category or a folder, as tabcat makes them), `make_group`,
  `trash` (to Recently deleted), `restore`, `delete_forever` (or empty Recently deleted), `change_settings` (the synced settings) and
  `change_browsers` (rename, hide or forget a browser in the list, or reorder it).
- Shared workspaces and the mailbox: `shares` and `mailbox` to read; `share` (with someone, by username, as a manager, an editor or
  a viewer: a workspace not shared yet becomes shared), `share_role` (what someone may do, or handing it on), `share_remove`,
  `leave_share`, `cancel_invite`, `stop_sharing` and `answer_invite`. Only a role's change is undone as a step; the card of each of the
  others says it can't be.
- `export` (workspaces, or the settings, as tabcat's files, into My files) and `import_file` (a tabcat data or settings file you
  attached or have in your files: its workspaces added beside yours, or its settings set, as one step).
- The open tabs, in the browser where tabcat is open: `open_tabs` (addresses, or saved tabs, groups and folders), `close_tabs` (by
  address, or every duplicate), `focus_tab`, `move_open_tabs` (before another tab, or into a new window), `suspend_tabs`,
  `resume_tabs` and `close_window`. The open dashboard does it, through the extension, each as one step (going to a tab aside).
  With no dashboard open, the tool says so.
- A tool's change reaches every open dashboard at once, as another browser's would. Each says beforehand exactly what it will do,
  and each is kept as one step: askcat's Undo (or askcat itself) takes all of it back at once, and does it again. What was changed
  since is left as it is, and said.
- Workspaces shared with the person are in reach too, as they may: one they only view is read, never changed. The open tabs are those of
  browsers still signed in, none hidden from the panel. Long lists come 200 at a time.
- The plugin now needs corecat 1.13 (`corecat-server>=1.13,<2`).

**The dashboard**

- A card's ⋯ menu and the sidebar's language menu give the keyboard's focus back to their button as they shut, and never take it from
  a field you're typing in.
- What's new has this release's news, and lines for 2.2.1 and 2.2.0 under Earlier.

## 2.2.1 (2026-12-18)

Built on corecat 1.8.0.

**The dashboard**

- On a phone or any touch screen, a card's ⋯ menu and the sidebar's language menu open as you let go of a short tap, not the moment
  your finger comes down. So starting to scroll from one of those buttons no longer opens its menu.
- Pressing a menu's button again while the menu is still fading out opens it again. Before, it could open and shut at once.
- A list no longer pulls at its ends while you carry something in it with a finger, and what you carry is let go where your finger
  last was.
- For someone whose extension is still 1.x: the word that it's updating no longer covers the question of what to do with this browser's
  data and the account's. It comes once that's answered or put off.

## 2.2.0 (2026-12-17)

Built on corecat 1.7.0.

**What's new**

- A lightbulb in the sidebar, under Install the app, glows while there's news you haven't opened. It never opens by itself. Inside,
  the newest release's news a page each, with a picture; turn the pages with ‹ ›, the arrow keys, the mouse wheel or a swipe. The
  earlier releases are on the last page.

**Right-click menus**

- Every menu (a card's, a link's, a folder's, a workspace's, what's picked, an open tab's) is in the same order as in the other CSW
  Studio apps: open first, then edit, copy and share, arrange and pick, and moving to the Trash last.
- A card's and a folder's Add a link and Add a folder are now one row, **Add ▸**, with the two inside. On a phone it opens in place,
  with a Back row.
- **Delete** is now called **Move to trash**, as it always went there. In the Trash, **Delete permanently** takes a thing away for
  good. Clear the selection is now Clear selection.

**The dashboard**

- The sidebar's head is the same as the other apps': the logo in the same place, and the sidebar as wide.
- Scroll bars in lists and dialogs no longer show as small white pads.
- On a phone or any touch screen, the tour isn't offered and Help has no Take the tour. On a computer it's as before; its offer now
  makes way for a window you open over it.

**The server plugin**

- It asks for corecat's server 1.6 or later (`corecat-server>=1.6,<2`), as 2.1.0 did; hubcat 1.6 has 1.7.

## 2.1.0 (2026-12-17)

Built on corecat 1.6.0.

**Changes that never reached your server**

- Fixed: with a server, some changes stayed in the browser they were made in, though tabcat said "synced". Above all, tabs saved from the
  extension while the dashboard was closed, and anything changed before the dashboard had reached the hub. Now every change is kept until
  the server has it, offline, after a reload and with the dashboard closed too, and "synced" is said only then.
- What was left behind before is found, once in each browser, and shown in a list: you pick what to send, and nothing is sent by itself.
  Where your server can no longer tell them from links you deleted in another browser, it says so and picks none. What you don't send
  stays in that browser, and the list is in Settings > Data.
- With such things in a browser, tabcat asks before it disconnects or switches account, and can export them to a file first.

**The dashboard**

- The sidebar is the one every CSW Studio app has: the same rows, in the same words, at its foot (Install the app, Help, Mailbox,
  Account, Language, Settings, About). The language is picked there too.
- Recently deleted is now the Trash, a row after your last workspace that says how many things are in it. Each
  thing there says how many days it's kept still; three or fewer stand out.
- Drop groups, links, folders or open tabs on the + beside the categories: a new category is made with them in it. What you drag is
  see-through, so you can see where it would go.
- With dbcat on your server (hubcat 1.5), Settings can save an export to your files there, and import one from there.
- Drawing a box to pick cards no longer makes the board flicker. Esc while drawing puts back what was picked before.

**Opening and big boards**

- The first opening in a browser no longer waits 1.5 seconds for an extension from before 2.0. What such an extension kept still comes in.
- Signed in, that first opening shows your own board, all of it at once, not the starter board until yours comes. If the server doesn't
  answer, it says so, and yours comes in once it does.
- A board with thousands of links opens about three times as fast and takes far less memory. (One group of several hundred links is no
  faster than before.)

**Accounts and sharing**

- Switching account while a dashboard is open keeps each account's shared workspaces in their place, and sends a change that was waiting
  once, when its account is back.
- With two dashboards open, a workspace newly shared with you shows in both, not only after a reload in one.
- Tabs saved, or a file imported, on the untouched starter board now count as yours: connecting to an account asks what to do with them.

**Safety**

- A link whose address is a script (`javascript:` and the like) isn't opened. In a browser without the extension, one that someone had put
  in a workspace shared with you could have run in your dashboard if you opened it.

**On a phone or any touch screen**

- Back closes what's open first, one thing at a time (a menu, a dialog, the search, the sidebar, a note), and only then leaves the page.
- A dialog opening no longer brings up the keyboard.

**The extension**

- What you see in it is as it was. Since 2.0.0, the Chrome Web Store's version: it goes on working at your server's own site after
  it updates.

**The server plugin**

- It asks for corecat's server 1.6 or later (`corecat-server>=1.6,<2`), which hubcat 1.5 has. The dashboard works with a server on hubcat
  1.4 too, without what needs dbcat.

**Good to know**

- The list of what was left behind may not be complete: a changed name or a moved group isn't in it, nor what your server already has in a
  copy from that browser. A browser that signed out before it opened 2.1 has nothing left to find.
- If you still have 2.0 open somewhere, reload it.
- The server plugin is updated with your server, by hubcat 1.5. That updates the server's database, and an older server can't open it
  afterwards: hubcat's notes say how to keep a copy first.

## 2.0.5 (2026-12-14)

Built on corecat 1.5.1.

**The dashboard**

- A list or the page pulled past its end with a finger gives again, as before 2.0.4.
- Code and math wider than a note scroll sideways under a finger going sideways, and leave a finger or the wheel going up and down
  to the board.

**The server plugin**

- It asks for corecat's server 1.5.1 or later (`corecat-server>=1.5.1,<2`).

## 2.0.4 (2026-12-14)

Built on corecat 1.5.0.

**The server plugin**

- It says where tabcat's releases are, so hubcat's `hubcat` command can tell you when a newer tabcat is out.
- It asks for corecat's server 1.5 or later (`corecat-server>=1.5.0,<2`). With it, a server's admin can turn tabcat off for a while
  and on again, its data kept as it is.

**The dashboard**

- A sideways row inside the page takes only sideways touches, leaving up and down to the page.

## 2.0.3 (2026-12-14)

Built on corecat 1.4.0. The extension is built with it too, but isn't on the Chrome Web Store yet.

**The dashboard**

- The open tabs panel folds to its rail and opens again smoothly: its tabs no longer vanish and fly in from far away, and a
  window's name no longer runs under its buttons while the panel widens.
- The account's and the mailbox's buttons in the sidebar are corecat's, the same as in the other CSW Studio apps.
- An answered invite's buttons in the mailbox fade into "Accepted".

**The extension**

- A server's own site you allowed keeps working after the extension updates or reloads, or the browser starts. Before, it
  stopped reaching the extension until it was taken back and allowed again.

## 2.0.2 (2026-12-13)

Built on corecat 1.3.3. The extension is built with it too, but isn't on the Chrome Web Store yet (2.0.0's is there).

**The dashboard**

- The account's button and dialog are now the same in every CSW Studio app. The dialog has a button for the vault
  password, and disconnecting is asked in tabcat's own dialog as before.
- The first loading circle is in the middle of the screen, fades in as the page first draws and fades out as the board
  comes.
- No thick ring or coloured border shows on what has the focus (a note's checkbox, a symbol's box, a browser's heading in
  the open tabs panel).
- Pressing a menu again just as it closes opens it again. The mailbox shrinks smoothly as its last mail is deleted.

**The server plugin**

- It asks for corecat's server 1.3 or later (`corecat-server>=1.3.0,<2`). A server moving to it updates its database
  to version 5 the first time it starts, keeping a copy of the old one first (`<name>.v4.bak`); a server from before
  can't open it after.

## 2.0.1 (2026-12-13)

**The server plugin**

- It asks for corecat's server 1.x (`corecat-server>=1,<2`), the range it was made for, so a server can't put it beside a
  corecat it doesn't work with.
- Built on corecat 1.0.1, from its release files. A server's admin page now updates to a release's own tested set of
  packages, also for a server installed by hubcat's installers.

## 2.0.0 (2026-12-13)

tabcat made again on the CSW Studio apps' shared core ([corecat](https://github.com/nda111/corecat)), with the same
board, the same data and the same layout. Update the extension and open the dashboard once: your groups come along.

**Your data moves to the dashboard**

- Your data now lives in the dashboard (tabcat.ghyeok.com, in this browser), not in the extension. The first time the
  2.0 dashboard opens with the extension there, it takes 1.x's data over once: workspaces, groups, links, notes,
  Recently deleted and settings. The extension keeps its 1.x copy, untouched, in case anything goes wrong; a later
  version removes it.
- Opened before the extension was updated (it showed the starter board), the dashboard still takes 1.x's data in place
  of the starter board, as long as you haven't changed it.
- The data's form is 1.x's as it was, so files exported from 1.x import as before, and a 1.x server's data moves as it is.

**New**

- **The dashboard works without the extension**: in any browser, on a phone too. The board, editing, search, notes and
  opening links work on their own; what needs the extension (the open tabs, tab groups, saving from the toolbar) is
  left out, and on a computer's Chrome a small card offers the extension.
- **A layout for phones**: the board in one column, the workspaces in a panel that slides in.
- **Saved with the dashboard closed**: the toolbar button, the right-click menu and the shortcuts save into the
  extension, which hands it to the dashboard as it opens. Nothing is lost on the way; the popup's **Undo** takes back
  its last save, before or after the dashboard has it.
- **Your own server through the hub**: connect a server once at [hubcat.ghyeok.com](https://hubcat.ghyeok.com/) (from
  **Account** in the sidebar), and tabcat, pdfcat and bibcat all use it. tabcat's pages are still opened at
  tabcat.ghyeok.com; the server keeps only your account and your data.
- **tabcat at your server's own site**: a server can also serve the hub and tabcat's pages at addresses of its own (its
  own domain's subdomains, or its own ports), and tabcat opens there as at tabcat.ghyeok.com, connected to that server.
  The server plugin carries the dashboard for it.
- **The extension there too**: on your server's site the dashboard offers **Allow tabcat on this site**. Allow it in the
  extension's window that opens (the browser asks once more, for that site only), and the open tabs, saving and tab
  groups work there; the toolbar button and the shortcut open the dashboard at that site from then on.
- **Taking a site back**: the toolbar button's popup lists the sites you allowed, each with **Take back** (removing the
  site's access in the browser's settings does the same). The dashboard opens at tabcat.ghyeok.com again.
- **Connecting a browser that has data of its own** to an account that has some too asks what to do with this
  browser's: import it as a new workspace (*Imported from this browser*), keep it aside, merge the two, or replace the
  account's (asked twice). What a choice could lose is kept aside in Settings, to put back or delete, and the choice
  can be undone.
- **Shared workspaces and the Mailbox**, as in tabcat server 1.x, now on hubcat server: share a workspace with other
  accounts on your server (**Share…** in its menu), as managers, editors or viewers. They answer the invite in their
  **Mailbox** (in the sidebar), and the workspace then changes for everyone at once, beside each person's own. Who's in
  it is shown in the board's heading; its owner changes roles, hands it on, lets people go or removes everyone; anyone
  else may leave. 1.x servers' shared workspaces and mail move over with the rest.
- **Signing out clears this browser**: when you sign out at the hub, the account's data leaves this browser (the board
  goes back to the starter one; the server still has it all). Changes not yet sent are kept for that account and sent
  when it signs in again, never to another account. What you make while signed out is this browser's own, and the
  next sign-in asks about it.
- **Shortcut keys shown in the menus**, and **D** deletes from a menu, as in 1.x.

**Changed**

- The look is the CSW Studio apps' own: tabcat's violet, the Archivo and Pretendard fonts, and the same buttons,
  menus, dialogs and motion as pdfcat, bibcat and the hub. The layout is 1.x's.
- **Motion** stays on even where the system asks for less, as in 1.x. **Settings ▸ Appearance ▸ Motion ▸ System** follows
  the system's *reduce motion* instead.
- **The extension does only what the browser has to**: tabs, windows, tab groups, the shortcuts, the menus and the
  popup. It holds no data, and it no longer connects to a server: the dashboard does, through the hub.
- **Your other browsers' tabs** are sent from a browser while a tabcat dashboard is open in it (in 1.x, the extension
  sent them). With the dashboard as a pinned tab, as it is by default, that's most of the time.
- **Permissions**: fewer, and no new warning on update. Kept: `tabs`, `tabGroups`, `contextMenus`, `storage`, and
  `scripting` with the optional access to sites, now only for a server's own site you allow (asked then, for that site
  alone). Gone: access to tabcat.ghyeok.com (the dashboard talks to the extension directly, with no script in the page),
  `favicon`, `alarms` and `unlimitedStorage`. The store's warnings are now only *Read your browsing history* and *View
  and manage your tab groups*.
- **Picking and dragging** work the same in every list (workspaces, categories, groups, links and folders). Groups,
  links and folders are clicked as in 1.x. Workspaces and categories: **Ctrl** (⌘)-click picks one more, **Shift**-click
  a range. Dragged, the things themselves are carried, see-through, the others making room where they'd go; **Esc**
  puts them back. **Alt**+arrows move what's picked by one.
- **Loading**: the tabcat logo in a turning circle while the dashboard opens and as you go to another page (the hub,
  your server's sign-in); pages fade in as they come.
- **Columns**: set with − and + beside the number (hold to step on, or ←/→ on the number).
- One version for the dashboard, the extension and the server plugin.
- Licence: AGPL-3.0-only, as the other CSW Studio apps.

**Removed**

- **tabcat server 1.x and its API**: replaced by [hubcat server](https://github.com/nda111/hubcat), one server for every
  CSW Studio app, with tabcat's plugin (`tabcat-server` 2.0: each browser's open tabs, and tabcat's data synced). Its
  accounts and data move over with `hubcat-server migrate --from tabcat ~/.tabcat`. The Docker image is hubcat's now.
- Connecting the extension to a server, and 1.x's windows for it (connect, allow: the extension's new allow window
  is for a server's own site), and **Linked addresses**.
- The explore page (finding servers on your network and tailnet): servers are connected at the hub.
- Six languages: 日本語, 简体中文, Deutsch, Español, Français and Português. tabcat is in English and 한국어.
- The accent colour picker: tabcat is violet.
- Checking for updates from About.
- Putting idle tabs to sleep by themselves after some minutes (putting tabs to sleep by hand stays).
- Sites' icons from the browser's own store (`favicon`): a link shows the icon its tab had, or else its site's
  `/favicon.ico`, loaded from the site by the dashboard.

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
