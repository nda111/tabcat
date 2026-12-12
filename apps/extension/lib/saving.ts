// Saving tabs from the popup, the menu or a shortcut: into the outbox (the dashboard puts them on the board: see outbox.ts), closed
// after if the setting says so (a window that would be left empty gets the dashboard first). The last one can be undone from the popup.
import { dashboardKnown, dashboardUrl } from './env'
import * as O from './outbox'
import { close, isSaveable, reopen, saved, type TabInfo } from './tabs'
import { savingTo, settings } from './view'

const LAST = 'tabcat:lastSave' // (session) { id, closed }: the popup's undo
type Last = { id: string; closed: TabInfo[] }

/** `to`: a group or folder; none, the default group, else the last used (savingTo). `newGroup`: a new group of their own, in `to`'s
 *  category. `title`: the first tab's name, as the popup has it */
export async function save(tabs: chrome.tabs.Tab[], { to, newGroup = false, closeAfter, title }: { to?: string | null; newGroup?: boolean; closeAfter?: boolean; title?: string } = {}) {
  await dashboardKnown
  const keep = tabs.filter(isSaveable)
  if (!keep.length) return null
  const list = keep.map(saved)
  if (title?.trim() && list[0]) list[0].title = title.trim()
  const item = await O.add({ to: to || (await savingTo()), ...(newGroup && { newGroup }), tabs: list })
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

/** A window's tabs (not its pinned ones) as a new group, "Saved <date>", as 1.x: in the category of `to` (none: of the default group,
 *  else the last used) */
export async function saveWindow(windowId: number, opts: { to?: string | null; closeAfter?: boolean } = {}) {
  const tabs = (await chrome.tabs.query({ windowId })).filter((t) => !t.pinned)
  return save(tabs, { ...opts, newGroup: true })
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
