// What this browser shows (not data, not in step with others): the workspace and category open, the panels shown
import { useSyncExternalStore } from 'react'

export type Ui = { workspace: string | null; categories: Record<string, string>; sidebar: boolean; tabsPanel: boolean }
const KEY = 'tabcat:ui'
const fresh: Ui = { workspace: null, categories: {}, sidebar: true, tabsPanel: true }
let ui: Ui = { ...fresh, ...JSON.parse(localStorage.getItem(KEY) || '{}') }
const listeners = new Set<() => void>()

export const getUi = () => ui
export function setUi(patch: Partial<Ui>) {
  ui = { ...ui, ...patch }
  localStorage.setItem(KEY, JSON.stringify(ui))
  for (const l of listeners) l()
}
export const useUi = () => useSyncExternalStore((fn) => { listeners.add(fn); return () => listeners.delete(fn) }, getUi)

/** A category just made, opened; gone again (the making undone), the page is back on the one it was made from (`shownInstead`) */
export function openNew(workspace: string, category: string, from?: string) {
  if (from) madeFrom.set(category, from)
  setUi({ categories: { ...ui.categories, [workspace]: category } })
}
const madeFrom = new Map<string, string>()
export const shownInstead = (category: string | undefined) => (category ? madeFrom.get(category) : undefined)

/** A narrow screen (a phone): the board in one column, the sidebar a panel that slides in (08_v2_mobile.md) */
const narrowQuery = typeof matchMedia === 'function' ? matchMedia('(max-width: 767px)') : null
export const useNarrow = () => useSyncExternalStore(
  (fn) => { narrowQuery?.addEventListener('change', fn); return () => narrowQuery?.removeEventListener('change', fn) },
  () => !!narrowQuery?.matches,
)
