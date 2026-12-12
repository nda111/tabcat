// tabcat has no service worker (as 1.x's js/no-workers.js). An address another app used before (a port on this computer, in
// development) may still have that app's, which would hand these pages the other app's files from its cache: any there goes, with
// what it kept, and the page loads once more, from the server. (If tabcat ever has a worker of its own, keep it here.)
void (async () => {
  const workers = await navigator.serviceWorker?.getRegistrations() ?? []
  await Promise.all(workers.map((w) => w.unregister()))
  for (const name of await globalThis.caches?.keys() ?? []) await caches.delete(name) // (tabcat keeps nothing there)
  if (workers.length) location.reload()
})().catch(() => {})
