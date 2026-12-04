This release includes automatic backups, discovery on your local network and tailnet, and a number of fixes.

It works with tabcat extension 1.1.0 or later. Connecting from the server's own pages requires extension 1.2.0.

## Update

Update from the admin page, which shows when a new release is available, or run:

```
pip install -U https://github.com/nda111/tabcat/releases/download/server-v1.1.0/tabcat_server-1.1.0-py3-none-any.whl
```

Then restart the server. The database format hasn't changed. With Docker, run `docker pull nda111/tabcat-server`.

## What's new

- **Automatic backups**: by default, a backup is made every 24 hours and the last 14 are kept; both can be changed on the admin page. Backups are gzipped and saved in `backups/` next to the database. From the admin page you can list them, make one now, and download, delete, or restore any of them (the current data is backed up before a restore). If nothing has changed since the last backup, a new one is skipped and the list shows when it was last checked.
- **Network discovery**: the dashboard's new explore page (tabcat.ghyeok.com/explore) lists tabcat servers nearby. The server announces itself as `tabcat.local` via mDNS (new dependency: zeroconf), responds to `/api/hello`, and lists other tabcat servers on the tailnet. The new `hello_from` setting limits which networks it responds to.
- When not connected, the sign-in and setup pages ask you to install tabcat only if it isn't installed; otherwise they offer to use it with this server.
- Other browsers list: browsers inactive for a week are hidden (they stay signed in), any browser can be removed, and signed-out browsers disappear from every device right away. A browser that lost its data no longer appears twice.
- When a dashboard's session expires, it redirects to the sign-in page with a message.
- After an update, browsers load the new page scripts instead of cached ones.
- The tailnet list includes the server's tailnet address only if the server listens on it.
- The server now runs without a console (for example with pythonw from Windows Task Scheduler) and writes its output to `tabcat-server.log` in the data folder.
