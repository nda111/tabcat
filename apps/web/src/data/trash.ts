// Recently deleted (1.x's, now in the doc: doc.trash, kept in step like the rest): what was deleted from the board, kept 30 days to be
// put back one by one, or deleted for good. Newest first, each { id, node, parentId, index, trail, deletedAt }. An entry whose node is
// on the board again (an undo put it back) isn't listed but stays, so undoing that brings it back to the list; deleted again, a new
// entry replaces it.
import { ACCEPTS, children, ensureGroup, insertNode, locate, type Doc, type Node, type TrashEntry } from './model'
import { change } from './store'

export const TRASH_DAYS = 30
const since = () => Date.now() - TRASH_DAYS * 864e5
/** When it's gone for good */
export const goes = (e: TrashEntry) => e.deletedAt + TRASH_DAYS * 864e5
/** How many days till then, as a person counts them by their own clock's dates: 0, some time today */
export function daysLeft(e: TrashEntry, now = Date.now()) {
  const day = (at: number) => { const d = new Date(at); return Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5 }
  return Math.max(0, day(goes(e)) - day(now))
}

/** Entries in (newest first): one inside another deleted at the same time is in that one already; one of a node deleted before, replaced */
export function addTrash(d: Doc, entries: TrashEntry[]) {
  const ids = new Set(entries.map((e) => e.node.id))
  const add = entries.filter((e) => !e.trail.some((a) => ids.has(a.id)))
  const again = new Set(add.map((e) => e.node.id))
  d.trash = [...add.reverse(), ...d.trash.filter((e) => !again.has(e.node.id))]
}

/** What's listed: not on the board again, not older than 30 days, newest first */
export const listed = (d: Doc) => d.trash.filter((e) => e.deletedAt >= since() && !locate(d, e.node.id))

/** Older than 30 days: gone (on starting; not an undo step) */
export const tidyTrash = () => change((d) => {
  const keep = d.trash.filter((e) => e.deletedAt >= since())
  if (keep.length === d.trash.length) return false
  d.trash = keep
}, { by: 'tidy' })

// Back in its place; that gone, into the nearest of its old ancestors still there (into its first group, say, for a link whose group is
// gone, keeping it in its workspace); failing all of them, the first group (the Inbox), category or workspace there is.
function putBack(d: Doc, e: TrashEntry) {
  const node = structuredClone(e.node) as Node
  if (insertNode(d, e.parentId, node, e.index)) return true
  const into = (n: Node | undefined): Node | null => {
    for (let c: Node | undefined = n; c; c = children(c)?.[0]) if (ACCEPTS[c.type].includes(node.type)) return c
    return null
  }
  for (const a of e.trail.slice(0, -1).reverse()) {
    const r = locate(d, a.id)
    const at = r && into(r.node)
    if (at && insertNode(d, at.id, node, at.id === a.id ? null : 0)) return true
  }
  if (node.type === 'workspace') return insertNode(d, null, node, e.index)
  ensureGroup(d, null)
  const at = into(d.workspaces[0])
  return !!at && insertNode(d, at.id, node, 0)
}

/** Entry `id` back on the board (an undo step); the node's id, or null */
export const restore = (id: string) => change((d) => {
  const e = d.trash.find((x) => x.id === id)
  if (!e || locate(d, e.node.id) || !putBack(d, e)) return false
  return e.node.id
}, { by: 'user', label: 'restore' }) as Promise<string | false>

/** Entry `id` deleted for good, or every one (no id) */
export const forget = (id?: string) => change((d) => {
  const keep = id == null ? d.trash.filter((e) => locate(d, e.node.id)) : d.trash.filter((e) => e.id !== id)
  if (keep.length === d.trash.length) return false
  d.trash = keep
}, { by: 'user', label: 'forget' })
