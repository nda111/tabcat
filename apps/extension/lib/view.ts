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
