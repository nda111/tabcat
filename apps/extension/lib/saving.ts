// Saving tabs from the popup, the menu or a shortcut: into the outbox (the dashboard puts them on the board: see outbox.ts), closed
// after if the setting says so (a window that would be left empty gets the dashboard first). The last one can be undone from the popup.
import { dashboardKnown, dashboardUrl } from './env'
import * as O from './outbox'
import { close, isSaveable, reopen, saved, type TabInfo } from './tabs'
import { settings } from './view'

const LAST = 'tabcat:lastSave' // (session) { id, closed }: the popup's undo
type Last = { id: string; closed: TabInfo[] }

export async function save(tabs: chrome.tabs.Tab[], { to = null, newGroup = false, closeAfter }: { to?: string | null; newGroup?: boolean; closeAfter?: boolean } = {}) {
  await dashboardKnown
  const keep = tabs.filter(isSaveable)
  if (!keep.length) return null
  const item = await O.add({ to, ...(newGroup && { newGroup }), tabs: keep.map(saved) })
  let closed: TabInfo[] = []
  if (closeAfter ?? (await settings()).closeOnSave) {
    const ids = new Set(keep.map((t) => t.id!))
    for (const w of new Set(keep.map((t) => t.windowId))) {
      const left = (await chrome.tabs.query({ windowId: w })).filter((t) => !ids.has(t.id!))
      if (!left.length) await chrome.tabs.create({ windowId: w, url: dashboardUrl(), active: true }) // (not left empty, so not closed)
    }
    closed = await close([...ids])
  }
  await chrome.storage.session.set({ [LAST]: { id: item.id, closed } satisfies Last })
  return { id: item.id, n: keep.length }
}

export async function saveWindow(windowId: number, opts: { to?: string | null; closeAfter?: boolean } = {}) {
  const tabs = (await chrome.tabs.query({ windowId })).filter((t) => !t.pinned)
  return save(tabs, { ...opts, newGroup: !opts.to })
}

export const lastSave = async () => ((await chrome.storage.session.get(LAST))[LAST] as Last | undefined) ?? null
/** The last save undone: out of the outbox (or the dashboard told to undo it), its tabs open again */
export async function undoLast() {
  const last = await lastSave()
  if (!last) return false
  await O.undo(last.id)
  if (last.closed.length) await reopen(last.closed)
  await chrome.storage.session.remove(LAST)
  return true
}
