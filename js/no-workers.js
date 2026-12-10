// tabcat has no service worker. An address another app used before (a server's port that was bibcat's, say) may still
// have that app's, which hands this page the other app's files from its cache (its icon, and tabcat's own files kept
// as they were): any there goes, with what it kept, and the page loads once more, from the server. (A file of its own,
// named anew: one the worker had kept already would never be asked for.)
(async () => {
  const workers = await navigator.serviceWorker?.getRegistrations() || [];
  await Promise.all(workers.map((w) => w.unregister()));
  for (const name of await globalThis.caches?.keys() || []) await caches.delete(name); // (tabcat keeps nothing there)
  if (workers.length) location.reload();
})().catch(() => {});
