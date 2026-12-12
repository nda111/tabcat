// tabcat 1.x kept its data in the extension. 2.0 keeps it in the dashboard (the web): the first time it opens, it asks for 1.x's, once.
// Given as it is, and kept here (not deleted) a while after, to go back to if need be.
const KEYS = ['tabcat', 'tabcat:settings', 'tabcat:trash', 'tabcat:history', 'tabcat:sync', 'tabcat:device']
export async function legacy() {
  const got = await chrome.storage.local.get(KEYS)
  return Object.keys(got).length ? got : null
}
