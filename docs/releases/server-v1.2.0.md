This release lets tabcat server work alongside the other CSW Studio servers, pdfcat and bibcat, on the same computer, and makes the Tailscale HTTPS port configurable.

It works with tabcat extension 1.1.0 or later. Finding other apps through the server requires extension 1.3.0.

## Update

Update from the admin page, which shows when a new release is available, or run:

```
pip install -U https://github.com/nda111/tabcat/releases/download/server-v1.2.0/tabcat_server-1.2.0-py3-none-any.whl
```

Then restart the server. The database format hasn't changed. With Docker, run `docker pull nda111/tabcat-server`.

## What's new

- **CSW Studio apps on the same computer**: while it runs, the server registers itself in `~/.csw-studio/apps/`, and `/.well-known/csw-studio.json` lists the apps registered there, so the extensions can find each other through any one server. Each app refreshes its entry every minute; one that stops refreshing is dropped after three minutes.
- **Tailscale HTTPS port setting**: the new `tailscale_port` setting (default 443) chooses the port the admin page serves the server on. On a computer that also runs pdfcat and bibcat, use 10001. The admin page shows the address the server is actually served at, whatever the port.
- **`public_url` setting**: the address the server is reached at behind your own proxy, told to the other apps.
- **Docker**: by default, a server in a container doesn't register with the other apps, and everything else works as before. To register it, see [DOCKER.md](https://github.com/nda111/tabcat/blob/main/server/DOCKER.md#the-csw-studio-familys-apps).
- The tailnet list on the explore page also finds tabcat servers at port 10001, or wherever another CSW Studio app on that computer says tabcat is.
- The server's pages remove a service worker that another app left at the same address, which could serve that app's files instead of tabcat's.
- The server's pages show the new logo, in the accent colour.
