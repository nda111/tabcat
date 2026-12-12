// Tabs and windows: what's open (for the dashboard to show), and what the dashboard asks done with them. Nothing here decides anything
// about the board: the dashboard does.
import { isDashboard, isNewTab, sleep, urlOf } from './env'

/** Tabs the extension itself closes or moves away (for a moment): a window left holding the dashboard alone by that stays open */
export const byTabcat = new Set<number>()
export function ours(ids: number[]) {
  for (const id of ids) byTabcat.add(id)
  setTimeout(() => { for (const id of ids) byTabcat.delete(id) }, 5000)
  return ids
}

export type Color = `${chrome.tabGroups.Color}`
// tabcat's group colours are Chrome's tab group colours (older names mapped; the plain card: grey)
const COLORS: Record<string, Color> = {
  red: 'red', orange: 'orange', yellow: 'yellow', green: 'green', cyan: 'cyan', blue: 'blue', purple: 'purple', pink: 'pink',
  lime: 'green', teal: 'cyan', sky: 'blue',
}
export const tabGroupColor = (c?: string): Color => COLORS[c ?? ''] ?? 'grey'

export const isSaveable = (t: chrome.tabs.Tab) => { const u = urlOf(t); return !!u && !isDashboard(u) && !u.startsWith('about:blank') && !u.startsWith(chrome.runtime.getURL('')) }
export const saved = (t: chrome.tabs.Tab) => ({ url: urlOf(t), title: t.title || urlOf(t), icon: /^https?:/.test(t.favIconUrl || '') ? t.favIconUrl! : '' })

export type TabInfo = { id: number; url: string; windowId: number; index: number; pinned: boolean; groupId: number; group?: { title: string; color: Color } }
/** Tabs as they were, to open them again where they were (see reopen): with their tab group's look, to make it again if it's gone */
export async function infos(tabs: chrome.tabs.Tab[]): Promise<TabInfo[]> {
  const looks = new Map<number, { title: string; color: Color }>()
  for (const id of new Set(tabs.map((t) => t.groupId ?? -1).filter((g) => g > -1))) {
    const g = await chrome.tabGroups.get(id).catch(() => null)
    if (g) looks.set(id, { title: g.title || '', color: g.color as Color })
  }
  return tabs.map((t) => ({ id: t.id!, url: urlOf(t), windowId: t.windowId, index: t.index, pinned: t.pinned, groupId: t.groupId ?? -1, ...(looks.has(t.groupId) && { group: looks.get(t.groupId) }) }))
}

/** What's open in the browser's windows (not the dashboard itself), each window with its tab groups */
export async function getTabs(sender?: chrome.tabs.Tab) {
  const windows = await chrome.windows.getAll({ populate: true, windowTypes: ['normal'] })
  const groups = await chrome.tabGroups.query({}).catch(() => [] as chrome.tabGroups.TabGroup[])
  return {
    currentWindowId: sender?.windowId ?? null,
    windows: windows.map((w) => ({
      id: w.id!, focused: w.focused, incognito: w.incognito,
      tabs: (w.tabs ?? []).filter((t) => t.id !== sender?.id && !isDashboard(urlOf(t))).map((t) => ({
        id: t.id!, windowId: t.windowId, url: urlOf(t), title: t.title || '', favIconUrl: t.favIconUrl || '', active: t.active, pinned: t.pinned,
        discarded: t.discarded, audible: !!t.audible, groupId: t.groupId ?? -1, index: t.index, lastAccessed: t.lastAccessed ?? 0,
      })),
      groups: groups.filter((g) => g.windowId === w.id).map(({ id, title, color, collapsed }) => ({ id, title: title || '', color, collapsed })),
    })),
  }
}

const existing = async (ids: number[]) => (await Promise.all(ids.map((id) => chrome.tabs.get(id).catch(() => null)))).filter((t): t is chrome.tabs.Tab => !!t)

/** Tabs, in the order given, to `index` of window `windowId` (before the tab now there; -1: the end), as the dashboard shows them
 *  dropped: landing between two tabs of a tab group, they join it; outside, they leave theirs */
export async function moveTabs({ tabIds, windowId, index }: { tabIds: number[]; windowId: number; index: number }) {
  const ids = (await existing(tabIds)).map((t) => t.id!)
  if (!ids.length) return false
  const anchorId = index < 0 ? null : (await chrome.tabs.query({ windowId })).find((t) => t.index >= index && !ids.includes(t.id!))?.id
  for (const id of ids) {
    const anchor = anchorId != null ? await chrome.tabs.get(anchorId).catch(() => null) : null
    const tab = await chrome.tabs.get(id)
    const at = !anchor ? -1 : tab.windowId === windowId && tab.index < anchor.index ? anchor.index - 1 : anchor.index
    await chrome.tabs.move(id, { windowId, index: at })
  }
  const all = await chrome.tabs.query({ windowId })
  const pos = all.findIndex((t) => t.id === ids[0])
  const before = all[pos - 1], after = all[pos + ids.length]
  const group = before && after && before.groupId !== -1 && before.groupId === after.groupId ? before.groupId : -1
  if (group !== -1) await chrome.tabs.group({ tabIds: ids as [number, ...number[]], groupId: group }).catch(() => {})
  else {
    const grouped = ids.filter((id) => (all.find((t) => t.id === id)?.groupId ?? -1) !== -1)
    if (grouped.length) await chrome.tabs.ungroup(grouped as [number, ...number[]]).catch(() => {})
  }
  return true
}

export type OpenSet = { urls: string[]; id?: string; title?: string; color?: string }
const openable = (u: string) => /^(https?|ftp|file|chrome|edge|brave|about):/i.test(u)
/** Open these: in a new window, or beside the dashboard (its window, or the browser window last used: an installed app's has no tab
 *  strip), at `index`; each set with a `title` in a tab group of its own. Returns the tab groups made, by the set's id */
export async function openUrls(
  { sets, newWindow, windowId, active, index }: { sets: OpenSet[]; newWindow?: boolean; windowId?: number; active?: boolean; index?: number },
  sender?: chrome.tabs.Tab,
) {
  const clean = sets.map((s) => ({ ...s, urls: (s.urls || []).filter(openable) })).filter((s) => s.urls.length)
  const all = clean.flatMap((s) => s.urls)
  if (!all.length) return { opened: 0, groups: {} as Record<string, number> }
  let ids: number[] = []
  if (newWindow) ids = ((await chrome.windows.create({ url: all, focused: true }))?.tabs ?? []).map((t) => t.id!)
  else {
    const own = sender && (await chrome.windows.get(sender.windowId).catch(() => null))?.type === 'normal'
    const target = windowId ?? (own ? sender!.windowId : (await chrome.windows.getLastFocused({ windowTypes: ['normal'] }).catch(() => null))?.id)
    for (let i = 0; i < all.length; i++) {
      ids.push((await chrome.tabs.create({ url: all[i], windowId: target, active: !!active && i === 0, ...(Number.isInteger(index) && index! >= 0 ? { index: index! + i } : {}) })).id!)
    }
  }
  const groups: Record<string, number> = {}
  let at = 0
  for (const s of clean) {
    const mine = ids.slice(at, at += s.urls.length)
    if (s.title == null || !mine.length) continue
    try {
      const g = await chrome.tabs.group({ tabIds: mine as [number, ...number[]] })
      await chrome.tabGroups.update(g, { title: s.title, color: tabGroupColor(s.color) as chrome.tabGroups.Color, collapsed: false })
      if (s.id) groups[s.id] = g
    } catch { /* left ungrouped (the window closed meanwhile, say) */ }
  }
  return { opened: all.length, groups }
}

/** Closed tabs opened again where they were: their window, place and tab group. A window closed since: together in a new one; a tab
 *  group gone: made again as it looked. Returns them with their new ids */
export async function reopen(tabs: TabInfo[]) {
  const out: TabInfo[] = []
  const windows = new Map<number, { id: number; fresh: boolean }>()
  const groups = new Map<string, number>()
  for (const t of [...tabs].sort((a, b) => a.windowId - b.windowId || a.index - b.index)) {
    let win = windows.get(t.windowId)
    let tab: chrome.tabs.Tab | undefined
    if (!win) {
      const open = await chrome.windows.get(t.windowId).then((w) => w.id!, () => null)
      if (open == null) {
        const w = (await chrome.windows.create({ url: t.url, focused: true }))!
        win = { id: w.id!, fresh: true }
        tab = w.tabs![0]!
        if (t.pinned) await chrome.tabs.update(tab.id!, { pinned: true }).catch(() => {})
      } else win = { id: open, fresh: false }
      windows.set(t.windowId, win)
    }
    tab ??= await chrome.tabs.create({ windowId: win.id, url: t.url, index: win.fresh ? undefined : t.index, pinned: t.pinned, active: false })
    let groupId = -1
    if (t.groupId > -1) {
      const key = `${t.windowId}:${t.groupId}`
      if (groups.has(key)) groupId = await chrome.tabs.group({ groupId: groups.get(key), tabIds: [tab.id!] }).catch(() => -1)
      else {
        groupId = win.fresh ? -1 : await chrome.tabs.group({ groupId: t.groupId, tabIds: [tab.id!] }).catch(() => -1)
        if (groupId < 0 && t.group) {
          groupId = await chrome.tabs.group({ tabIds: [tab.id!], createProperties: { windowId: win.id } }).catch(() => -1)
          if (groupId > -1) await chrome.tabGroups.update(groupId, { title: t.group.title, color: t.group.color as chrome.tabGroups.Color }).catch(() => {})
        }
        if (groupId > -1) groups.set(key, groupId)
      }
    }
    out.push({ ...t, id: tab.id!, windowId: win.id, index: tab.index, groupId })
  }
  return out
}

/** Closed, given back as they were (the dashboard keeps them, to undo). Not the dashboard itself */
export async function close(tabIds: number[], whole?: number) {
  const tabs = whole != null ? await chrome.tabs.query({ windowId: whole }) : await existing(tabIds)
  const keep = tabs.filter((t) => urlOf(t) && !isDashboard(urlOf(t)))
  const closed = await infos(keep)
  if (whole != null) await chrome.windows.remove(whole).catch(() => {})
  else await chrome.tabs.remove(ours(keep.map((t) => t.id!))).catch(() => {})
  return closed
}

/** Tabs whose address (but its #part) another tab has open: those closeDuplicates closes (each address's active one kept) */
export function duplicates(tabs: chrome.tabs.Tab[]) {
  const seen = new Set<string>()
  const dupes: chrome.tabs.Tab[] = []
  for (const t of [...tabs].sort((a, b) => Number(b.active) - Number(a.active))) {
    const key = urlOf(t).replace(/#.*$/, '')
    if (!key || isDashboard(key) || isNewTab(key)) continue
    if (seen.has(key)) dupes.push(t)
    else seen.add(key)
  }
  return dupes
}
export async function closeDuplicates() {
  return close(duplicates(await chrome.tabs.query({})).map((t) => t.id!))
}

/** Tabs to unload: not in front, not playing sound or pinned, web pages (olderThanMs: not looked at for that long) */
export function suspendable(tabs: chrome.tabs.Tab[], olderThanMs = 0) {
  const now = Date.now()
  return tabs.filter((t) => !t.active && !t.discarded && !t.audible && !t.pinned && /^https?:/.test(t.url || '')
    && !(olderThanMs && t.lastAccessed && now - t.lastAccessed < olderThanMs))
}
export async function suspend({ windowId, olderThanMs = 0 }: { windowId?: number; olderThanMs?: number } = {}) {
  let n = 0
  for (const t of suspendable(await chrome.tabs.query(windowId ? { windowId } : {}), olderThanMs)) {
    if (await chrome.tabs.discard(t.id!).then(Boolean, () => false)) n++
  }
  return n
}
export async function discard(tabIds: number[]) {
  let n = 0
  for (const id of tabIds) if (await chrome.tabs.discard(id).then(Boolean, () => false)) n++
  return n
}
/** Suspended tabs loaded again, without going to them */
export async function wake(tabIds: number[]) {
  let n = 0
  for (const id of tabIds) if (await chrome.tabs.reload(id).then(() => true, () => false)) n++
  return n
}
export async function activate(tabId: number) {
  const t = await chrome.tabs.update(tabId, { active: true })
  await chrome.windows.update(t!.windowId, { focused: true })
  return true
}
/** These tabs, in order, into one new window */
export async function toNewWindow(tabIds: number[]) {
  if (!tabIds.length) return null
  ours(tabIds)
  const win = await chrome.windows.create({ tabId: tabIds[0], focused: false })
  if (tabIds.length > 1) await chrome.tabs.move(tabIds.slice(1), { windowId: win!.id!, index: -1 })
  return win!.id
}
/** Tries a tab move a few times: while a tab's being dragged, tabs can't move */
export async function tryMove(id: number, to: chrome.tabs.MoveProperties, times = 5) {
  for (let i = 0; i < times; i++) {
    if (await chrome.tabs.move(id, to).then(() => true, () => false)) return true
    await sleep(200)
  }
  return false
}
