// What the dashboard (the web, where the data is) gives the extension to show without it: the board's outline for the popup's "Save to"
// list, and the few settings the extension acts on. Only a copy: lost, nothing is (the dashboard sends it again as it opens). No links.
export type Outline = { id: string; type: 'workspace' | 'category' | 'group' | 'folder'; name: string; symbol?: string; color?: string; kids?: Outline[] }
export type ViewSettings = {
  closeOnSave: boolean       // a tab saved from the popup, the menu or a shortcut is closed
  pinnedDashboard: boolean   // the dashboard as the window's first tab, pinned, following the window in front
  language: 'en' | 'ko'
  theme: 'system' | 'light' | 'dark'
  motion?: 'on' | 'system'   // the dashboard's Settings › Motion: the popup moves as the dashboard does
  defaultGroupId: string | null
}
export type View = { at: number; workspaces: Outline[]; settings: ViewSettings }

export const DEFAULT_SETTINGS: ViewSettings = { closeOnSave: true, pinnedDashboard: true, language: 'en', theme: 'system', defaultGroupId: null }
const KEY = 'tabcat:view'

export async function loadView(): Promise<View | null> {
  return ((await chrome.storage.local.get(KEY))[KEY] as View | undefined) ?? null
}
export async function saveView(view: View) {
  await chrome.storage.local.set({ [KEY]: view })
}
export async function settings(): Promise<ViewSettings> {
  return { ...DEFAULT_SETTINGS, ...(await loadView())?.settings }
}

/** A group or folder of the outline, where it is: its workspace, category and the groups and folders above it */
export type Place = { node: Outline; ws: Outline; cat: Outline; trail: Outline[] }
/** Every group and folder, in the board's order (a group, then its folders, nested) */
export function places(view: View | null): Place[] {
  const out: Place[] = []
  const walk = (n: Outline, at: Omit<Place, 'node'>) => {
    out.push({ node: n, ...at })
    for (const k of n.kids ?? []) if (k.type === 'folder') walk(k, { ...at, trail: [...at.trail, n] })
  }
  for (const ws of view?.workspaces ?? []) for (const cat of ws.kids ?? []) for (const g of cat.kids ?? []) if (g.type === 'group') walk(g, { ws, cat, trail: [] })
  return out
}
const holds = (view: View, id: string) => places(view).some((p) => p.node.id === id)

// The group or folder last saved to from the popup (1.x's settings.lastGroupId): this browser's, so kept here, not on the board.
// With no default group set, it's where saving goes (the popup's first pick, the menu, the shortcuts)
const LAST_GROUP = 'tabcat:lastGroupId'
export async function lastGroupId(): Promise<string | null> {
  return ((await chrome.storage.local.get(LAST_GROUP))[LAST_GROUP] as string | undefined) ?? null
}
export async function setLastGroupId(id: string | null) {
  await chrome.storage.local.set({ [LAST_GROUP]: id })
}
/** Where saving goes when nothing's chosen: the default group (set in the dashboard), else the last used, if each is still on the
 *  board as the outline has it (none: null, the dashboard's own default) */
export async function savingTo(view?: View | null): Promise<string | null> {
  view = view === undefined ? await loadView() : view
  const ids = [view?.settings.defaultGroupId, await lastGroupId()].filter((x): x is string => !!x)
  return (view ? ids.find((id) => holds(view!, id)) : ids[0]) ?? null
}
