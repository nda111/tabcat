// The dashboard comes to you. Shortcut, toolbar menu, or its address typed or followed: it shows in the window you're in as that window's
// first tab, pinned (just an icon there). There's one: opened, or moved over from another window as it is (no reload), or pinned if it was a
// plain tab. Not pinned (its setting off): a plain tab, brought to the front where it is, or opened beside the tab you're on. The shortcut
// also goes back: pressed on the dashboard, to the tab it was pressed on. (What's kept between events is in session storage: the worker
// may sleep between them.)
import { dashboardKnown, dashboardUrl, isDashboard, isNewTab, sleep, urlOf } from './env'
import { byTabcat, ours, tryMove } from './tabs'
import { settings } from './view'
// (coming back from connecting a server: the hub's pages, then the dashboard again: not a visit to be sent back from. The hub at
// hubcat.ghyeok.com, or at a server's own site (its /connected/ page))
const HUB = 'https://hubcat.ghyeok.com/'
const fromHub = (url: string) => { try { return url.startsWith(HUB) || new URL(url).pathname.startsWith('/connected/') } catch { return false } }

const CAME_FROM = 'tabcat:cameFrom'
const SHOWN = 'tabcat:tabUrls'
const EDITING = 'tabcat:editing'
const isDash = (t: chrome.tabs.Tab) => isDashboard(urlOf(t))
const pinning = async () => (await settings()).pinnedDashboard

/** Dashboard tabs being edited in (said by the dashboard): never closed or moved from under the user */
export async function editing(): Promise<Set<number>> {
  return new Set(((await chrome.storage.session.get(EDITING))[EDITING] as number[] | undefined) ?? [])
}
export async function setEditing(tabId: number, on: boolean) {
  const now = await editing()
  if (on) now.add(tabId)
  else now.delete(tabId)
  await chrome.storage.session.set({ [EDITING]: [...now] })
}

export async function dashboardHere(windowId: number, keep: number | null = null) {
  await dashboardKnown
  const dash = (await chrome.tabs.query({ windowType: 'normal' })).filter((t) => isDash(t) && t.id !== keep).sort((a, b) => +b.pinned - +a.pinned)[0]
  if (!(await pinning())) {
    if (dash) {
      await chrome.tabs.update(dash.id!, { active: true })
      await chrome.windows.update(dash.windowId, { focused: true })
      return
    }
    const [here] = await chrome.tabs.query({ windowId, active: true }).catch(() => [])
    await chrome.tabs.create({ windowId, url: dashboardUrl(), index: here ? here.index + 1 : undefined })
    await chrome.windows.update(windowId, { focused: true })
    return
  }
  if (dash) {
    if (dash.windowId !== windowId) await chrome.tabs.move(dash.id!, { windowId, index: 0 })
    await chrome.tabs.update(dash.id!, { pinned: true, active: true })
    await chrome.tabs.move(dash.id!, { index: 0 })
  } else await chrome.tabs.create({ windowId, url: dashboardUrl(), pinned: true, index: 0 })
  await chrome.windows.update(windowId, { focused: true })
}

// The window to bring it to: the tab's, unless that has no tab strip (a popup, the installed app's): the last browser window
async function windowFor(tab?: chrome.tabs.Tab) {
  if (tab && (await chrome.windows.get(tab.windowId)).type === 'normal') return tab.windowId
  return (await chrome.windows.getLastFocused({ windowTypes: ['normal'] })).id!
}
const activeTab = async () => (await chrome.tabs.query({ active: true, lastFocusedWindow: true }))[0]

/** The shortcut: to the dashboard, or from it back to where it was pressed */
export async function toggleDashboard(tab?: chrome.tabs.Tab) {
  await dashboardKnown
  tab ??= await activeTab()
  if (tab && isDash(tab)) {
    const from = (await chrome.storage.session.get(CAME_FROM))[CAME_FROM] as number | undefined
    const back = from != null && await chrome.tabs.get(from).catch(() => null)
    if (back) {
      await chrome.tabs.update(back.id!, { active: true })
      await chrome.windows.update(back.windowId, { focused: true })
    }
    return
  }
  if (tab) await chrome.storage.session.set({ [CAME_FROM]: tab.id })
  await dashboardHere(await windowFor(tab))
}
export async function openDashboard() {
  await dashboardKnown
  const tab = await activeTab()
  if (tab && !isDash(tab)) await chrome.storage.session.set({ [CAME_FROM]: tab.id })
  await dashboardHere(await windowFor(tab))
}

// It goes with you: a browser window coming to the front takes the pinned dashboard, moved over as it is (not loaded again, nor brought to
// the front: the tab you're on stays shown). And there's one: another pinned dashboard (each window's, put back as the browser started
// again, say) closes, unless it's being edited in. (One its window holds alone stays: moving it would close that window.)
async function followFocus(windowId: number) {
  await dashboardKnown
  if (!(await pinning())) return
  const win = await chrome.windows.get(windowId).catch(() => null)
  if (!win || win.type !== 'normal' || win.incognito) return
  const tabs = await chrome.tabs.query({ windowType: 'normal' })
  const dashes = tabs.filter((t) => t.pinned && !t.incognito && isDash(t))
  if (!dashes.length) return
  const keep = dashes.find((t) => t.windowId === windowId) || dashes.find((t) => t.active) || dashes[0]!
  const busy = await editing()
  const extra = dashes.filter((t) => t !== keep && !busy.has(t.id!)).map((t) => t.id!)
  if (extra.length) await chrome.tabs.remove(ours(extra)).catch(() => {})
  if (keep.windowId === windowId || tabs.filter((t) => t.windowId === keep.windowId).length < 2) return
  if (await tryMove(keep.id!, { windowId, index: 0 })) await chrome.tabs.update(keep.id!, { pinned: true }).catch(() => {})
}

// Pinned, it stays its window's first tab: another tab pinned, dragged or moved ahead of it, it goes back in front
async function keepFirst(windowId: number) {
  await dashboardKnown
  if (!(await pinning())) return
  for (let i = 0; i < 10; i++) {
    const dash = (await chrome.tabs.query({ windowId, pinned: true }).catch(() => [])).find(isDash)
    if (!dash || dash.index === 0) return
    if (await chrome.tabs.move(dash.id!, { index: 0 }).then(() => true, () => false)) continue
    await sleep(200)
  }
}

/** Pinned or not, changed in the dashboard's settings: the dashboard open now follows at once */
export async function pinningChanged(now: boolean) {
  await dashboardKnown
  for (const t of (await chrome.tabs.query({ windowType: 'normal' })).filter(isDash)) {
    if (now) { await chrome.tabs.update(t.id!, { pinned: true }).catch(() => {}); await chrome.tabs.move(t.id!, { index: 0 }).catch(() => {}) }
    else if (t.pinned) await chrome.tabs.update(t.id!, { pinned: false }).catch(() => {})
  }
}

// A window left holding the dashboard alone (its other tabs closed, or dragged away) closes, as one left with no tab does; pinned, the
// dashboard goes along to the window a tab was dragged to. Not one left so by tabcat (tabs saved and closed from the dashboard: you're
// looking at it), nor one being edited in, nor the installed app's window.
async function closeLone(windowId: number, dragged: number | null = null) {
  await dashboardKnown
  for (let i = 0; i < 15; i++) {
    await sleep(i ? 200 : 300)
    const win = await chrome.windows.get(windowId, { populate: true }).catch(() => null)
    if (!win || win.type !== 'normal' || win.tabs?.length !== 1) return
    const dash = win.tabs[0]!
    if (!isDash(dash) || (await editing()).has(dash.id!)) return
    const to = dragged == null ? null : (await chrome.tabs.get(dragged).catch(() => null))?.windowId
    if (to == null || to === windowId || !(await pinning())) return void chrome.windows.remove(windowId).catch(() => {})
    if (await chrome.tabs.move(dash.id!, { windowId: to, index: 0 }).then(() => true, () => false)) {
      await chrome.tabs.update(dash.id!, { pinned: true }).catch(() => {})
      return
    }
  }
  await chrome.windows.remove(windowId).catch(() => {})
}

// Going to its address (typed, a bookmark, a link) brings it the same way, and the tab that went there goes back to what it showed. A
// new tab, with nothing to go back to, becomes the dashboard if there's none yet, else closes. (What each tab showed is kept in session
// storage, for a worker woken by the visit; a tab opened straight onto the dashboard counts as a new one.)
type Shown = Record<string, string>
let shownChain: Promise<unknown> = Promise.resolve()
const shown = async () => ((await chrome.storage.session.get(SHOWN))[SHOWN] as Shown | undefined) ?? {}
function visited(tabId: number, url: string, tab: chrome.tabs.Tab) {
  shownChain = shownChain.then(async () => {
    await dashboardKnown
    const all = await shown()
    const before = all[tabId]
    all[tabId] = url
    await chrome.storage.session.set({ [SHOWN]: all })
    if (!isDash(tab) || before === url || (before && isDashboard(before))) return // (not a visit: moving within it)
    if (before && fromHub(before)) return
    if (tab.pinned || (await chrome.windows.get(tab.windowId)).type !== 'normal') return // (it is the dashboard already; or the app window)
    const others = (await chrome.tabs.query({ windowType: 'normal' })).filter((t) => t.id !== tabId && isDash(t))
    const wasNew = before == null ? !others.length : isNewTab(before)
    if (wasNew && !others.length) {
      if (!(await pinning())) return
      await chrome.tabs.update(tabId, { pinned: true })
      await chrome.tabs.move(tabId, { index: 0 })
      return
    }
    await dashboardHere(tab.windowId, tabId)
    if (wasNew) return void chrome.tabs.remove(ours([tabId]))
    let back = false
    for (let i = 0; i < 15 && !back; i++) { // (the visit is told as it starts: there's a page to go back to only once it commits)
      back = await chrome.tabs.goBack(tabId).then(() => true, () => false)
      if (!back) await sleep(100)
    }
    if (back) await chrome.storage.session.set({ [CAME_FROM]: tabId })
    else await chrome.tabs.remove(ours([tabId])).catch(() => {})
  }).catch(() => {})
}
function recordShown(tabs: chrome.tabs.Tab[]) {
  shownChain = shownChain.then(async () => {
    await dashboardKnown
    const all = await shown()
    for (const t of tabs) if (!(t.id! in all)) all[t.id!] = isDashboard(urlOf(t)) ? '' : urlOf(t)
    await chrome.storage.session.set({ [SHOWN]: all })
  }).catch(() => {})
}

export function watchDashboard() {
  let following: Promise<unknown> = Promise.resolve()
  chrome.windows.onFocusChanged.addListener((id) => {
    if (id !== chrome.windows.WINDOW_ID_NONE) following = following.then(() => followFocus(id)).catch(() => {})
  })
  chrome.tabs.onMoved.addListener((_id, { windowId }) => void keepFirst(windowId))
  chrome.tabs.onAttached.addListener((_id, { newWindowId }) => void keepFirst(newWindowId))
  chrome.tabs.onUpdated.addListener((id, change, tab) => {
    if ('pinned' in change) void keepFirst(tab.windowId)
    if (change.url) visited(id, change.url, tab)
  })
  chrome.tabs.onCreated.addListener((tab) => { if (tab.pinned) void keepFirst(tab.windowId); recordShown([tab]) })
  chrome.tabs.onRemoved.addListener((tabId, { windowId, isWindowClosing }) => {
    if (!isWindowClosing && !byTabcat.has(tabId)) void closeLone(windowId).catch(() => {})
    shownChain = shownChain.then(async () => {
      const all = await shown()
      if (!(tabId in all)) return
      delete all[tabId]
      await chrome.storage.session.set({ [SHOWN]: all })
    }).catch(() => {})
    void setEditing(tabId, false)
  })
  chrome.tabs.onDetached.addListener((tabId, { oldWindowId }) => { if (!byTabcat.has(tabId)) void closeLone(oldWindowId, tabId).catch(() => {}) })
  const seed = async () => recordShown(await chrome.tabs.query({}))
  chrome.runtime.onStartup.addListener(seed)
  chrome.runtime.onInstalled.addListener(seed)
}
