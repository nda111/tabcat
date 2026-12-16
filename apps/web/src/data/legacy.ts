// tabcat 1.x kept its data in the extension (chrome.storage.local: 'tabcat', 'tabcat:trash', 'tabcat:settings'). 2.0 keeps it here. The
// first time the dashboard opens with the extension there, it takes 1.x's, once (the extension keeps its copy: legacy.ts there). Also
// while the doc here is still the starter one, untouched (opened first without the extension, say): 1.x's then takes its place.
// The 1.x extension itself (not updated yet: the site is 2.0 before the store's 2.0 is out) is asked too, through the bridge it puts
// in tabcat.ghyeok.com's pages (1.x's content.js: page messages 'tabcat-page' / 'tabcat-ext'), for the same data: getState,
// getSettings, getTrash. A 1.x extension connected to a 1.x server answers none (its data is the server's: hubcat-server migrate).
//
// The board doesn't wait for a 1.x extension that mostly isn't there: one that is answers in a few ms (its script is in the page before
// the page's own), so it's given SOON, and the board is shown. Should it answer later, its data is taken then (boot.ts takeLate).
import * as ext from '../ext'
import * as idb from './idb'
import { counts, lookOf, normalizeWorkspaces, type Doc, type TrashEntry } from './model'

const DONE = 'legacy'
const SOON = 100 // (ms from the ask that the board waits for a 1.x extension's answer; the real ones took 1 to 9, on a slowed processor too)
const NONE = 1500 // (ms with no answer: taken as none here)
export type Taken = { at: number; counts: ReturnType<typeof counts>; trash: number }
/** 1.x's data; `keep`: noted as taken, for good (called once the doc with it is kept: a page closed between takes it again) */
export type Old = { doc: Doc; keep: () => Promise<void> }

/** 1.x's data, if it's not taken yet and there's some. `slow`: its extension is here but didn't say in time (asked again next time) */
export async function readLegacy(): Promise<{ old: Old | null; slow?: boolean }> {
  if (await taken()) return { old: null }
  let old: Record<string, unknown> | null
  try { old = ext.can('legacy') ? await ext.ask<Record<string, unknown> | null>('legacy').catch(() => null) : await fromOld() } catch { return { old: null, slow: true } }
  const state = old?.tabcat as { workspaces?: unknown } | undefined
  const workspaces = normalizeWorkspaces(state)
  if (!workspaces.length) return { old: null }
  const trash = Array.isArray(old?.['tabcat:trash']) ? old!['tabcat:trash'] as TrashEntry[] : []
  const doc: Doc = { workspaces, trash, look: lookOf(old?.['tabcat:settings']) }
  const note = { at: Date.now(), counts: counts(workspaces), trash: trash.length } satisfies Taken
  return { old: { doc, keep: async () => {
    // (this browser's own: whether the dashboard is pinned)
    const s = old?.['tabcat:settings'] as { pinnedDashboard?: boolean } | undefined
    if (s && typeof s.pinnedDashboard === 'boolean') localStorage.setItem('tabcat:local', JSON.stringify({ pinnedDashboard: s.pinnedDashboard }))
    await idb.set(DONE, note)
  } } }
}
export const taken = () => idb.get<Taken>(DONE)

// ---------- the 1.x extension, through its bridge in the page ----------
const PAGE = 'tabcat-page', EXT = 'tabcat-ext'
type FromExt = { source?: string; event?: string; reply?: number; result?: unknown; error?: string }
/** A 1.x extension's bridge answered (asked as this module loads), however late; never, with none here */
export const heard1x: Promise<true> = typeof window === 'undefined' ? new Promise(() => {}) : new Promise((done) => {
  const heard = (e: MessageEvent<FromExt>) => {
    if (e.source !== window || e.data?.source !== EXT || e.data.event !== 'ready') return
    removeEventListener('message', heard); done(true)
  }
  addEventListener('message', heard)
  postMessage({ source: PAGE, cmd: 'hello' }, location.origin)
})
const within = (ms: number): Promise<boolean> => Promise.race([heard1x, new Promise<false>((no) => setTimeout(() => no(false), ms))])
const soon = within(SOON), old1x = within(NONE)
/** Whether it answered by the time the board is to be shown */
export const answeredSoon = () => soon
let asked = 0
function ask1x<T>(cmd: string): Promise<T> {
  const id = ++asked
  return new Promise((ok, no) => {
    const heard = (e: MessageEvent<FromExt>) => {
      if (e.source !== window || e.data?.source !== EXT || e.data.reply !== id) return
      removeEventListener('message', heard); clearTimeout(late)
      if (e.data.error != null) no(new Error(e.data.error)); else ok(e.data.result as T)
    }
    const late = setTimeout(() => { removeEventListener('message', heard); no(new Error('timeout')) }, 8000)
    addEventListener('message', heard)
    postMessage({ source: PAGE, id, cmd }, location.origin)
  })
}
/** 1.x's data as the 1.x extension keeps it (the keys of chrome.storage.local), or null: no 1.x extension has answered yet, or it
 *  won't say. Throws: it didn't in time */
let here = false
void heard1x.then(() => { here = true })
async function fromOld(): Promise<Record<string, unknown> | null> {
  if (!here) return null
  try {
    const [state, settings, trash] = await Promise.all([ask1x<unknown>('getState'), ask1x<unknown>('getSettings').catch(() => null), ask1x<unknown>('getTrash').catch(() => [])])
    return { tabcat: state, 'tabcat:settings': settings, 'tabcat:trash': trash }
  } catch (e) {
    if ((e as Error).message === 'timeout') throw e
    return null
  }
}
/** A 1.x extension is here (not updated to 2.0 yet) */
export const oldExtension = () => old1x

// ---------- a late answer, and the account's first connect ----------
/** One at a time in this browser: 1.x's data put in late, and the first connect to an account (each looks at what the other made) */
export const alone = <T>(fn: () => Promise<T>): Promise<T> =>
  navigator.locks?.request ? navigator.locks.request('tabcat:legacy', fn) as Promise<T> : fn()
let late: Promise<unknown> = Promise.resolve()
/** (boot.ts: 1.x's data may still come, `taking` ends once it's in) */
export function setLate(taking: Promise<unknown>) { late = taking }
/** Before this browser's data and an account's are put together: 1.x's is in, if it's on its way (a moment given to hear of it) */
export const lateIn = () => Promise.race([late, within(500).then((on) => (on ? late : undefined))])
