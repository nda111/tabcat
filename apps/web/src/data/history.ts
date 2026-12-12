// Undo and redo (D5). Each change the user makes (store.change with `by` 'user', 'outbox' or 'import') is a step back: the steps that
// make the doc after it into the doc before it (steps.ts), done to the doc as it is then, so what changed since elsewhere stays. Tabs
// closed with it (saved and closed; closed from the open tabs panel) open again where they were (the extension's `reopen`), and close
// again on a redo. The dashboards open in this browser share one history: each change comes with its step's id (store.ts), and an
// undo in one moves that step in all.
import * as ext from '../ext'
import { apply, diff, type Step } from './steps'
import * as store from './store'
import type { TabInfo } from './store'

export type Entry = { id: string; label: string; at: number; back: Step[]; fwd: Step[]; closed?: TabInfo[]; reopened?: TabInfo[] }
const RECORDED = new Set(['user', 'outbox', 'import'])
const MAX = 100
let past: Entry[] = []
let future: Entry[] = []
const listeners = new Set<() => void>()
const tell = () => { snapshot = { undo: past.at(-1) ?? null, redo: future.at(-1) ?? null }; for (const l of listeners) l() }
let snapshot: { undo: Entry | null; redo: Entry | null } = { undo: null, redo: null }

/** Undo and redo start over (another account's data put in its place: see sync.ts switchSpace) */
export function forget() { past = []; future = []; tell() }

/** What undo and redo would do now (for a button's state, a menu's label) */
export const state = () => snapshot
export function onHistory(fn: () => void) { listeners.add(fn); return () => { listeners.delete(fn) } }

const take = (list: Entry[], id?: string) => { const i = list.findIndex((e) => e.id === id); return i < 0 ? null : list.splice(i, 1)[0]! }

store.listen((after, steps, how, before) => {
  if (how.by === 'undo' || how.by === 'redo') {
    // (another dashboard's undo or redo: the step moves here too)
    if (!how.peer) return
    const e = take(how.by === 'undo' ? past : future, how.entry)
    if (e) { e.closed = how.closed; e.reopened = how.reopened; (how.by === 'undo' ? future : past).push(e); tell() }
    return
  }
  if (!RECORDED.has(how.by) || (!steps.length && !how.closed)) return
  past.push({ id: how.entry!, label: how.label ?? how.by, at: Date.now(), back: diff(after, before), fwd: steps, closed: how.closed })
  if (past.length > MAX) past = past.slice(-MAX)
  future = []
  tell()
})

let busy: Promise<unknown> = Promise.resolve()
/** The last change taken back (or the one `id`: a toast's own); what it was, or null */
export function undo(id?: string): Promise<Entry | null> {
  const run = busy.then(async () => {
    const e = take(past, id ?? past.at(-1)?.id)
    if (!e) return null
    let reopened: TabInfo[] | undefined
    if (e.closed?.length && ext.can('reopen')) reopened = await ext.ask<TabInfo[]>('reopen', { tabs: e.closed }).catch(() => undefined)
    e.closed = undefined
    e.reopened = reopened
    await store.change((d) => { apply(d, e.back) }, { by: 'undo', entry: e.id, label: e.label, reopened })
    future.push(e)
    tell()
    return e
  })
  busy = run.catch(() => {})
  return run
}
/** The last change taken back, made again */
export function redo(): Promise<Entry | null> {
  const run = busy.then(async () => {
    const e = future.pop()
    if (!e) return null
    let closed: TabInfo[] | undefined
    if (e.reopened?.length && ext.can('closeTabs')) closed = await ext.ask<TabInfo[]>('closeTabs', { tabIds: e.reopened.map((t) => t.id) }).catch(() => undefined)
    e.reopened = undefined
    e.closed = closed
    await store.change((d) => { apply(d, e.fwd) }, { by: 'redo', entry: e.id, label: e.label, closed })
    past.push(e)
    tell()
    return e
  })
  busy = run.catch(() => {})
  return run
}

/** Ctrl+Z (Command+Z), Ctrl+Shift+Z or Ctrl+Y: not while typing */
export function watchKeys(told?: (what: 'undo' | 'redo', e: Entry | null) => void) {
  const onKey = (ev: KeyboardEvent) => {
    if (!(ev.ctrlKey || ev.metaKey) || ev.altKey) return
    const at = ev.target as HTMLElement | null
    // (a dialog closing, its focus not yet given back, isn't in the way)
    if (at?.closest('input, textarea, select, [contenteditable=""], [contenteditable=true], [role=dialog]') && !at.closest('[role=dialog][data-state=closed]')) return
    const k = ev.key.toLowerCase()
    const what = k === 'z' ? (ev.shiftKey ? 'redo' : 'undo') : k === 'y' && !ev.shiftKey ? 'redo' : null
    if (!what) return
    ev.preventDefault()
    void (what === 'undo' ? undo() : redo()).then((e) => told?.(what, e))
  }
  window.addEventListener('keydown', onKey)
  return () => window.removeEventListener('keydown', onKey)
}
