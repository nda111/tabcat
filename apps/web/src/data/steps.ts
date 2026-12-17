// A change as small steps, as 1.x's sync had them (lib/sync.js), unchanged: what a 1.x server kept ({ v: 1, ops }) is read as it is.
// What changed is found by comparing the doc before with the doc after (so any way it changed counts), as these steps:
//   { o: 'add',  id, p, a, f }  a new node `id` (its own fields `f`; its children as adds of their own, after it) in parent `p`
//                               (null: a workspace), after sibling `a` (null: first; not there: last)
//   { o: 'move', id, p, a }     node `id` to parent `p`, after `a`
//   { o: 'set',  id, f }        some of node `id`'s own fields
//   { o: 'del',  id }           node `id`, with all in it
//   { o: 'trash+', e } / { o: 'trash-', id }  an entry of Recently deleted, in / out
//   { o: 'look', f }            settings
// A step that can't be done any more (its parent deleted meanwhile, say) is skipped, everywhere alike.
import { children, insertNode, KIDS, locate, LOOK_KEYS, moveNode, normalizeNode, removeNode, type Doc, type Node, type TrashEntry } from './model'

export type Step =
  | { o: 'add'; id: string; p: string | null; a: string | null; f: Record<string, unknown> }
  | { o: 'move'; id: string; p: string | null; a: string | null }
  | { o: 'set'; id: string; f: Record<string, unknown> }
  | { o: 'del'; id: string }
  | { o: 'trash+'; e: TrashEntry }
  | { o: 'trash-'; id: string }
  | { o: 'look'; f: Record<string, unknown> }
export type Body = { v: 1; ops: Step[] }

// each browser's own, never kept in step: whether a card (or folder) is open or shut here
export const LOCAL = ['collapsed']
/** A node's own fields, as a step has them */
export const own = (n: Node) => Object.fromEntries(Object.entries(n).filter(([k]) => !(KIDS as readonly string[]).includes(k) && k !== 'id' && !LOCAL.includes(k)))
export const same = (a: unknown, b: unknown) => a === b || JSON.stringify(a) === JSON.stringify(b)

type Flat = Map<string, { node: Node; parent: string | null; prev: string | null; index: number }>
function flatten(workspaces: Node[]): Flat {
  const m: Flat = new Map()
  const rec = (list: Node[], parent: string | null) => list.forEach((n, i) => {
    m.set(n.id, { node: n, parent, prev: i ? list[i - 1]!.id : null, index: i })
    const c = children(n)
    if (c) rec(c, n.id)
  })
  rec(workspaces, null)
  return m
}
// the longest run of `xs` already in increasing order (their indexes): to move as few as can be
function steady(xs: number[]) {
  const tails: number[] = [], prev = new Array<number>(xs.length)
  for (let i = 0; i < xs.length; i++) {
    let lo = 0, hi = tails.length
    while (lo < hi) { const mid = (lo + hi) >> 1; if (xs[tails[mid]!]! < xs[i]!) lo = mid + 1; else hi = mid }
    prev[i] = lo ? tails[lo - 1]! : -1
    tails[lo] = i
  }
  const keep = new Set<number>()
  for (let i = tails.length ? tails[tails.length - 1]! : -1; i >= 0; i = prev[i]!) keep.add(i)
  return keep
}

/** The steps that make doc `a` into doc `b` */
export function diff(a: Doc, b: Doc): Step[] {
  const ops: Step[] = []
  const A = flatten(a.workspaces), B = flatten(b.workspaces)
  const moved = new Set<string>()
  const lists = new Map<string, string[]>()
  for (const [id, x] of B) { const k = x.parent ?? ''; if (!lists.has(k)) lists.set(k, []); lists.get(k)!.push(id) }
  for (const [, ids] of lists) {
    const stay = ids.filter((id) => A.has(id) && A.get(id)!.parent === B.get(id)!.parent)
    const keep = steady(stay.map((id) => A.get(id)!.index))
    stay.forEach((id, i) => { if (!keep.has(i)) moved.add(id) })
  }
  const rec = (list: Node[], parent: string | null) => list.forEach((n, i) => {
    const after = i ? list[i - 1]!.id : null
    const was = A.get(n.id)
    if (!was) ops.push({ o: 'add', id: n.id, p: parent, a: after, f: own(n) })
    else if (was.node.type !== n.type) ops.push({ o: 'del', id: n.id }, { o: 'add', id: n.id, p: parent, a: after, f: own(n) })
    else {
      if (was.parent !== parent || moved.has(n.id)) ops.push({ o: 'move', id: n.id, p: parent, a: after })
      const f: Record<string, unknown> = {}
      for (const [k, v] of Object.entries(own(n))) if (!same(v, (was.node as Record<string, unknown>)[k])) f[k] = v
      // (a shared workspace's data come, in place of its placeholder: said, or the other dashboards open here would keep it hidden)
      if ((was.node as { stub?: boolean }).stub && !(n as { stub?: boolean }).stub) f.stub = false
      if (Object.keys(f).length) ops.push({ o: 'set', id: n.id, f })
    }
    const c = children(n)
    if (c) rec(c, n.id)
  })
  rec(b.workspaces, null)
  for (const [id, x] of A) if (!B.has(id) && !(x.parent && !B.has(x.parent))) ops.push({ o: 'del', id })
  const ta = new Set(a.trash.map((e) => e.id)), tb = new Set(b.trash.map((e) => e.id))
  for (const e of b.trash) if (!ta.has(e.id)) ops.push({ o: 'trash+', e })
  for (const e of a.trash) if (!tb.has(e.id)) ops.push({ o: 'trash-', id: e.id })
  const look: Record<string, unknown> = {}
  const la = a.look as Record<string, unknown>, lb = b.look as Record<string, unknown>
  for (const k of LOOK_KEYS) if (lb[k] !== la[k] && lb[k] !== undefined) look[k] = lb[k]
  if (Object.keys(look).length) ops.push({ o: 'look', f: look })
  return ops
}

const at = (list: Node[], after: string | null) => {
  if (after == null) return 0
  const i = list.findIndex((n) => n.id === after)
  return i < 0 ? list.length : i + 1
}
const listAt = (doc: Doc, p: string | null) => (p == null ? doc.workspaces as Node[] : children(locate(doc, p)?.node))

/** Does the steps to `doc`, in place */
export function apply(doc: Doc, ops: Step[]) {
  for (const op of ops || []) { try { step(doc, op) } catch { /* can't any more: skipped */ } }
  return doc
}
function step(doc: Doc, op: Step) {
  switch (op.o) {
    case 'add': {
      if (locate(doc, op.id)) { step(doc, { o: 'move', id: op.id, p: op.p, a: op.a }); step(doc, { o: 'set', id: op.id, f: op.f }); return }
      const list = listAt(doc, op.p)
      const node = list && normalizeNode({ ...op.f, id: op.id })
      if (!list || !node) return
      for (const k of KIDS) if (k in node) (node as Record<string, unknown>)[k] = []
      insertNode(doc, op.p, node, at(list, op.a))
      return
    }
    case 'move': {
      const list = listAt(doc, op.p)
      if (list && op.a !== op.id) moveNode(doc, op.id, op.p, at(list, op.a))
      return
    }
    case 'set': {
      const r = locate(doc, op.id)
      if (!r) return
      for (const [k, v] of Object.entries(op.f || {})) if (!(KIDS as readonly string[]).includes(k) && k !== 'id' && k !== 'type' && !LOCAL.includes(k)) (r.node as Record<string, unknown>)[k] = v
      return
    }
    case 'del': removeNode(doc, op.id); return
    case 'trash+':
      if (!op.e?.id || doc.trash.some((e) => e.id === op.e.id)) return
      doc.trash.push(op.e)
      doc.trash.sort((x, y) => (y.deletedAt || 0) - (x.deletedAt || 0))
      return
    case 'trash-': doc.trash = doc.trash.filter((e) => e.id !== op.id); return
    case 'look': {
      const f = op.f || {}
      doc.look = { ...doc.look, ...Object.fromEntries(LOOK_KEYS.filter((k) => k in f).map((k) => [k, f[k]])) }
      return
    }
  }
}

/** Lost, not deleted: `a` (what was synced) had workspaces and `b` keeps none of them, nor does Recently deleted: what's here was read
 *  empty, so sending it would delete everything everywhere */
export function lost(a: Doc | null, b: Doc) {
  if (!a?.workspaces.length) return false
  const here = new Set([...b.workspaces.map((w) => w.id), ...b.trash.map((e) => e.node?.id)])
  return a.workspaces.every((w) => !here.has(w.id))
}
export const body = (ops: Step[]): Body => ({ v: 1, ops })
export const opsOf = (b: unknown): Step[] => (b && typeof b === 'object' && (b as Body).v === 1 && Array.isArray((b as Body).ops) ? (b as Body).ops : [])
