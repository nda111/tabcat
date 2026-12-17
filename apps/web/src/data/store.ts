// The board's data in this browser: the doc, kept in IndexedDB, changed only through change() (each change found as steps: steps.ts),
// and told to whoever listens (the screens, the undo history (history.ts), the server's sync (sync.ts)).
// Other dashboards open in this browser are told each change (BroadcastChannel) and make it too: one doc, everywhere here.
import * as idb from './idb'
import { defaultDoc, groupKeys, keepGroupsApart, lookOf, normalizeWorkspaces, uid, type Doc } from './model'
import { apply, diff, type Step } from './steps'

const KEY = 'doc'
let doc: Doc | null = null
type Listener = (doc: Doc, steps: Step[], how: How, before: Doc) => void
const listeners = new Set<Listener>()
/** Tabs closed along with a change (saved and closed, say), as the extension gave them back: an undo opens them again (history.ts) */
export type TabInfo = { id: number; url: string; windowId: number; index: number; pinned: boolean; groupId: number; group?: { title: string; color: string } }
/** What a change was. `by`: made here by the user (`user`, `outbox`, `import`: each an undo step), or not the user's own (`view`: a card
 *  folded; `remote`: the server's; `undo`, `redo`; `tidy`). `label`: what it was, for the undo history. `entry`: its undo step's id (the
 *  same in every dashboard). `peer`: made in another dashboard here first (`early`: that one kept it for the server itself: sync.ts). `closed` / `reopened`: tabs that went with it */
export type How = { by: string; label?: string; entry?: string; peer?: boolean; early?: boolean; closed?: TabInfo[]; reopened?: TabInfo[] }

export const current = () => doc!
export function listen(fn: Listener) {
  listeners.add(fn)
  return () => listeners.delete(fn)
}

/** Read from a 1.x copy, a file or anywhere: the doc, made sound */
export function docFrom(raw: { workspaces?: unknown; trash?: unknown; look?: unknown } | null | undefined): Doc {
  return {
    workspaces: normalizeWorkspaces(raw),
    trash: Array.isArray(raw?.trash) ? raw!.trash as Doc['trash'] : [],
    look: lookOf(raw?.look),
  }
}

/** Kept here already (or null: the first time) */
export async function load(): Promise<Doc | null> {
  const kept = await idb.get<Doc>(KEY)
  doc = kept ? docFrom(kept) : null
  return doc
}
/** The first doc in this browser (1.x's, or the starter one) */
export async function start(first: Doc | null) {
  doc = first ?? defaultDoc()
  await idb.set(KEY, doc)
  return doc
}

/** Asked of each change made here before it's kept: false, and it isn't made (a viewer's change to a shared workspace, say: data/shares.ts) */
export type Guard = (before: Doc, after: Doc, how: How) => boolean
const guards = new Set<Guard>()
export function guard(fn: Guard) { guards.add(fn); return () => guards.delete(fn) }

let chain: Promise<unknown> = Promise.resolve()
/** A change: `fn` changes a copy of the doc in place (return false: none). Kept, then told. Returns what fn returned */
export function change<T>(fn: (draft: Doc) => T, how: How = { by: 'user' }): Promise<T> {
  const run = chain.then(async () => {
    const before = doc!
    const draft = structuredClone(before)
    const keys = groupKeys(draft)
    const out = fn(draft)
    if (out === false) return out
    keepGroupsApart(draft, keys)
    if (!how.peer) for (const g of guards) if (!g(before, draft, how)) return false
    const steps = diff(before, draft)
    doc = draft
    if (!how.peer) await idb.set(KEY, draft)
    how = { ...how, entry: how.entry ?? uid() }
    for (const l of listeners) l(draft, steps, how, before)
    if (!how.peer && (steps.length || how.closed || how.reopened)) channel?.postMessage({ from: ME, steps, how })
    return out
  })
  chain = run.catch(() => {})
  return run as Promise<T>
}
// A change shown at once (a drop, a move by keys: what's carried glides into where it's drawn as it's let go), then kept as any other.
// Until it's kept, the board draws the doc as it'll be (`shown`); refused (a viewer's, say), it goes back.
let ahead: Doc | null = null
const aheadHeard = new Set<() => void>()
/** The doc as it's drawn: with a change made at once that isn't kept yet */
export const shown = () => ahead ?? doc!
export function listenShown(fn: () => void) {
  aheadHeard.add(fn)
  return () => aheadHeard.delete(fn)
}
const tellShown = () => { for (const f of aheadHeard) f() }
/** As change(), but what it makes is drawn at once (synchronously), before it's kept */
export function changeNow<T>(fn: (draft: Doc) => T, how: How = { by: 'user' }): Promise<T> {
  const draft = structuredClone(shown())
  if (fn(draft) !== false) { ahead = draft; tellShown() }
  const run = change(fn, how)
  const done = () => { if (ahead === draft) { ahead = null; tellShown() } }
  run.then(done, done)
  return run
}

// the other dashboards here: their changes, made here too (kept by them already)
const ME = uid()
const channel = typeof BroadcastChannel === 'function' ? new BroadcastChannel('tabcat:doc') : null
channel?.addEventListener('message', ({ data }: MessageEvent<{ from: string; steps: Step[]; how: How }>) => {
  if (!doc || data.from === ME) return
  void change((d) => { apply(d, data.steps) }, { ...data.how, peer: true })
})

/** The whole doc in its place (undo, an import, the server's copy) */
export const replace = (next: Doc, how: How) => change((d) => { d.workspaces = next.workspaces; d.trash = next.trash; d.look = next.look }, how)

// what this browser alone keeps (not in step with others): whether the dashboard is pinned
const LOCAL_KEY = 'tabcat:local'
export type Local = { pinnedDashboard: boolean }
export const local = (): Local => ({ pinnedDashboard: true, ...JSON.parse(localStorage.getItem(LOCAL_KEY) || '{}') })
export const setLocal = (patch: Partial<Local>) => localStorage.setItem(LOCAL_KEY, JSON.stringify({ ...local(), ...patch }))
