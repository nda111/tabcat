# Changelog

What changed in each release of tabcat server (tagged `server-v<version>`; the extension's: [../CHANGELOG.md](../CHANGELOG.md)). The full notes, with how to install, are on [GitHub Releases](https://github.com/nda111/tabcat/releases?q=server-v).

## 1.2.0

- The new logo on the server's pages (sign-in, account, admin and the rest), in the accent colour.
- **The CSW Studio family's apps** on one computer (tabcat, pdfcat, bibcat) find each other: the server writes itself
  into `~/.csw-studio/apps/` while it runs, and `/.well-known/csw-studio.json` lists those there, for their extensions.
  The tailnet's list (for the explore page) finds tabcat on other computers at `:10001` too, or where a family app
  there says it is.
- **The Tailscale HTTPS port** is a setting (`tailscale_port`, default 443): a computer with the family's apps serves
  tabcat at `:10001`. The admin page shows the address it's served at, whatever the port, and turns it off there.
- `public_url`: the address behind a proxy of your own, told to the family's apps.
- Each family app says it's running by writing the time into its file every minute, not only by its process id, so a
  server in Docker can join (with the folder and its address given: see DOCKER.md). In a container without them, it
  leaves the family out and works as ever.
- The server's pages take out a service worker another app left at the same address (a port that was bibcat's), which
  handed out that app's files.

## 1.1.0

- **Automatic backups**: every 24 hours by default, the last 14 kept (both set on the admin page), into `backups/`
  beside the database. The admin page lists them, makes one now, and downloads, deletes or
  restores any (a backup of how it was is made first; browsers take the restored data as they sync).
  Each is gzipped (`.db.gz`, a few times smaller). An automatic backup that would hold nothing new since the newest
  isn't made (14 copies of the same data would push the older days out); the newest says **No change since ·
  checked** when, so skipped is told from missed.
- The same browser no longer shows up twice in your other browsers' list after its data was lost (it came back under
  a new id on the same sign-in): the old entry is merged into it, name and place kept. Signing out that duplicate
  failed ("Couldn't sign out there").
- **Found on the network**: the dashboard's new explore page (tabcat.ghyeok.com/explore) lists the tabcat servers
  nearby. The server says itself as `tabcat.local` (mDNS; new dependency: zeroconf), answers `/api/hello` (that it's
  tabcat, its name and version) and lists the tailnet's other tabcat servers, to anyone or only the networks in the
  new `hello_from` setting.
- Not connected, the sign-in and setup pages say only to install tabcat when it isn't there; with it installed, they ask to use it on this server (Connect, or find other servers).
- Your other browsers' list: one unheard from for a week is left out (still signed in; back once heard from); one can be removed from it (`DELETE /api/sync/tabs/{device}`); one signed out is out of it everywhere at once.
- In the tailnet's list (for the explore page), the server gives its own tailnet address only if it listens there: on 127.0.0.1 alone (the default), only its HTTPS address when Tailscale serves it (it was listed at an address that refused).
- The pages' scripts are looked at again each time: after an update, a browser no longer runs the old ones it kept.
- A dashboard whose sign-in ended (it ran out, or was signed out elsewhere) goes to the sign-in page, which says so.

- Started with no console (pythonw, as from Windows' Task Scheduler), the server runs, writing what it says to
  `tabcat-server.log` in the data folder; it stopped before starting.

## 1.0.0

The first release of tabcat server: the tabcat dashboard at an address of your own, behind sign-in, with your tabs in step across browsers, shared workspaces, and accounts for everyone you invite.

- **Sync**: each account's groups, Recently deleted, look and settings (the default group, the text size) are kept the same in every browser signed in to it, live: a change made in one shows in the others at once. Changes made offline are kept and sent once the server is back. Which cards are open stays each browser's own.
- **Your other browsers' tabs**: the tabs open in your account's other browsers, in the order you put them, each one hidden or shown as you like.
- **Shared workspaces**: invite others to a workspace as a viewer, editor or manager; it stays in step for everyone in it. Invites, removals and leaving come as mail, in a Mailbox with a badge for what's unread.
- **Accounts**: the first visit makes the admin. Sign-up closed, by invitation or open. A name to go by beside the username, a profile photo, several accounts in one browser (up to 5) to switch between.
- **Security**: two-step sign-in (2FA) with recovery codes; the devices you're signed in on, any signed out of in two clicks; waits after wrong passwords; a security record of sign-ins and account changes, for you and for the admin (export as CSV).
- **Admin page**: users (roles, suspend, reset a password), security settings, the database file's place, Tailscale HTTPS, and a newer server release said and installed from there.
- **Pages of its own** in tabcat's look and your language, with error pages that say what went wrong.
- **Safe by default**: the server is set up only from its own computer; changes from other sites are refused; a page on this computer (localhost) links up with the extension only once you allow it, in a window of the extension's own.
