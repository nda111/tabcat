// What the editor has, shown on the board as it's typed (1.x's showPreview): a draft laid over the doc where it's drawn, never a change
// of the doc. Nothing here is kept, synced, told to the other dashboards or made an undo step: Save makes it one ordinary change (and
// the draft is let go of once that's in), Cancel lets go of it (and the board goes back, its symbols springing back as they change).
// A change to the node made elsewhere meanwhile shows under it: only the fields the draft has are laid over.
// Tab groups opened from a group or folder follow the draft too, and go back with it (data/tabgroups.ts tells the extension the rest).
import { useSyncExternalStore } from 'react'
import * as ext from '../ext'
import { tabGroupLook } from '../data/tabs'
import { locate, walk, type Doc } from '../data/model'
import * as store from '../data/store'

export type Draft = { id: string; fields: Record<string, string> } | null
let draft: Draft = null
const heard = new Set<() => void>()

export const preview = () => draft
export const usePreview = () => useSyncExternalStore((fn) => { heard.add(fn); return () => { heard.delete(fn) } }, preview)

/** The editor's draft of node `id` (only the fields that differ from what it had); null: none */
export function setPreview(id: string, fields: Record<string, string> | null) {
  const next: Draft = fields && Object.keys(fields).length ? { id, fields } : null
  if (JSON.stringify(next) === JSON.stringify(draft)) return
  draft = next
  for (const f of heard) f()
  followTabGroups()
}
export const clearPreview = () => { if (draft) setPreview(draft.id, null) }

const LISTS = ['categories', 'groups', 'items'] as const
/** `n` with the draft laid over it where it is (what holds it copied, the rest the same objects) */
function lay<T extends { id: string }>(n: T, d: NonNullable<Draft>): T {
  if (n.id === d.id) return { ...n, ...d.fields }
  for (const k of LISTS) {
    const list = (n as Record<string, unknown>)[k] as { id: string }[] | undefined
    if (!Array.isArray(list)) continue
    const next = list.map((c) => lay(c, d))
    return next.some((c, i) => c !== list[i]) ? { ...n, [k]: next } : n
  }
  return n
}
/** The doc as it's drawn: with the draft laid over it */
export function withPreview(doc: Doc, d: Draft = draft): Doc {
  if (!d) return doc
  const workspaces = doc.workspaces.map((w) => lay(w, d))
  return workspaces.some((w, i) => w !== doc.workspaces[i]) ? { ...doc, workspaces } : doc
}

// tab groups opened from the group (or a folder in it) follow its draft, a frame at a time; back as they are when it's let go of
// (`told`: the draft as the extension last had it)
let frame = 0, told: Draft = null
function followTabGroups() {
  cancelAnimationFrame(frame)
  frame = requestAnimationFrame(() => {
    const was = told, now = draft
    told = now
    const real = store.current()
    if (!real || !ext.can('tabGroups')) return
    const ids = new Set<string>()
    for (const d of [was, now]) {
      const n = d && locate(real, d.id)?.node
      if (n && (n.type === 'group' || n.type === 'folder')) walk([n], (x) => { if (x.type === 'group' || x.type === 'folder') ids.add(x.id) })
    }
    const before = withPreview(real, was), after = withPreview(real, now)
    const looks: Record<string, { title: string; color: string }> = {}
    for (const id of ids) {
      const a = tabGroupLook(before, id), b = tabGroupLook(after, id)
      if (b && (a?.title !== b.title || a?.color !== b.color)) looks[id] = b
    }
    if (Object.keys(looks).length) void ext.ask('tabGroupLooks', { looks }).catch(() => {})
  })
}
