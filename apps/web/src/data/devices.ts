// The account's browsers and the tabs each has open (the server's /api/tabcat/tabs: tabcat's plugin), for the open tabs panel's "other
// devices" (ui/DeviceTabs.tsx). This browser's own go up while a dashboard is open here and connected (05_v2_bridge.md section 3: the
// extension only gives the tabs), sent by the dashboard that talks to the server for this browser (sync.ts), a moment after they change,
// and again now and then (so it isn't taken for quiet). The others' are fetched as the server says they changed ('tabs', on the bus).
// What's changed here and not yet kept by the server (a name, hidden or not, the order) wins over an answer from before it, as in 1.x.
import { useSyncExternalStore } from 'react'
import * as ext from '../ext'
import { api, hub, onConn, state as connState } from './hub'
import { isLeader } from './sync'

export type RemoteTab = { url: string; title: string; icon: string; pinned: boolean; active: boolean; group: number }
export type Device = {
  device: string; name: string; own: string; at: number; hidden: boolean; session: string | null
  windows: { focused: boolean; tabs: RemoteTab[]; groups: { id: number; title: string; color: string }[] }[]
}
export type Devices = { me: string; self: Device | null; devices: Device[]; loaded: boolean }

/** This browser's id, as corecat's sync engine has it (localStorage 'corecat:device'): one browser, one id, for its tabs and its changes */
export function deviceId() {
  try {
    let id = localStorage.getItem('corecat:device')
    if (!id) { id = crypto.randomUUID(); localStorage.setItem('corecat:device', id) }
    return id
  } catch { return 'unknown' }
}

/** What the browser calls itself ("Chrome on Windows"), until it's given a name */
export function ownName() {
  const ua = (navigator as Navigator & { userAgentData?: { brands?: { brand: string }[]; platform?: string } }).userAgentData
  const brand = ua?.brands?.map((b) => b.brand).find((b) => !/not.?a.?brand|^chromium$/i.test(b)) || (/Edg\//.test(navigator.userAgent) ? 'Edge' : /Chrome\//.test(navigator.userAgent) ? 'Chrome' : /Firefox\//.test(navigator.userAgent) ? 'Firefox' : /Safari\//.test(navigator.userAgent) ? 'Safari' : 'Chromium')
  const p = ua?.platform || (/Android/.test(navigator.userAgent) ? 'Android' : /iPhone|iPad/.test(navigator.userAgent) ? 'iOS' : /Mac/.test(navigator.userAgent) ? 'macOS' : /Win/.test(navigator.userAgent) ? 'Windows' : /Linux/.test(navigator.userAgent) ? 'Linux' : '')
  const os = ({ macOS: 'macOS', Windows: 'Windows', Linux: 'Linux', 'Chrome OS': 'ChromeOS', ChromeOS: 'ChromeOS', Android: 'Android' } as Record<string, string>)[p] || p
  return [brand.replace(/^(Google|Microsoft) /, ''), os].filter(Boolean).join(' on ')
}

let list: Devices = { me: deviceId(), self: null, devices: [], loaded: false }
const listeners = new Set<() => void>()
const tell = () => { for (const l of listeners) l() }
export const useDevices = () => useSyncExternalStore((fn) => { listeners.add(fn); return () => { listeners.delete(fn) } }, () => list)

const pendingHidden = new Map<string, boolean>()
let pendingOrder: string[] | null = null
let asked = 0
/** The account's browsers, as the server has them now */
export async function refresh() {
  const c = connState()
  if (!c.hub.server) { if (list.devices.length || list.self) { list = { ...list, self: null, devices: [], loaded: false }; tell() }; return }
  const n = ++asked
  const r = await api<{ devices: Device[] }>('GET', '/api/tabcat/tabs').catch(() => null)
  if (n !== asked || !r) return
  let devices = r.devices.filter((d) => d.device !== list.me)
  for (const d of devices) if (pendingHidden.has(d.device)) d.hidden = pendingHidden.get(d.device)!
  if (pendingOrder) { const o = pendingOrder; devices = [...o.map((id) => devices.find((d) => d.device === id)!).filter(Boolean), ...devices.filter((d) => !o.includes(d.device))] }
  list = { ...list, devices, self: r.devices.find((d) => d.device === list.me) ?? null, loaded: true }
  tell()
}

// ---------- this browser's tabs, up ----------
let timer = 0, sentAt = 0, lastBody = ''
const SOON = 1500, AGAIN = 5 * 60_000
async function upload() {
  timer = 0
  if (!connState().hub.server || !isLeader() || !ext.can('tabs')) return
  const got = await ext.ask<{ windows: { incognito?: boolean; focused: boolean; tabs: { url: string; title: string; favIconUrl: string; pinned: boolean; active: boolean; groupId: number }[]; groups: { id: number; title: string; color: string }[] }[] }>('getTabs').catch(() => null)
  if (!got) return
  const windows = got.windows.filter((w) => !w.incognito).map((w) => ({
    focused: w.focused, groups: w.groups.map((g) => ({ id: g.id, title: g.title, color: g.color })),
    tabs: w.tabs.filter((t) => /^(https?|ftp|file):/i.test(t.url)).map((t) => ({ url: t.url, title: t.title, icon: /^https?:/.test(t.favIconUrl) ? t.favIconUrl : '', pinned: t.pinned, active: t.active, group: t.groupId })),
  })).filter((w) => w.tabs.length)
  const body = JSON.stringify({ device: list.me, name: ownName(), windows })
  if (body === lastBody && Date.now() - sentAt < AGAIN - 1000) return
  try {
    await api('PUT', '/api/tabcat/tabs', JSON.parse(body))
    lastBody = body; sentAt = Date.now()
  } catch { lastBody = '' } // (sent again at the next change, or the next round)
}
const soon = () => { if (!timer) timer = window.setTimeout(() => void upload(), SOON) }
/** This browser's tabs sent a moment from now (it has just become the dashboard that talks to the server) */
export const uploadSoon = () => { lastBody = ''; soon() }

let started = false
/** Called once the hub is there (sync.ts's startSync): the list followed, this browser's tabs sent while it's the one that leads */
export function startDevices() {
  if (started) return
  started = true
  const look = () => { void refresh(); soon() }
  let server = connState().hub.server
  onConn(() => { const s = connState().hub.server; if (s !== server) { server = s; lastBody = ''; look() } })
  hub.on('server', (kind) => { if (kind === 'tabs') void refresh() })
  hub.on('reset', look)
  ext.on('tabs', soon)
  window.setInterval(() => { lastBody = ''; soon() }, AGAIN)
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') void refresh() })
  look()
}

// ---------- the user's changes to the list (for all of the account's browsers) ----------
const enc = encodeURIComponent
export async function setHidden(d: Device, hidden: boolean) {
  pendingHidden.set(d.device, hidden)
  list = { ...list, devices: list.devices.map((x) => (x.device === d.device ? { ...x, hidden } : x)) }
  tell()
  await api('PUT', `/api/tabcat/tabs/${enc(d.device)}/hidden`, { hidden }).catch(() => null)
  if (pendingHidden.get(d.device) === hidden) { pendingHidden.delete(d.device); void refresh() }
}
export async function setOrder(ids: string[]) {
  const by = new Map(list.devices.map((d) => [d.device, d]))
  list = { ...list, devices: [...ids.map((id) => by.get(id)!).filter(Boolean), ...list.devices.filter((d) => !ids.includes(d.device))] }
  tell()
  const all = list.devices.map((d) => d.device)
  pendingOrder = all
  await api('PUT', '/api/tabcat/tabs/order', { devices: all }).catch(() => null)
  if (pendingOrder === all) { pendingOrder = null; void refresh() }
}
/** A name for it (empty: its own again) */
export async function rename(device: string, name: string) {
  const label = name.replace(/\s+/g, ' ').trim()
  list = {
    ...list,
    devices: list.devices.map((x) => (x.device === device ? { ...x, name: label || x.own } : x)),
    self: list.self?.device === device ? { ...list.self, name: label || list.self.own } : list.self,
  }
  tell()
  await api('PUT', `/api/tabcat/tabs/${enc(device)}/name`, { name: label }).catch(() => null)
  void refresh()
}
export async function forget(d: Device) {
  list = { ...list, devices: list.devices.filter((x) => x.device !== d.device) }
  tell()
  const ok = await api('DELETE', `/api/tabcat/tabs/${enc(d.device)}`).then(() => true, () => false)
  void refresh()
  return ok
}
