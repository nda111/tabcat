// What's in this browser and never reached the server. Before 2.1, what was changed before the hub had answered (what the extension had
// saved with the dashboard closed, above all) was never sent, though it said "synced" (sync.ts, EARLY: no more). Here it's found, once for
// each account in each browser, offered in a list (ui/Missed.tsx), and only what the person picks is sent.
//
// Found before the engine first starts, as what it starts with may take such a thing away (a browser closed so long that it takes the
// account's whole copy). What's here and not on the server was either never there, or was deleted in another browser while a change
// missed here (a move, say) kept it. Which, only the server's record tells: every change since the first copy of the account's data, if it
// still has them all (`sure`). After some 500 changes it has a later copy in the first one's place, and later lets the old changes go:
// what it can still say was deleted isn't offered, and the rest is marked as not sure, for the person to say. (Not found: what this
// browser's own whole copy took to the server meanwhile, which browsers open then never heard of; a change missed to what the server
// knows, a name or a move.)
//
// Kept for the account it's of ('missed:<account>' in IndexedDB), never shown to another: what's still on the board as a note of it (`here`),
// what's gone from it (the whole copy taken, signed out elsewhere with nothing asked) with all it needs to be put back.
import * as conn from './hub'
import * as idb from './idb'
import { ACCEPTS, children, insertNode, locate, normalizeNode, removeNode, type Doc, type Kind, type Node, type Workspace } from './model'
import { S } from './shares'
import { apply, opsOf, own, type Body, type Step } from './steps'
import * as store from './store'

type Step1 = { id: string; type: Kind; name: string; symbol?: string }
export type Missed = {
  id: string
  /** the shared workspace's share it's in (null: the account's own) */
  scope: string | null
  /** never on the server, for certain */
  sure: boolean
  /** itself, nothing in it (what's missed of that is listed by itself) */
  node: Node
  /** what it's in, from the workspace down; the one before it there */
  trail: Step1[]
  after: string | null
  here: boolean
  /** said no to: not asked about again */
  later?: boolean
}
type Rec = { scopes: string[]; items: Missed[]; letGo?: number }
const KEY = (account: string) => `missed:${account}`
const OWN = '' // (the account's own, in `scopes`)

// ---------- kept, and told to the page (and the other dashboards here) ----------
let account = '', rec: Rec = { scopes: [], items: [] }
const listeners = new Set<() => void>()
const tell = () => { for (const l of listeners) l() }
const channel = typeof BroadcastChannel === 'function' ? new BroadcastChannel('tabcat:missed') : null
const NONE: Rec = { scopes: [], items: [] }
async function load(of: string) { account = of; rec = (await idb.get<Rec>(KEY(of))) ?? NONE; tell() }
channel?.addEventListener('message', ({ data }: MessageEvent<{ account: string }>) => void load(data.account))
async function save(fn: (r: Rec) => Rec) {
  const of = account
  rec = fn(rec)
  tell()
  await idb.update<Rec>(KEY(of), (r) => fn(r ?? NONE))
  channel?.postMessage({ account: of })
}
export const onMissed = (fn: () => void) => { listeners.add(fn); return () => { listeners.delete(fn) } }
export const record = () => rec
/** What there is to show: deleted here since, not; a shared workspace's, while the account's in it */
export function listed(r: Rec, d: Doc): Missed[] {
  if (!r.items.length) return []
  const here = new Set<string>()
  walk(d.workspaces, (n) => here.add(n.id))
  return r.items.filter((x) => (!x.here || here.has(x.id)) && (!x.scope || d.workspaces.some((w) => w.share === x.scope && !w.stub)))
}

// ---------- looking ----------
function walk(list: Node[], fn: (n: Node, trail: Node[], before: Node | null) => void, trail: Node[] = []) {
  list.forEach((n, i) => { fn(n, trail, list[i - 1] ?? null); const c = children(n); if (c) walk(c, fn, [...trail, n]) })
}
const idsIn = (n: Node, into: Set<string>) => walk([n], (x) => into.add(x.id))
const bare = (n: Node): Node => normalizeNode({ ...n, categories: [], groups: [], items: [] })!
const stepOf = (n: Node): Step1 => ({ id: n.id, type: n.type, name: 'name' in n ? n.name : '', ...('symbol' in n && n.symbol ? { symbol: n.symbol as string } : {}) })

type Ops = { seq: number; body: Body }[]
type State = { snapshot: { seq: number; body: Doc } | null; ops: Ops; head: number }
/** How many changes the server keeps past its latest copy (corecat's SYNC_KEEP_OPS): how far back it can be asked */
const KEPT_PAST = 5000
async function opsAfter(base: string, after: number, until: number): Promise<Ops | null> {
  const out: Ops = []
  for (let at = after; at < until;) {
    const r = await conn.api<{ ops?: Ops; reload?: boolean; more?: boolean }>('GET', `${base}/ops?after=${at}`)
    if (r.reload || !r.ops) return null
    out.push(...r.ops)
    if (!r.more || !r.ops.length) break
    at = r.ops.at(-1)!.seq
  }
  return out
}
const basePath = (scope: string | null) => `/api/tabcat/sync${scope ? `/shares/${scope}` : ''}`

/** What the server has of it now (`on`), all it ever had as far as it can say (`had`), and whether that's everything (`sure`) */
async function onServer(scope: string | null, pending: Body[]) {
  const there = await conn.api<State>('GET', `${basePath(scope)}/state`)
  const doc = store.docFrom(there.snapshot?.body ?? { workspaces: [] })
  const had = new Set<string>()
  const trashed = (d: Pick<Doc, 'trash'>) => { for (const e of d.trash) if (e.node) idsIn(e.node, had) }
  walk(doc.workspaces, (n) => had.add(n.id))
  trashed(doc)
  const go = (steps: Step[]) => {
    for (const s of steps) {
      apply(doc, [s])
      if (s.o === 'add' && locate(doc, s.id)) had.add(s.id)
      if (s.o === 'trash+' && s.e?.node) idsIn(s.e.node, had)
    }
  }
  for (const o of there.ops) go(opsOf(o.body))
  for (const b of pending) go(opsOf(b))
  const on = new Set<string>()
  walk(doc.workspaces, (n) => on.add(n.id))
  return { there, on, had, sure: !there.snapshot || there.snapshot.seq === 0 }
}
/** What the changes before its copy, as many as it still has, say was deleted */
async function deletedBefore(scope: string | null, there: State) {
  const gone = new Set<string>(), upTo = there.snapshot?.seq ?? 0
  for (const o of (await opsAfter(basePath(scope), Math.max(0, upTo - KEPT_PAST), upTo)) ?? []) for (const s of opsOf(o.body)) {
    if (s.o === 'del') gone.add(s.id)
    if (s.o === 'trash+' && s.e?.node) idsIn(s.e.node, gone)
  }
  return gone
}

type Pending = { pending: { body: Body }[] }
async function find(scope: string | null, mine: Doc, kept: Pending): Promise<Missed[]> {
  const { there, on, had, sure } = await onServer(scope, kept.pending.map((p) => p.body))
  // (as it is here now: the server's changes not here yet may take one away with what it's in, and it's missed all the same: guarded)
  const out: Missed[] = []
  walk(mine.workspaces, (n, trail, before) => {
    if (!on.has(n.id) && !had.has(n.id)) out.push({ id: n.id, scope, sure, node: bare(n), trail: trail.map(stepOf), after: before?.id ?? null, here: true })
  })
  if (!out.length || sure) return out
  const gone = await deletedBefore(scope, there)
  return out.filter((x) => !gone.has(x.id))
}

/** The account's data here looked through, if it never was (before its engine starts) */
export async function look(of: string, mine: () => Doc, kept: Pending) {
  await load(of)
  if (rec.scopes.includes(OWN)) return
  const found = await find(null, mine(), kept)
  await save((r) => ({ ...r, scopes: [...r.scopes, OWN], items: [...r.items.filter((x) => x.scope || !found.some((f) => f.id === x.id)), ...found] }))
}
/** A shared workspace's, the same (one the account may only view: nothing it could send) */
export async function lookShare(share: string, mine: Doc, kept: Pending) {
  if (rec.scopes.includes(share)) return
  const found = await find(share, mine, kept)
  await save((r) => ({ ...r, scopes: [...r.scopes, share], items: [...r.items.filter((x) => x.scope !== share), ...found] }))
}
/** An account's data just taken from the server, or given to it, whole: nothing of it missed */
export async function nothingMissed(of: string) {
  await load(of)
  if (!rec.scopes.includes(OWN)) await save((r) => ({ ...r, scopes: [...r.scopes, OWN] }))
}

// ---------- nothing of it lost meanwhile ----------
function refreshed(x: Missed, d: Doc): Missed | null {
  const r = locate(d, x.id)
  return r ? { ...x, node: bare(r.node), trail: r.ancestors.map(stepOf), after: r.list[r.index - 1]?.id ?? null } : null
}
/** The server's change `f` done on the doc: what's missed and goes with it is kept to be put back */
export function guarded(d: Doc, f: (d: Doc) => void) {
  if (!rec.items.some((x) => x.here)) return f(d)
  const was = rec.items.map((x) => (x.here ? refreshed(x, d) : null)).filter((x) => x !== null)
  f(d)
  const gone = new Map(was.filter((x) => !locate(d, x.id)).map((x) => [x.id, { ...x, here: false }]))
  if (gone.size) void save((r) => ({ ...r, items: r.items.map((x) => gone.get(x.id) ?? x) }))
}
/** The doc as it may be sent whole: without what's missed (it's the person's to say). What holds something the server knows stays */
export function without(d: Doc): Doc {
  const gone = new Set(rec.items.filter((x) => x.here).map((x) => x.id))
  if (gone.size) {
    const all = (n: Node): boolean => gone.has(n.id) && (children(n) ?? []).every(all)
    const go = (list: Node[]) => { for (let i = list.length - 1; i >= 0; i--) { if (all(list[i]!)) list.splice(i, 1); else go(children(list[i]!) ?? []) } }
    go(d.workspaces)
  }
  return d
}
/** Signed out, `d` the data of account `of` as it's cleared: what's missed kept for it alone, unless the person said to go on without */
export async function signedOut(of: string, d: Doc | null) {
  const r = await idb.get<Rec>(KEY(of))
  if (!r) return
  const on = r.letGo && Date.now() - r.letGo < 120_000 ? [] : r.items.map((x) => {
    const now = x.here ? (d && refreshed(x, d)) : x
    return now && { ...now, here: false }
  }).filter((x) => x !== null)
  if (on.length) await idb.set(KEY(of), { scopes: [], items: on } satisfies Rec)
  else await idb.del(KEY(of))
  if (of === account) { account = ''; rec = NONE; tell() }
  channel?.postMessage({ account: of })
}
/** Said to go on without them, as the account's let go of (false: it wasn't after all) */
export const letGo = (yes: boolean) => save((r) => ({ ...r, letGo: yes ? Date.now() : undefined }))

// ---------- the person's word ----------
/** Where one will go: as it is here, or, its place not on the server, the nearest that is; null: nowhere */
export type Place = { parent: string | null; path: Step1[]; moved: boolean }
export type Server = Map<string, Set<string>>
/** What the server has now, for the list as it opens; items it has after all are let go */
export async function ask(): Promise<Server> {
  const out: Server = new Map()
  for (const scope of new Set(rec.items.map((x) => x.scope))) {
    const { on } = await onServer(scope, [])
    out.set(scope ?? OWN, on)
  }
  if (rec.items.some((x) => out.get(x.scope ?? OWN)!.has(x.id))) await save((r) => ({ ...r, items: r.items.filter((x) => !out.get(x.scope ?? OWN)?.has(x.id)) }))
  return out
}
const first = (n: Node | undefined, type: Kind, ok: (id: string) => boolean): Node[] | null => {
  if (!n || !ok(n.id)) return null
  if (ACCEPTS[n.type].includes(type)) return [n]
  for (const c of children(n) ?? []) { const r = first(c, type, ok); if (r) return [n, ...r] }
  return null
}
export function placeOf(x: Missed, d: Doc, server: Server | null, items: Missed[]): Place | null {
  const going = new Set(items.filter((i) => i.scope === x.scope).map((i) => i.id)), on = server?.get(x.scope ?? OWN)
  const ok = (id: string) => going.has(id) || !on || on.has(id)
  const r = x.here ? locate(d, x.id) : null
  const trail = r ? r.ancestors.map(stepOf) : x.trail
  const parent = trail.at(-1)
  // (all it's in is there, or goes along)
  if (trail.every((t) => ok(t.id) && (locate(d, t.id) || going.has(t.id)))) return { parent: parent?.id ?? null, path: trail, moved: false }
  const inScope = d.workspaces.filter((w) => !w.stub && (w.share ?? null) === x.scope)
  for (const t of [...trail].reverse()) {
    const at = locate(d, t.id)
    const down = at && first(at.node, x.node.type, ok)
    if (down) return { parent: down.at(-1)!.id, path: [...at.ancestors, ...down].map(stepOf), moved: true }
  }
  if (x.node.type === 'workspace') return x.scope ? null : { parent: null, path: [], moved: false }
  for (const w of inScope) { const down = first(w, x.node.type, ok); if (down) return { parent: down.at(-1)!.id, path: down.map(stepOf), moved: true } }
  return null
}

let pass: (parts: { share: string | null; body: Body }[]) => void = () => {}
/** (sync.ts: how a change gets to the server from any dashboard) */
export const setPass = (fn: typeof pass) => { pass = fn }

/** These sent, with what they're in that was missed too, and put back here if they were gone; the others in `shown` not asked about again.
 *  How many were sent */
export async function sendThese(ids: Set<string>, shown: Missed[], server: Server): Promise<number> {
  const all = new Map(rec.items.map((x) => [x.id, x])), want = new Map<string, Missed>()
  const d0 = store.current()
  for (const id of ids) {
    const x = all.get(id)
    if (!x) continue
    const trail = (x.here && locate(d0, id)?.ancestors.map((n) => n.id)) || x.trail.map((t) => t.id)
    for (const t of trail) if (all.has(t)) want.set(t, all.get(t)!)
    want.set(id, x)
  }
  const list = [...want.values()].sort((a, b) => a.trail.length - b.trail.length), sent = new Set<string>()
  await store.change((d) => {
    for (const x of list) {
      const to = placeOf(x, d, server, list), at = locate(d, x.id)
      if (!to || (at && !to.moved)) { if (at && to) sent.add(x.id); continue }
      const node = at ? removeNode(d, x.id)! : bare(x.node)
      const kids = to.parent === null ? d.workspaces : children(locate(d, to.parent)?.node) ?? []
      const i = x.after && !to.moved ? kids.findIndex((n) => n.id === x.after) : -1
      if (insertNode(d, to.parent, node, i >= 0 ? i + 1 : null)) sent.add(x.id)
      else if (at) insertNode(d, at.parent?.id ?? null, node, at.index)
    }
  }, { by: 'remote' })
  // (as the server's to have them: each put after the nearest before it that it has, or gets)
  const now = store.current(), parts = new Map<string | null, Step[]>()
  walk(now.workspaces, (n) => {
    const x = sent.has(n.id) ? want.get(n.id) : null
    if (!x) return
    const r = locate(now, n.id)!, on = server.get(x.scope ?? OWN)!
    const before = r.list.slice(0, r.index).reverse().find((b) => on.has(b.id) || sent.has(b.id))
    if (!parts.has(x.scope)) parts.set(x.scope, [])
    parts.get(x.scope)!.push({ o: 'add', id: n.id, p: r.parent?.id ?? null, a: before?.id ?? null, f: own(n) })
  })
  if (parts.size) pass([...parts].map(([share, ops]) => ({ share, body: { v: 1, ops } })))
  const rest = new Set(shown.map((x) => x.id))
  await save((r) => ({ ...r, items: r.items.filter((x) => !sent.has(x.id)).map((x) => (rest.has(x.id) ? { ...x, later: true } : x)) }))
  return [...ids].filter((id) => sent.has(id)).length
}
export const notNow = (shown: Missed[]) => { const ids = new Set(shown.map((x) => x.id)); return save((r) => ({ ...r, items: r.items.map((x) => (ids.has(x.id) ? { ...x, later: true } : x)) })) }

/** The rows of the list: the links, and what was missed with no missed link in it (an empty group, say); the rest goes along with them */
export const rows = (items: Missed[]) => { const inside = new Set(items.flatMap((x) => x.trail.map((t) => t.id))); return items.filter((x) => x.node.type === 'link' || !inside.has(x.id)) }

/** Them as a data file has workspaces: each in what it was in */
export function asWorkspaces(items: Missed[], d: Doc): Workspace[] {
  const out: Doc = { workspaces: [], trash: [], look: d.look }
  const put = (t: Node, parent: string | null) => { if (!locate(out, t.id)) insertNode(out, parent, t) }
  for (const x of [...items].sort((a, b) => a.trail.length - b.trail.length)) {
    x.trail.forEach((t, i) => put(bare(locate(d, t.id)?.node ?? normalizeNode(t)!), x.trail[i - 1]?.id ?? null))
    put(bare((x.here && locate(d, x.id)?.node) || x.node), x.trail.at(-1)?.id ?? null)
  }
  for (const w of out.workspaces) { delete w.share; delete w.stub }
  return out.workspaces
}
/** The shared workspace's own part, with its changes' place (sync.ts) */
export const partOf = (d: Doc, share: string) => S.part(d, share)
