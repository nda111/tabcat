// Tab groups opened from a group or folder keep following its name, symbol and colour (the dashboard says what each should look like:
// its `look`). Which tab group is which group or folder: kept for the browser's session (tab group ids don't outlive it). A tab group
// restored with a new id (a window reopened, the browser started again) is linked again when exactly one group or folder looks as it does.
import { tabGroupColor, type Color } from './tabs'

export type Look = { title: string; color: Color }
const MAP = 'tabcat:tabGroups'      // (session) tab group id -> node id
const LOOKS = 'tabcat:tabGroupLooks' // (local) node id -> its look, as the dashboard last said; for linking again
const map = async () => ((await chrome.storage.session.get(MAP))[MAP] as Record<string, string> | undefined) ?? {}
const looks = async () => ((await chrome.storage.local.get(LOOKS))[LOOKS] as Record<string, Look> | undefined) ?? {}

export const lookOf = (title: string, color?: string): Look => ({ title, color: tabGroupColor(color) })

/** Tab groups made for a group or folder (by openUrls): remembered, to follow it */
export async function remember(made: Record<string, number>, given: Record<string, Look>) {
  const m = await map(), l = await looks()
  for (const [nodeId, g] of Object.entries(made)) { m[g] = nodeId; if (given[nodeId]) l[nodeId] = given[nodeId] }
  await chrome.storage.session.set({ [MAP]: m })
  await chrome.storage.local.set({ [LOOKS]: l })
}

/** How each group and folder looks now (all of them that have a tab group, or might: the dashboard sends them as they change). `saved`
 *  false: an edit not saved yet (shown on its tab groups, not kept) */
export async function follow(now: Record<string, Look | null>, saved = true) {
  const m = await map(), l = await looks()
  let gone = false
  for (const [id, nodeId] of Object.entries(m)) {
    if (!(nodeId in now)) continue
    const look = now[nodeId]
    if (!look) continue // (deleted: its tab group's left as it is)
    try {
      const g = await chrome.tabGroups.get(+id)
      if (g.title !== look.title || g.color !== look.color) await chrome.tabGroups.update(+id, { title: look.title, color: look.color as chrome.tabGroups.Color })
    } catch { delete m[id]; gone = true }
  }
  if (saved) {
    for (const [nodeId, look] of Object.entries(now)) { if (look) l[nodeId] = look; else delete l[nodeId] }
    await chrome.storage.local.set({ [LOOKS]: l })
  }
  if (gone) await chrome.storage.session.set({ [MAP]: m })
}

async function relink(g: chrome.tabGroups.TabGroup) {
  if (!g.title || (await map())[g.id] != null) return
  const hits = Object.entries(await looks()).filter(([, l]) => l.title === g.title && l.color === g.color).map(([id]) => id)
  if (hits.length !== 1) return // (none, or can't tell which)
  const m = await map()
  m[g.id] = hits[0]!
  await chrome.storage.session.set({ [MAP]: m })
}

export function watchTabGroups() {
  chrome.tabGroups.onCreated.addListener((g) => void relink(g))
  chrome.tabGroups.onUpdated.addListener((g) => void relink(g))
  chrome.tabGroups.onRemoved.addListener(async (g) => {
    const m = await map()
    if (!(g.id in m)) return
    delete m[g.id]
    await chrome.storage.session.set({ [MAP]: m })
  })
  const all = async () => { for (const g of await chrome.tabGroups.query({})) await relink(g) }
  chrome.runtime.onStartup.addListener(all)
}
