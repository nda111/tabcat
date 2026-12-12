// The browser's open tabs (the extension's getTabs), kept here and told to the open tabs panel as they change; and what's done to
// them that goes into the doc or the undo history: tabs saved into a group or folder (saveTabs), closed (closeTabs, closeWindow,
// closeDuplicates: an undo opens them again, history.ts). The rest is the extension's, asked straight.
import { useSyncExternalStore } from 'react'
import { toast } from 'sonner'
import * as ext from '../ext'
import { words } from '../i18n'
import { undoToast } from '../ui/undo'
import { allLinks } from '../ui/links'
import { ensureGroup, locate, makeLink, textSymbol, uid, type Doc, type Folder, type Group, type Kind } from './model'
import * as store from './store'
import type { TabInfo } from './store'

const w = words({
  savedOne: 'Saved a tab to {name}', savedMany: 'Saved {n} tabs to {name}', nothing: 'Nothing to save',
  closedOne: 'Closed a tab', closedMany: 'Closed {n} tabs', windowOne: 'Closed a window with {n} tab', windowMany: 'Closed a window with {n} tabs',
  dupesOne: 'Closed {n} duplicate tab', dupesMany: 'Closed {n} duplicate tabs', suspendedOne: 'Suspended {n} tab', suspendedMany: 'Suspended {n} tabs',
  wokenOne: 'Resumed {n} tab', wokenMany: 'Resumed {n} tabs',
}, {
  savedOne: '탭을 {name}에 저장했어요', savedMany: '탭 {n}개를 {name}에 저장했어요', nothing: '저장할 탭이 없어요',
  closedOne: '탭을 닫았어요', closedMany: '탭 {n}개를 닫았어요', windowOne: '창을 닫았어요 (탭 {n}개)', windowMany: '창을 닫았어요 (탭 {n}개)',
  dupesOne: '중복 탭 {n}개를 닫았어요', dupesMany: '중복 탭 {n}개를 닫았어요', suspendedOne: '탭 {n}개를 재웠어요', suspendedMany: '탭 {n}개를 재웠어요',
  wokenOne: '탭 {n}개를 깨웠어요', wokenMany: '탭 {n}개를 깨웠어요',
})
const many = (one: Parameters<typeof w>[0], other: Parameters<typeof w>[0], n: number, vars: Record<string, string | number> = {}) => w(n === 1 ? one : other, { n, ...vars })

/** An open tab, as getTabs tells it */
/** An open tab as the extension tells it (getTabs) */
export type Tab = { id: number; windowId: number; url: string; title: string; favIconUrl: string; active?: boolean; pinned?: boolean; groupId?: number; index?: number }
export type OpenTab = Tab & { active: boolean; pinned: boolean; discarded: boolean; audible: boolean; groupId: number; index: number; lastAccessed: number }
export type TabGroup = { id: number; title: string; color: string; collapsed: boolean }
export type Win = { id: number; focused: boolean; incognito: boolean; tabs: OpenTab[]; groups: TabGroup[] }
/** What's open: the dashboard's own window first */
export type Open = { currentWindowId: number | null; windows: Win[] }

let open: Open | null = null
const listeners = new Set<() => void>()
const tell = () => { for (const l of listeners) l() }
let seq = 0
let watching = false

function ordered(o: Open): Open {
  return { ...o, windows: [...o.windows].sort((a, b) => Number(b.id === o.currentWindowId) - Number(a.id === o.currentWindowId)) }
}
/** What's open, asked again (a newer ask outdates an older one's answer) */
export async function refresh() {
  if (!ext.can('tabs')) return
  const n = ++seq
  const got = await ext.ask<Open>('getTabs').catch(() => null)
  if (!got || n !== seq) return
  open = ordered(got)
  tell()
}
function watch() {
  if (watching) return
  watching = true
  ext.on('tabs', () => void refresh())
  void refresh()
}
/** What's open (null: not known yet), kept up to date */
export const useOpenTabs = () => useSyncExternalStore((fn) => { watch(); listeners.add(fn); return () => { listeners.delete(fn) } }, () => open)
export const openTabs = () => open

/** Shown as done before the browser has done it (an answer on its way outdated): tabs gone */
export function forget(ids: number[]) {
  if (!open) return
  seq++
  const gone = new Set(ids)
  open = { ...open, windows: open.windows.map((x) => ({ ...x, tabs: x.tabs.filter((t) => !gone.has(t.id)) })) }
  tell()
}
/** ...tabs moved, before `beforeId` in window `windowId` (null: at its end) */
export function place(ids: number[], windowId: number, beforeId: number | null) {
  if (!open) return
  seq++
  const moving = open.windows.flatMap((x) => x.tabs).filter((t) => ids.includes(t.id)).sort((a, b) => ids.indexOf(a.id) - ids.indexOf(b.id)).map((t) => ({ ...t, windowId }))
  open = { ...open, windows: open.windows.map((x) => {
    const rest = x.tabs.filter((t) => !ids.includes(t.id))
    if (x.id !== windowId) return { ...x, tabs: rest }
    const at = beforeId == null ? rest.length : Math.max(0, rest.findIndex((t) => t.id === beforeId))
    return { ...x, tabs: [...rest.slice(0, at), ...moving, ...rest.slice(at)] }
  }) }
  tell()
}

/* ---------- into the doc ---------- */

/** A tab worth saving: a page (not a blank one) */
export const saveable = (t: Tab) => !!t.url && !t.url.startsWith('about:blank')
const isHolder = (d: Doc, id: string | null | undefined) => { const r = id ? locate(d, id) : null; return !!r && (r.node.type === 'group' || r.node.type === 'folder') }

/** Tabs saved as links into a group or folder (`parentId`; gone: the default group) at `index` (none: the end); closed too when the
 *  settings say so (closeOnSave): one undo step, which opens them again. A toast says so, with Undo */
export async function saveTabs(tabs: Tab[], parentId: string, index?: number): Promise<void> {
  const list = tabs.filter(saveable)
  if (!list.length) { toast(w('nothing')); return }
  let closed: TabInfo[] | undefined
  if (store.current().look.closeOnSave && ext.can('closeTabs')) {
    const ids = list.map((t) => t.id)
    forget(ids)
    closed = await ext.ask<TabInfo[]>('closeTabs', { tabIds: ids }).catch(() => undefined)
  }
  const entry = uid()
  const name = await store.change((d) => {
    const id = isHolder(d, parentId) ? parentId : ensureGroup(d, d.look.defaultGroupId, { allowFolder: true })
    const parent = locate(d, id)!.node as Group | Folder
    if (parent.type === 'group' && !parent.items.length) parent.collapsed = false
    const links = list.map((t) => makeLink({ url: t.url, name: t.title || t.url, icon: /^https?:/.test(t.favIconUrl || '') ? t.favIconUrl : '' }))
    parent.items.splice(index == null || index < 0 || index > parent.items.length ? parent.items.length : index, 0, ...links)
    return parent.name
  }, { by: 'user', label: 'save', entry, ...(closed?.length ? { closed } : {}) })
  undoToast(many('savedOne', 'savedMany', list.length, { name: `“${name}”` }), entry)
}

/** Where tabs go when no place is given: the default group, else the first group of the category shown, else the first there is */
export function saveTarget(d: Doc, shown?: { workspace: string | null; categories: Record<string, string> }): { id: string | null; name: string } {
  const named = (id: string) => ({ id, name: (locate(d, id)!.node as Group).name })
  if (isHolder(d, d.look.defaultGroupId)) return named(d.look.defaultGroupId!)
  const ws = d.workspaces.find((x) => x.id === shown?.workspace) ?? d.workspaces[0]
  const cat = ws?.categories.find((c) => c.id === shown?.categories[ws.id]) ?? ws?.categories[0]
  const g = cat?.groups[0] ?? d.workspaces.flatMap((x) => x.categories.flatMap((c) => c.groups))[0]
  return g ? named(g.id) : { id: null, name: '' }
}

/** Tabs closed that an undo opens again (`closed`, as the extension gave them back) */
async function closedStep(closed: TabInfo[] | null | undefined, message: (n: number) => string) {
  if (!closed?.length) return
  const entry = uid()
  await store.change(() => {}, { by: 'user', label: 'close-tabs', entry, closed })
  undoToast(message(closed.length), entry)
}
/** Tabs closed from the panel */
export async function closeTabs(ids: number[]) {
  if (!ids.length) return
  forget(ids)
  await closedStep(await ext.ask<TabInfo[]>('closeTabs', { tabIds: ids }).catch(() => null), (n) => many('closedOne', 'closedMany', n))
}
/** A whole window closed (the dashboard's own: the dashboard goes with it, nothing to undo here) */
export async function closeWindow(windowId: number, own: boolean) {
  const closed = await ext.ask<TabInfo[]>('closeWindow', { windowId }).catch(() => null)
  if (own) return
  await closedStep(closed, (n) => many('windowOne', 'windowMany', n))
}
/** Tabs whose address (but its #part) another tab has: closed, each address's active one kept */
export async function closeDuplicates() {
  await closedStep(await ext.ask<TabInfo[]>('closeDuplicates').catch(() => null), (n) => many('dupesOne', 'dupesMany', n))
}
/** Tabs unloaded: those of `windowId` (none: every window's) that can be, or these `ids` */
export async function suspend(what: { windowId?: number; ids?: number[] }) {
  const n = what.ids ? await ext.ask<number>('discardTabs', { tabIds: what.ids }).catch(() => null) : await ext.ask<number>('suspendTabs', what.windowId != null ? { windowId: what.windowId } : {}).catch(() => null)
  if (n != null) toast(many('suspendedOne', 'suspendedMany', n))
}
export async function wake(ids: number[]) {
  const n = await ext.ask<number>('wakeTabs', { tabIds: ids }).catch(() => null)
  if (n) toast(many('wokenOne', 'wokenMany', n))
}
export const activate = (tabId: number) => void ext.ask('activateTab', { tabId }).catch(() => {})
export const toNewWindow = (tabIds: number[]) => void ext.ask('moveToNewWindow', { tabIds }).catch(() => {})
/** Tabs moved to window `windowId`, before the tab `before` (null: its end): shown there at once */
export async function moveTabs(ids: number[], windowId: number, before: OpenTab | null) {
  place(ids, windowId, before?.id ?? null)
  await ext.ask('moveTabs', { tabIds: ids, windowId, index: before ? before.index : -1 }).catch(() => {})
  void refresh()
}

/** A tab group's look for a group or folder: an emoji symbol first, then its name; its group's colour (a folder's: the group it's in) */
export function tabGroupLook(d: Doc, id: string): { title: string; color: string } | null {
  const r = locate(d, id)
  if (!r || (r.node.type !== 'group' && r.node.type !== 'folder')) return null
  const n = r.node
  const group = n.type === 'group' ? n : r.ancestors.find((a): a is Group => a.type === 'group')
  const sym = textSymbol(n.symbol)
  return { title: sym ? `${sym} ${n.name}` : n.name, color: group?.color ?? '' }
}
/** Board things dragged onto the panel, opened there: in window `windowId` before the tab `before` (null: at its end). Links as
 *  they are; a group or folder in a tab group of its own like it (the groupTabs setting on) */
export async function openHere(type: Kind, ids: string[], windowId: number, before: OpenTab | null) {
  const d = store.current()
  const sets: { urls: string[]; id?: string; title?: string; color?: string }[] = []
  const loose: string[] = []
  for (const id of ids) {
    const n = locate(d, id)?.node
    if (!n) continue
    if (n.type === 'link') loose.push(n.url)
    else if (n.type === 'group' || n.type === 'folder') {
      const urls = allLinks(n.items).map((l) => l.url)
      if (!urls.length) continue
      const look = d.look.groupTabs ? tabGroupLook(d, id) : null
      sets.push(look ? { urls, id, ...look } : { urls })
    }
  }
  if (loose.length) sets.unshift({ urls: loose })
  if (!sets.length || type === 'workspace' || type === 'category') return
  await ext.ask('openUrls', { sets, windowId, active: false, ...(before ? { index: before.index } : {}) }).catch(() => {})
  void refresh()
}
