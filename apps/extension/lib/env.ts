// Where the dashboard is. By default tabcat.ghyeok.com; a test, development or hand build, the address it's given (WXT_DASHBOARD_URL:
// a page on localhost, say). A server's own site the person allowed for tabcat (see sites.ts) takes its place: kept in
// chrome.storage.local (DASHBOARD_KEY), read as the worker starts and followed as it changes, so the toolbar, the shortcut, the
// dashboard coming to you and saving all go to that one. Taken back, the default again.
//
// The values are live: read them through dashboardUrl() / dashboardOrigin() / isDashboard(), after `dashboardKnown` (the worker may
// have just woken for an event: what's kept is read in a moment).
const given = import.meta.env.WXT_DASHBOARD_URL as string | undefined
/** The dashboard this build opens unless a site is allowed: tabcat.ghyeok.com (or the address a test build was given) */
export const DEFAULT_DASHBOARD = new URL(given || 'https://tabcat.ghyeok.com/').href
export const DEFAULT_ORIGIN = new URL(DEFAULT_DASHBOARD).origin
/** (chrome.storage.local) the dashboard's address at a server's own site, the person allowed; none: the default */
export const DASHBOARD_KEY = 'tabcat:dashboard'

let current = DEFAULT_DASHBOARD
const asWas = (x: unknown) => {
  try { const u = new URL(String(x)); return /^https?:$/.test(u.protocol) ? u.origin + '/' : DEFAULT_DASHBOARD } catch { return DEFAULT_DASHBOARD }
}
/** What's kept, read (once at the start, then followed) */
export const dashboardKnown: Promise<void> = (async () => {
  try {
    const got = (await chrome.storage.local.get(DASHBOARD_KEY))[DASHBOARD_KEY]
    current = got ? asWas(got) : DEFAULT_DASHBOARD
    chrome.storage.onChanged.addListener((ch, area) => {
      if (area === 'local' && DASHBOARD_KEY in ch) current = ch[DASHBOARD_KEY]!.newValue ? asWas(ch[DASHBOARD_KEY]!.newValue) : DEFAULT_DASHBOARD
    })
  } catch { /* (not an extension's page: the default) */ }
})()

/** The dashboard's address now */
export const dashboardUrl = () => current
export const dashboardOrigin = () => new URL(current).origin
/** Another site as the dashboard (a server's own site, allowed for tabcat); null: the default again */
export async function setDashboard(origin: string | null) {
  current = origin ? asWas(origin) : DEFAULT_DASHBOARD
  if (origin) await chrome.storage.local.set({ [DASHBOARD_KEY]: current })
  else await chrome.storage.local.remove(DASHBOARD_KEY)
}

/** The dashboard page itself (not the pages beside it, such as privacy.html) */
export const isDashboard = (url = '') => {
  const base = current.replace(/[^/]*$/, '')
  return !!url && url.startsWith(base) && /^(index\.html)?([?#]|$)/.test(url.slice(base.length))
}
/** A browser's new tab page, or a blank one */
export const isNewTab = (url = '') => /^($|about:(blank|newtab)$|[a-z-]+:\/\/(newtab|new-tab-page)\b)/.test(url)
export const urlOf = (t: chrome.tabs.Tab) => t.url || t.pendingUrl || ''
export const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms))
