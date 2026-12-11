This release connects tabcat with the other CSW Studio apps, pdfcat and bibcat, so they can find each other without an extension update.

If you installed tabcat from the [Chrome Web Store](https://chromewebstore.google.com/detail/tabcat/ojkddimicblompbmfelkfocpgmeflaib), it will update automatically once this version passes store review. Your data is kept.

## Update

1. Download `extension-v1.3.0.zip` below and unzip it.
2. Replace the contents of your `tabcat` folder with the unzipped files.
3. Open `chrome://extensions` and click **Reload** on tabcat.

Your data is kept. If you're updating a manually installed copy older than 1.2.0, export your data first (Settings → Data), as described in the [1.2.0 notes](https://github.com/nda111/tabcat/releases/tag/extension-v1.2.0).

## What's new

- **CSW Studio apps**: pdfcat and bibcat pages at ghyeok.com can now check whether tabcat is installed and what it can do. Nothing you keep in tabcat is shared with them.
- **Linked addresses**: an app running on your own server asks once to be linked (**Link this app with tabcat?**), and Chrome asks you to allow that site. You can manage these in the toolbar button's menu under **Server → Linked addresses**: link the site you're on, find apps through the servers you've linked or connected to, and ignore or unlink any of them.
- **A new logo**: a cat holding its cards, in your accent colour on the toolbar button, the dashboard and the server's pages.
- No new permissions are requested.

Dashboard updates are already live and also work with earlier versions: at an address another app used before (such as a server port that used to run bibcat), that app's leftover files no longer show up in the dashboard, including its icon in the tab. See the [changelog](https://github.com/nda111/tabcat/blob/main/CHANGELOG.md) for the full list.
