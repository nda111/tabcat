// tabcat 1.x kept its data in the extension (chrome.storage.local: 'tabcat', 'tabcat:trash', 'tabcat:settings'). 2.0 keeps it here. The
// first time the dashboard opens with the extension there, it takes 1.x's, once (the extension keeps its copy: legacy.ts there). Also
// while the doc here is still the starter one, untouched (opened first without the extension, say): 1.x's then takes its place.
import * as ext from '../ext'
import * as idb from './idb'
import { counts, lookOf, normalizeWorkspaces, type Doc, type TrashEntry } from './model'

const DONE = 'legacy'
export type Taken = { at: number; counts: ReturnType<typeof counts>; trash: number }

export async function takeLegacy(): Promise<Doc | null> {
  if (!ext.can('legacy') || await idb.get(DONE)) return null
  const old = await ext.ask<Record<string, unknown> | null>('legacy').catch(() => null)
  const state = old?.tabcat as { workspaces?: unknown } | undefined
  const workspaces = normalizeWorkspaces(state)
  if (!workspaces.length) return null
  const trash = Array.isArray(old?.['tabcat:trash']) ? old!['tabcat:trash'] as TrashEntry[] : []
  const doc: Doc = { workspaces, trash, look: lookOf(old?.['tabcat:settings']) }
  // (this browser's own: whether the dashboard is pinned)
  const s = old?.['tabcat:settings'] as { pinnedDashboard?: boolean } | undefined
  if (s && typeof s.pinnedDashboard === 'boolean') localStorage.setItem('tabcat:local', JSON.stringify({ pinnedDashboard: s.pinnedDashboard }))
  await idb.set(DONE, { at: Date.now(), counts: counts(workspaces), trash: trash.length } satisfies Taken)
  return doc
}
export const taken = () => idb.get<Taken>(DONE)
