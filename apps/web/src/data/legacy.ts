// tabcat 1.x kept its data in the extension (chrome.storage.local: 'tabcat', 'tabcat:trash', 'tabcat:settings'). 2.0 keeps it here. The
// first time the dashboard opens with the extension there, it takes 1.x's, once (the extension keeps its copy: legacy.ts there). Also
// while the doc here is still the starter one, untouched (opened first without the extension, say): 1.x's then takes its place.
// The 1.x extension itself (not updated yet: the site is 2.0 before the store's 2.0 is out) is asked too, through the bridge it puts
// in tabcat.ghyeok.com's pages (1.x's content.js: page messages 'tabcat-page' / 'tabcat-ext'), for the same data: getState,
// getSettings, getTrash. A 1.x extension connected to a 1.x server answers none (its data is the server's: hubcat-server migrate).
import * as ext from '../ext'
import * as idb from './idb'
import { counts, lookOf, normalizeWorkspaces, type Doc, type TrashEntry } from './model'

const DONE = 'legacy'
export type Taken = { at: number; counts: ReturnType<typeof counts>; trash: number }

export async function takeLegacy(): Promise<Doc | null> {
  if (await idb.get(DONE)) return null
  const old = ext.can('legacy') ? await ext.ask<Record<string, unknown> | null>('legacy').catch(() => null) : await fromOld()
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

// ---------- the 1.x extension, through its bridge in the page ----------
const PAGE = 'tabcat-page', EXT = 'tabcat-ext'
type FromExt = { source?: string; event?: string; reply?: number; result?: unknown; error?: string }
/** Whether a 1.x extension's bridge answered (asked as this module loads: by the time the doc is looked at, it has, or never will) */
const old1x: Promise<boolean> = typeof window === 'undefined' ? Promise.resolve(false) : new Promise((done) => {
  const heard = (e: MessageEvent<FromExt>) => {
    if (e.source !== window || e.data?.source !== EXT || e.data.event !== 'ready') return
    removeEventListener('message', heard); done(true)
  }
  addEventListener('message', heard)
  postMessage({ source: PAGE, cmd: 'hello' }, location.origin)
  setTimeout(() => { removeEventListener('message', heard); done(false) }, 1500)
})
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
/** 1.x's data as the 1.x extension keeps it (the keys of chrome.storage.local), or null: no 1.x extension here, or it wouldn't say */
async function fromOld(): Promise<Record<string, unknown> | null> {
  if (!(await old1x)) return null
  try {
    const [state, settings, trash] = await Promise.all([ask1x<unknown>('getState'), ask1x<unknown>('getSettings').catch(() => null), ask1x<unknown>('getTrash').catch(() => [])])
    return { tabcat: state, 'tabcat:settings': settings, 'tabcat:trash': trash }
  } catch { return null }
}
/** A 1.x extension is here (not updated to 2.0 yet) */
export const oldExtension = () => old1x
