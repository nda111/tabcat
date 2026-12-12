// A server's own site (its own domain: corecat's 18_own_site.md): the person allows it for tabcat from the extension's allow page
// (the dashboard there opens it), and from then on that site's pages get the connection script (entrypoints/tabcat-bridge.content.ts),
// and that site is the extension's dashboard (env.ts): the toolbar, the shortcut and saving go there. Taken back (the popup, or the
// browser's own site settings), the script and the permission go, and the dashboard is the one before (another site still allowed,
// the last one; else tabcat.ghyeok.com).
import { allowedSites, allowSite, disallowSite, SITES_KEY, sitePattern } from '@corecat/extension/sites'
import { dashboardKnown, dashboardOrigin, DEFAULT_ORIGIN, setDashboard } from './env'

/** The connection script, as WXT builds entrypoints/tabcat-bridge.content.ts */
export const BRIDGE_SCRIPT = 'content-scripts/tabcat-bridge.js'

export { allowedSites }

/** Allow a site (call it straight from a click: the browser asks the person), and make it the dashboard. False: not allowed. */
export async function allowHere(site: string): Promise<boolean> {
  const ok = await allowSite(site, { script: BRIDGE_SCRIPT }) // (first: the browser's prompt needs the click's moment)
  if (ok) await setDashboard(site)
  return ok
}

/** Take a site back: its pages no longer reach the extension; the dashboard, if it was that one, goes back */
export async function takeBack(site: string) {
  await disallowSite(site)
  await settle()
}

/** The dashboard a site that's still allowed (or the default) */
async function settle() {
  await dashboardKnown
  const now = dashboardOrigin()
  if (now === DEFAULT_ORIGIN) return
  const sites = await allowedSites()
  if (!sites.includes(now)) await setDashboard(sites.at(-1) ?? null)
}

/** (the worker) following what's allowed: taken back from the popup, or the site's access removed in the browser's own settings */
export function watchSites() {
  chrome.storage.onChanged.addListener((ch, area) => { if (area === 'local' && SITES_KEY in ch) void settle() })
  chrome.permissions.onRemoved.addListener(async ({ origins = [] }) => {
    for (const site of await allowedSites()) if (origins.includes(sitePattern(site))) await disallowSite(site)
    await settle()
  })
}
