// tabcat's shared workspaces (as 1.x had them): corecat's generic part (@corecat/client/share: the server's API, the per-share sync engines, the data shown
// and its parts, the shares and mailbox kept up to date) given tabcat's data. A workspace is the root that may be shared; the account's
// data keeps a stub for it ({ id, type: 'workspace', share }), what's shown has the share's workspace in its place (marked `share`).
// sync.ts keeps each part in step; here: what it is to tabcat, what may be changed, and sharing, leaving, deleting.
//
// Who may change what: a viewer changes nothing in a shared workspace (moving things in or out included); a card opened or shut is this
// browser's own and is allowed. A shared workspace isn't deleted as others are: left (anyone but its owner), or deleted for everyone by its
// owner (theirs goes to Recently deleted as a workspace of their own).
import { hub } from '@corecat/client'
import { createShareLive, shareApi, shares, type Role, type Shape } from '@corecat/client/share'
import { KIDS, locate, normalizeNode, type Doc, type Look, type Node, type Workspace } from './model'
import * as store from './store'
import { diff } from './steps'
import { trashEntry } from './actions'
import { addTrash } from './trash'

const strip = (w: Workspace): Workspace => { const { share: _s, stub: _p, ...own } = w; return own as Workspace }
/** The cards (and folders) open or shut here, kept as they were when a share's workspace is taken whole */
function carry(was: Workspace, next: Workspace): Workspace {
  const shut = new Map<string, boolean>()
  const rec = (n: Node) => { if ('collapsed' in n) shut.set(n.id, !!n.collapsed); for (const k of KIDS) for (const c of ((n as Record<string, unknown>)[k] as Node[] | undefined) ?? []) rec(c) }
  rec(was)
  const put = (n: Node) => { if (shut.has(n.id)) (n as { collapsed: boolean }).collapsed = shut.get(n.id)!; for (const k of KIDS) for (const c of ((n as Record<string, unknown>)[k] as Node[] | undefined) ?? []) put(c) }
  const out = structuredClone(next)
  put(out)
  return out
}

export const shape: Shape<Doc, Workspace> = {
  roots: (d) => d.workspaces,
  setRoots: (d, roots) => { d.workspaces = roots },
  id: (w) => w.id,
  share: (w) => (typeof w.share === 'string' && w.share ? w.share : undefined),
  isPlaceholder: (w) => !!w.stub,
  stub: (w) => ({ id: w.id, type: 'workspace', share: w.share } as Workspace),
  placeholder: (stub) => ({ ...(normalizeNode({ id: stub.id, type: 'workspace', share: stub.share }) as Workspace), stub: true }),
  own: strip,
  mark: (w, share) => ({ ...strip(w), share }),
  partOf: (root) => ({ workspaces: [root], trash: [], look: {} as Look }),
  rootOf: (part) => part.workspaces[0] ?? null,
  carry,
}
const split = shares(shape)
export const S = {
  ...split,
  /**
   * Share `id`'s data taken whole (root id `rootId`), in its place: where its stub or placeholder is, or where this account's own
   * workspace with that id is (shared from another browser, its mark not here yet); else last. Never in place of another share's
   * workspace with that id (see sync.ts onList, which keeps such a share out): then not put in at all.
   * (tabcat's fix of corecat's split.ts fill, which takes another share's root with that id as this one's place, and puts the
   * account's own root in twice; until corecat has it)
   */
  fill(d: Doc, id: string, rootId: string, data: Doc) {
    const root = shape.rootOf(data)
    if (!root) return
    const list = [...d.workspaces]
    const i = list.findIndex((w) => shape.share(w) === id || (w.id === rootId && !shape.share(w)))
    if (i < 0 && list.some((w) => w.id === rootId)) return
    const was = i >= 0 ? list[i]! : null
    let next = shape.mark(root, id)
    if (was && !shape.isPlaceholder(was)) next = carry(was, next)
    if (i >= 0) list[i] = next
    else list.push(next)
    d.workspaces = list
  },
}

export const api = shareApi('tabcat', (m, p, b, h) => hub.api(m, p, b, h))
/** The account's shares and mailbox, as this page shows them */
export const live = createShareLive(api)

/** What the account may do in share `id` (as the page last heard; the sync's list else) */
let syncRoles: () => ReadonlyMap<string, { role: Role }> = () => new Map()
export const setSyncRoles = (f: typeof syncRoles) => { syncRoles = f }
export function roleOf(id: string | undefined): Role | null {
  if (!id) return null
  return live.get().rows.find((r) => r.id === id)?.role ?? syncRoles().get(id)?.role ?? null
}
/** The workspace a node is in: shared, and this account may only view it */
export function readOnly(d: Doc, id: string) {
  const r = locate(d, id)
  const ws = (r ? (r.ancestors[0] ?? r.node) : null) as Workspace | null
  return !!ws && ws.type === 'workspace' && !!ws.share && roleOf(ws.share) === 'viewer'
}

// ---------- what may be changed ----------
type Notice = 'read-only' | 'shared-delete' | 'refused'
const notices = new Set<(n: Notice) => void>()
export const onShareNotice = (fn: (n: Notice) => void) => { notices.add(fn); return () => { notices.delete(fn) } }
const tell = (n: Notice) => { for (const f of notices) f(n) }
const FREE = new Set(['remote', 'view', 'share', 'tidy'])
store.guard((before, after, how) => {
  if (FREE.has(how.by)) return true
  const was = S.here(before)
  if (!was.size) return true
  const now = S.here(after)
  for (const [id] of was) {
    if (!now.has(id)) { tell('shared-delete'); return false } // (left or deleted for everyone only: see leave/deleteShared)
    if (roleOf(id) === 'viewer' && diff(S.part(before, id)!, S.part(after, id)!).length) { tell('read-only'); return false }
  }
  return true
})
/** A change refused by the server (this account a viewer now): its data was taken again */
export const refused = () => tell('refused')

// ---------- sharing, leaving, deleting ----------
/** Workspace `wsId` shared from now on (its owner this account): its share's id. Shared already: that one */
export async function shareWorkspace(wsId: string): Promise<string> {
  const w = store.current().workspaces.find((x) => x.id === wsId)
  if (!w) throw new Error('no such workspace')
  if (w.share) return w.share
  const r = await api.create(wsId, shape.partOf(strip(structuredClone(w))))
  await store.change((d) => { const x = d.workspaces.find((y) => y.id === wsId); if (!x) return false; x.share = r.id }, { by: 'share', label: 'share' })
  void live.refreshShares()
  return r.id
}
/** Leaving share `id` (anyone but its owner): gone from here */
export async function leave(id: string) {
  await api.drop(id)
  await store.change((d) => S.drop(d, id), { by: 'share', label: 'leave' })
  void live.refreshShares()
}
/** Its owner deleting share `id`, for everyone: their workspace into Recently deleted, a workspace of their own */
export async function deleteShared(id: string) {
  await api.drop(id)
  await store.change((d) => {
    const w = d.workspaces.find((x) => x.share === id)
    if (!w) return false
    const e = trashEntry(d, w.id)
    S.drop(d, id)
    if (e) { e.node = strip(e.node as Workspace); addTrash(d, [e]) }
  }, { by: 'share', label: 'delete-shared' })
  void live.refreshShares()
}

export function startShareLive() { live.start() }
export type { Role }
