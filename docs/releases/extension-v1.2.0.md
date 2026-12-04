This release includes picture symbols in the popup, a pinned dashboard that moves with the active window, a new Server menu on the toolbar button, and safer handling of data after a browser crash.

If you installed tabcat from the [Chrome Web Store](https://chromewebstore.google.com/detail/tabcat/ojkddimicblompbmfelkfocpgmeflaib), it will update automatically once this version passes store review. Your data is kept.

## Update

**If you installed tabcat manually, export your data first.** Starting with this version, a manually installed copy has a fixed extension ID, so that tabcat server pages can detect it. Chrome treats it as a new extension, so it can't see the data from your previous copy.

1. In the dashboard, open Settings → Data and click **Export data** and **Export settings**.
2. Download `extension-v1.2.0.zip` below and unzip it.
3. Replace the contents of your `tabcat` folder with the unzipped files.
4. Open `chrome://extensions` and click **Reload** on tabcat.
5. Open Settings → Data and use **Import data** and **Import settings** with the files from step 1.

If you use a tabcat server, you can skip the export: reconnect from the toolbar button's menu and your data will be restored from the server.

## What's new

- **Safer recovery after a crash**: if the browser's storage comes back empty after a crash, tabcat no longer replaces it with the starter data or syncs that to the server as a deletion. When connected to a server, it restores your synced data instead.
- **Pinned dashboard follows the active window**: when you switch to another browser window, the pinned dashboard moves there, and only one is kept open. To keep it as a regular tab instead, turn off **Keep the dashboard as a pinned tab** in Settings → Tabs.
- **Windows with only the dashboard close**: when you close or move the last other tab in a window, the window closes.
- **Server menu**: the toolbar button's menu now lets you connect, disconnect, or switch to the server whose page you're on, and open **Find servers** to look for servers nearby.
- **Connect from server pages**: a tabcat server's pages now ask **Use tabcat on this server?** when you're not connected, and the explore page can connect in one click.
- **Open tabcat** now opens your server's dashboard while you're connected to one. Links opened from the dashboard open in the same window as the dashboard.
- The popup's **Save to** list now shows picture symbols for groups and folders.
- Pages on this computer (localhost) are asked about only once. A tabcat server running locally is offered **Connect** instead of Allow, and you can revoke a page's access in Settings → Data.
- The connect and allow windows now open centered on the browser window and use your accent color from the start.

Dashboard updates are already live and also work with tabcat 1.1.0: symbols can now be emoji, letters, or pictures (uploaded, dropped, from an image URL, or a site's icon), with category tabs in the picker; a new explore page lists tabcat servers nearby; cards animate when moved; and emoji search works in your language. See the [changelog](https://github.com/nda111/tabcat/blob/main/CHANGELOG.md) for the full list.
