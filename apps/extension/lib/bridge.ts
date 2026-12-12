// The dashboard (tabcat.ghyeok.com; a test build's, localhost) talks to the extension straight: chrome.runtime.connect(<the extension's
// id>) from the page (externally_connectable), a port each page. At a server's own site the person allowed (sites.ts), the same through
// the connection script there (entrypoints/tabcat-bridge.content.ts): it holds a port of its own (TABCAT_PORT) and passes the page's
// messages along both ways; the page's origin is checked against the sites allowed. Both are answered alike. It asks ({ id, cmd, args } -> { re: id, result } or { re: id, error });
// the extension tells it ({ event, data }): 'tabs' (what's open changed), 'outbox' (something saved from the popup, the menu or a
// shortcut, for it to take). The dashboard turns its features on by `caps` (hello), not by version.
import { siteAllowed, SITES_KEY } from '@corecat/extension/sites'
import { dashboardKnown, DEFAULT_ORIGIN } from './env'
import { dashboardHere, openDashboard, pinningChanged, setEditing } from './dashboard'
import { legacy } from './legacy'
import { buildMenus } from './menus'
import * as O from './outbox'
import * as G from './tabgroups'
import * as T from './tabs'
import { loadView, saveView, type View } from './view'

export const CAPS = ['tabs', 'moveTabs', 'openUrls', 'tabGroups', 'closeTabs', 'reopen', 'suspend', 'dedupe', 'outbox', 'view', 'shortcuts', 'legacy', 'editing'] as const

type Args = Record<string, any>
const handlers: Record<string, (args: Args, tab?: chrome.tabs.Tab) => unknown> = {
  hello: () => ({ app: 'tabcat', version: chrome.runtime.getManifest().version, caps: CAPS }),
  getTabs: (_a, tab) => T.getTabs(tab),
  moveTabs: (a) => T.moveTabs(a as Parameters<typeof T.moveTabs>[0]),
  // sets: [{ urls, id?, title?, color? }] (with a title: in a tab group of its own, following group or folder `id`)
  openUrls: async (a, tab) => {
    const r = await T.openUrls(a as Parameters<typeof T.openUrls>[0], tab)
    const looks = Object.fromEntries((a.sets as T.OpenSet[]).filter((s) => s.id && s.title != null).map((s) => [s.id!, G.lookOf(s.title!, s.color)]))
    await G.remember(r.groups, looks)
    return r
  },
  // looks: { node id: { title, color } | null (deleted) }; saved: false while it's being edited
  tabGroupLooks: async (a) => { await G.follow(Object.fromEntries(Object.entries(a.looks as Record<string, { title: string; color?: string } | null>).map(([k, v]) => [k, v && G.lookOf(v.title, v.color)])), a.saved !== false); return true },
  activateTab: (a) => T.activate(a.tabId),
  // closed tabs are given back as they were, for the dashboard to undo (reopen)
  closeTabs: (a) => T.close(a.tabIds ?? []),
  closeWindow: (a) => T.close([], a.windowId),
  reopen: (a) => T.reopen(a.tabs ?? []),
  closeDuplicates: () => T.closeDuplicates(),
  suspendTabs: (a) => T.suspend(a),
  discardTabs: (a) => T.discard(a.tabIds ?? []),
  wakeTabs: (a) => T.wake(a.tabIds ?? []),
  moveToNewWindow: (a) => T.toNewWindow(a.tabIds ?? []),
  openDashboard: () => openDashboard(),
  dashboardHere: (_a, tab) => tab && dashboardHere(tab.windowId),
  getShortcuts: async () => Object.fromEntries((await chrome.commands.getAll()).map((c) => [c.name, c.shortcut || ''])),
  // the board's outline and the settings the extension acts on (see view.ts)
  setView: async (a) => {
    const before = await loadView()
    const view = a as View
    await saveView({ ...view, at: Date.now() })
    if (before?.settings.pinnedDashboard !== view.settings.pinnedDashboard && before) await pinningChanged(view.settings.pinnedDashboard)
    if (before?.settings.language !== view.settings.language) await buildMenus()
    return true
  },
  outbox: () => O.list(),
  taken: async (a) => { await O.taken(a.ids ?? []); return true },
  editing: async (a, tab) => { if (tab?.id != null) await setEditing(tab.id, !!a.on); return true },
  legacy: () => legacy(),
}

const ports = new Set<chrome.runtime.Port>()
/** Told to every dashboard open */
export function tell(event: string, data?: unknown) {
  for (const p of ports) { try { p.postMessage({ event, data }) } catch { ports.delete(p) } }
}

/** The connection script's port's name (a page of a site allowed) */
export const TABCAT_PORT = 'tabcat-dashboard'
const originOf = (port: chrome.runtime.Port) => port.sender?.origin ?? (port.sender?.url ? new URL(port.sender.url).origin : '')

/** A dashboard's port, either way: its asks answered, and told what changes. `allowed`: its origin checked (the asks that come
 *  meanwhile wait for it) */
function serve(port: chrome.runtime.Port, allowed: Promise<boolean> = Promise.resolve(true)) {
  void allowed.then((ok) => {
    if (!ok) return port.disconnect()
    ports.add(port)
    port.onDisconnect.addListener(() => ports.delete(port))
  }, () => port.disconnect())
  port.onMessage.addListener(async (msg: { id?: unknown; cmd?: string; args?: Args }) => {
    if (!(await allowed.catch(() => false))) return
    const fn = handlers[msg?.cmd ?? '']
    try {
      if (!fn) throw new Error(`unknown command ${msg?.cmd}`)
      await dashboardKnown
      port.postMessage({ re: msg.id, result: (await fn(msg.args ?? {}, port.sender?.tab)) ?? null })
    } catch (e) {
      try { port.postMessage({ re: msg.id, error: e instanceof Error ? e.message : String(e) }) } catch { /* gone */ }
    }
  })
}

export function watchBridge({ local = false } = {}) {
  // tabcat.ghyeok.com (a test build: localhost too), straight
  chrome.runtime.onConnectExternal.addListener((port) => {
    const origin = originOf(port)
    if (origin !== DEFAULT_ORIGIN && !(local && /^http:\/\/localhost(:\d+)?$/.test(origin))) return port.disconnect()
    serve(port)
  })
  // a server's own site the person allowed, through the connection script in its page (a tab's top page only)
  chrome.runtime.onConnect.addListener((port) => {
    if (port.name !== TABCAT_PORT) return
    if (!port.sender?.tab || port.sender.frameId) return port.disconnect()
    serve(port, siteAllowed(originOf(port)))
  })
  // (a site taken back: its pages open now are let go at once)
  chrome.storage.onChanged.addListener((ch, area) => {
    if (area !== 'local' || !(SITES_KEY in ch)) return
    for (const p of ports) {
      if (p.name !== TABCAT_PORT) continue
      void siteAllowed(originOf(p)).then((ok) => { if (!ok) { ports.delete(p); p.disconnect() } })
    }
  })
  // what's open, changed: told once things settle
  let soon: ReturnType<typeof setTimeout> | undefined
  const changed = () => { clearTimeout(soon); soon = setTimeout(() => tell('tabs'), 150) }
  for (const e of [chrome.tabs.onCreated, chrome.tabs.onRemoved, chrome.tabs.onMoved, chrome.tabs.onAttached, chrome.tabs.onDetached, chrome.tabs.onActivated,
    chrome.tabs.onReplaced, chrome.windows.onCreated, chrome.windows.onRemoved, chrome.windows.onFocusChanged, chrome.tabGroups.onCreated,
    chrome.tabGroups.onUpdated, chrome.tabGroups.onRemoved, chrome.tabGroups.onMoved] as chrome.events.Event<(...a: any[]) => void>[]) e.addListener(changed)
  chrome.tabs.onUpdated.addListener((_id, change) => { if ('url' in change || 'title' in change || 'favIconUrl' in change || 'pinned' in change || 'groupId' in change || 'discarded' in change || 'audible' in change) changed() })
  chrome.storage.onChanged.addListener((ch, area) => { if (area === 'local' && ch['tabcat:outbox']) tell('outbox') })
}
