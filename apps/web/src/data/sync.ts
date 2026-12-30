// The doc kept the same in each of the account's browsers, through the server (the hub: hub.ts), by @corecat/client's sync engine
// (createSync): each change made here is sent as 1.x sent it ({ v: 1, ops }: steps.ts), the others' are applied here in the server's order.
//
// One dashboard per browser talks to the server: the one holding the Web Lock 'tabcat:sync' (the first opened; it passes on as that one
// closes). It sends the changes made in it and those made in the others here (which reach it through store.ts's BroadcastChannel, `peer`);
// the server's changes it applies reach the others the same way. The others only show how it's going (told on BroadcastChannel
// 'tabcat:sync'). Not sent: the server's own changes (`remote`) and what only this browser sees (`view`).
//
// The first time this browser is connected to an account (or to another account than before), its data and the account's are put
// together as the user chooses (04_v2_decisions.md section 2, ui/FirstConnect.tsx): the account has none, it starts with this browser's;
// this browser has none (the untouched starter doc), it takes the account's; both have some: asked (import, don't import, merge, replace).
// What a choice could lose is kept aside here (Settings: KeptData in ui/FirstConnect.tsx), and each is one undo step; before "replace",
// the account's data is saved on the server too (corecat's /sync/saved: Settings, SavedOnServer).
//
// A change is never only in this page's memory, nor missed, before the server has it: each dashboard hears its own from the moment it
// opens. The one that talks to the server gives them to the engine, which keeps what it hasn't sent. Any other (none talks to the server
// yet, the hub not having answered, say), or that one while its engine starts, writes them down in this browser first (EARLY), under the
// account whose data this is; the one that talks to the server takes them from there, and only then are they struck off. (Before 2.1
// what was changed, or put in from the extension, before the hub had answered stayed in that browser, never sent.)
//
// Guard (1.x's data-wipe incident, 2026-11-12): a change that leaves none of the workspaces there were, nor puts them in Recently deleted
// (steps.ts lost(): the data read empty), is never sent; the account's copy is taken again in its place. A whole copy with nothing in it
// is never sent either. Only "replace the account's data", asked twice, may send what takes every workspace away.
//
// Shared workspaces (shares.ts, @corecat/client/share): the account's data keeps a stub for each; each share's data is kept in step by an
// engine of its own (corecat's createShareStreams), started once the account's is. A change made here is split: the account's part (stubs in place of the
// shared workspaces) to the account's engine, each shared workspace's to its share's; the server's changes to each part are done on that
// part alone, the rest of what's shown kept as it is.
//
// Signed out (the hub saying so: there, and no server; 36_sign_out_clears.md): the account's data leaves this browser (not put aside:
// anyone at it could read it), every copy of it (each account's space, the shares' kept data, the undo history, what was kept aside of
// the account's); the changes it made here and hadn't sent are kept under its id (corecat's Kept.held) and sent when that account signs in
// again, never to another. What's made then is this browser's own, as before it was ever connected (the next sign-in asks about it). The
// hub not reached (offline) is not a sign-out: nothing is cleared.
import { createSync, SyncError, type Kept } from '@corecat/client/sync'
import { createAside, type Aside as AsideOf } from '@corecat/client/aside'
import { createShareStreams, type ShareRef } from '@corecat/client/share'
import { refused, S, setSyncRoles, startShareLive } from './shares'
import { counts, defaultDoc, makeCategory, makeWorkspace, uid, KIDS, type Category, type Doc, type Group, type Item, type Node, type Workspace } from './model'
import * as idb from './idb'
import * as store from './store'
import { apply, body, diff, lost, opsOf, type Body, type Step } from './steps'
import * as conn from './hub'
import { toast } from 'sonner'
import { currentLang, t } from '../i18n'
import { startDevices, uploadSoon } from './devices'
import { forget } from './history'
import { alone, lateIn } from './legacy'
import * as missed from './missed'

const KEPT = 'sync:kept' // the engine's: whose data this is, how far it's caught up, what's not sent yet
const ASIDE = 'sync:aside' // data kept aside at the first connect, for Settings (corecat's createAside keeps it here)
const PRISTINE = 'pristine' // (boot.ts's: the starter doc, untouched)
export const REPLACE = 'replace-account' // (the undo step's label: the only change that may take every workspace away)

type State = { snapshot: { seq: number; body: Doc } | null; ops: { seq: number; id: string; body: Body }[]; head: number }
type Engine = ReturnType<typeof createSync<Doc, Body>>

// ---------- the engine, and how the doc is to it ----------
// (the server's changes go through store.change, which takes its turn: a whole copy asked for meanwhile has them too, made on a copy)
const coming: ((d: Doc) => void)[] = []
function remote(f: (d: Doc) => void) {
  coming.push(f)
  void store.change((d) => { coming.shift(); missed.guarded(d, f) }, { by: 'remote' })
}
/** What's shown, with the server's changes on their way to it done too */
const shown = () => { const d = structuredClone(store.current()); for (const f of coming) f(d); return d }
// (the account's part: each shared workspace a stub)
const local = {
  copy(): Doc {
    const d = S.personal(missed.without(shown()))
    if (!d.workspaces.length && !d.trash.length) throw new Error('an empty doc is never sent as a whole copy')
    return d
  },
  replace(copy: Doc | null) { // (none there: what's here stays)
    if (!copy) return
    const next = store.docFrom(copy)
    remote((d) => { d.workspaces = S.rejoin(structuredClone(next.workspaces), d); d.trash = structuredClone(next.trash); d.look = structuredClone(next.look) })
  },
  apply(changes: Body[]) { remote((d) => S.withPersonal(d, (p) => { for (const c of changes) apply(p, opsOf(c)) })) },
  empty: () => false, // (never asked: the first connect is done here, before the engine starts)
  clear: () => clearHere(), // (signed out: see signedOut below)
}

// ---------- the shared workspaces: an engine each (corecat's createShareStreams) ----------
const shareStreams = createShareStreams<Doc, Body>({
  app: 'tabcat',
  local: (ref: ShareRef) => ({
    copy(): Doc {
      const p = S.part(missed.without(shown()), ref.id)
      if (!p) throw new Error('that shared workspace is not here')
      return p
    },
    replace(copy: Doc | null) { if (copy) { const next = store.docFrom(copy); remote((d) => S.fill(d, ref.id, ref.root, next)) } },
    apply(changes: Body[]) { remote((d) => { S.withPart(d, ref.id, (p) => { for (const c of changes) apply(p, opsOf(c)) }) }) },
    empty: () => false,
  }),
  keep: (id: string) => ({
    load: () => idb.get<Kept<Body>>(`share:${id}:kept`),
    save: (k: Kept<Body>) => idb.set(`share:${id}:kept`, k),
    drop: () => idb.del(`share:${id}:kept`),
  }),
  list: { load: () => idb.get<{ account: string; refs: ShareRef[] }>('shares:list'), save: (v) => idb.set('shares:list', v) },
  // (newly in: a place for each, last in the list (the account's, kept in step, as any workspace's place); let go: taken away)
  onList: async (refs, { joined, gone }) => {
    const again: string[] = [] // (shares known before whose place here was lost: taken again from the server, to fill it)
    await store.change((d) => {
      const was = JSON.stringify(d.workspaces.map((w) => [w.id, w.share ?? null]))
      // (a share gone whose workspace is now another listed share's (the same workspace shared anew): marked anew where it is, its data
      // taken again, rather than taken away and the other never put in)
      for (const g of gone) {
        const next = refs.find((r) => r.root === g.root && !d.workspaces.some((w) => w.share === r.id))
        const w = d.workspaces.find((x) => x.share === g.id)
        if (next && w) { w.share = next.id; again.push(next.id) }
      }
      for (const r of gone) S.drop(d, r.id)
      S.keepOnly(d, new Set(refs.map((r) => r.id)))
      // (each share listed, not only those new: one known before may have lost its place here)
      for (const r of refs) {
        const at = d.workspaces.find((w) => w.share === r.id)
        // (its place there, but empty (a placeholder) though the share was known before: its data was never put in (kept out a moment,
        // say, as another share's had its id), and the engine thinks it has it: taken again)
        if (at) { if ((at as { stub?: boolean }).stub && !joined.some((j) => j.id === r.id)) again.push(r.id); continue }
        // (a workspace with the same id here already, shared as another share: the same workspace shared twice (a copy of it in another
        // account, shared from there). Not shown: its ids would be this one's too, and a change to one would land in the other.
        // Told, once.)
        const taken = d.workspaces.find((w) => w.id === r.root && w.share && w.share !== r.id)
        if (taken) { clash(r.id, taken.name); continue }
        // (this account's own workspace, shared from another browser, its mark not here yet: marked where it is, not put in again.
        // Put in again, it was there twice, one id for both)
        const own = d.workspaces.find((w) => w.id === r.root)
        if (own) { own.share = r.id; continue }
        d.workspaces.push(S.rejoin([{ id: r.root, type: 'workspace', share: r.id } as Doc['workspaces'][number]], d)[0]!)
        if (!joined.some((j) => j.id === r.id)) again.push(r.id)
      }
      // (nothing changed: no change. Ids and marks both: a mark changed in place is a change)
      if (JSON.stringify(d.workspaces.map((w) => [w.id, w.share ?? null])) === was) return false
    }, { by: 'share', label: 'shares' })
    // (each taken again from the server, the account's unsent changes put back over it)
    for (const id of again) await shareStreams.retake(id)
  },
  onRefused: () => refused(),
})
setSyncRoles(() => shareStreams.refs)
/** A share not shown because its workspace is here already as another share's (see onList): told once in this browser */
function clash(share: string, name: string) {
  const key = `share:clash:${share}`
  if (localStorage.getItem(key)) return
  localStorage.setItem(key, '1')
  queueMicrotask(() => toast.warning(t('shareClash', { name }), { duration: 12000 }))
}

const keep = {
  load: () => idb.get<Kept<Body>>(KEPT),
  save: (k: Kept<Body>) => idb.set(KEPT, k),
}
type Held = NonNullable<Kept<Body>['held']>
/** What's kept for each account that was signed out here (or switched from): its held changes, and those it hadn't sent yet */
function heldOf(k: Kept<Body> | null | undefined): Held {
  const out: Held = { ...k?.held }
  if (k?.account && k.pending.length) out[k.account] = [...(out[k.account] ?? []), ...k.pending]
  return out
}
function joinHeld(a: Held, b: Held): Held {
  const out: Held = { ...a }
  for (const [who, ops] of Object.entries(b)) out[who] = [...(out[who] ?? []), ...ops]
  return out
}
/** What's kept as no account's (a browser never connected, or signed out), with what's held for each account */
const noOnes = (held: Held): Kept<Body> => ({ account: '', seq: 0, copied: 0, pending: [], ...(Object.keys(held).length ? { held } : {}) })

let engine: Engine | null = null
let engineUser = 0
/** Where a change made here goes: 'idle' (no engine running: into what's kept, for when it starts), 'starting' (held a moment), 'ready' */
let phase: 'idle' | 'starting' | 'ready' = 'idle'
let queue: Promise<unknown> = Promise.resolve()

function send(b: Body) {
  if (phase === 'ready' && engine) return engine.change(b)
  if (phase === 'starting') return keepEarly([{ share: null, body: b }])
  queue = queue.then(async () => {
    const k = await keep.load()
    if (!k?.account) return // (never connected: the first connect takes the whole doc)
    k.pending.push({ id: crypto.randomUUID(), body: b })
    await keep.save(k)
  }).catch(console.error)
}
/** What was sent to `send` is kept */
async function queued() { for (let q; q !== queue;) { q = queue; await q } }

// ---------- changes written down till they can be handed on (see the top) ----------
type Part = { share: string | null; body: Body } // (the account's own, or a shared workspace's)
type Early = { id: string; account: string; parts: Part[] }
const EARLY = 'sync:early'
let writing: Promise<unknown> = Promise.resolve(), writes = 0
/** Some may be written down still (here, or by another dashboard): what's changed here goes after them, never past them */
let backlog = true
function keepEarly(parts: Part[]) {
  backlog = true
  writes++
  if (conn.state().sync === 'synced') conn.setSyncStatus('sending')
  writing = writing.then(async () => {
    if (!leader && await oldLeads()) return void channel?.postMessage({ ask: true }) // (it heard the change itself, and sends it)
    const account = (await keep.load())?.account
    if (account) await idb.update<Early[]>(EARLY, (l) => [...(l ?? []), { id: crypto.randomUUID(), account, parts }]) // (none: the first connect takes the whole doc)
  }).catch(console.error).then(() => {
    writes--
    if (leader) void handOn(); else channel?.postMessage({ early: true })
  })
}
/** The dashboard that talks to the server is one from before 2.1, still open: it hears the others' changes and takes none written down.
 *  (One since holds both locks: see startSync) */
async function oldLeads() {
  const { held = [] } = (await navigator.locks?.query?.()) ?? {}
  const l = held.find((x) => x.name === 'tabcat:sync')
  return !!l && !held.some((x) => x.name === LEADS && x.clientId === l.clientId)
}
const LEADS = 'tabcat:sync:2.1'

/** A share's change: to its engine; none running, into what's kept for it */
let sharing: Promise<unknown> = Promise.resolve()
function toShare(account: string, id: string, b: Body) {
  return sharing = sharing.then(() => {
    if (shareStreams.running) return shareStreams.change(id, b)
    const op = { id: crypto.randomUUID(), body: b }
    // (its data not taken by this account yet: held for it, put over the server's as its engine begins)
    return idb.update<Kept<Body>>(`share:${id}:kept`, (k) => k?.account === account ? { ...k, pending: [...k.pending, op] }
      : { ...(k ?? noOnes({})), held: { ...k?.held, [account]: [...(k?.held?.[account] ?? []), op] } })
  }).catch(console.error)
}

/** What's written down for the account whose data is here, handed on (to `to`, an engine let go of; else as `send` does), then struck off */
async function handAll(to?: Engine) {
  for (;;) {
    const account = to ? to.kept.account : (await keep.load())?.account
    const all = account ? (await idb.get<Early[]>(EARLY))?.filter((e) => e.account === account) ?? [] : []
    if (!all.length) return
    const own = all.flatMap((e) => e.parts.filter((p) => !p.share).map((p) => p.body))
    if (own.length) { if (to) to.change(...own); else own.forEach(send) }
    for (const e of all) for (const p of e.parts) if (p.share) await toShare(account!, p.share, p.body)
    await queued()
    await sleep(0) // (the engine's own keeping of them goes first: IndexedDB does the writes in the order they're asked for)
    await strike(all)
  }
}
const strike = (l: Early[]) => { const gone = new Set(l.map((e) => e.id)); return idb.update<Early[]>(EARLY, (x) => (x ?? []).filter((e) => !gone.has(e.id))) }
let handing: Promise<unknown> = Promise.resolve()
/** One at a time, and never while the engine starts. `then`: done with nothing left between */
function handOn(then?: () => void) {
  return handing = handing.then(async () => {
    if (!leader || phase === 'starting') return
    await handAll()
    await queued()
    if (then) return then()
    if (writes) return
    backlog = false
    status(engine ? engine.status : conn.state().sync)
  }).catch(console.error)
}

// ---------- the status, to every dashboard here ----------
const channel = typeof BroadcastChannel === 'function' ? new BroadcastChannel('tabcat:sync') : null
let leader = false
function status(s: conn.Conn['sync']) {
  if (s === 'synced' && backlog) s = 'sending' // (some written down, not sent yet)
  conn.setSyncStatus(s)
  if (leader) channel?.postMessage({ status: s })
}
channel?.addEventListener('message', ({ data }: MessageEvent<{ status?: conn.Conn['sync']; ask?: boolean; forgot?: boolean; early?: boolean }>) => {
  if (data.early) { if (leader) { backlog = true; void handOn() } return }
  if (data.forgot) forget() // (the account's data cleared in another dashboard here: this one's undo history held it too)
  else if (data.ask && leader) channel.postMessage({ status: conn.state().sync })
  else if (data.status && !leader) { conn.setSyncStatus(data.status); if (data.status === 'synced' || data.status === 'waiting') settle() } // (the leader's engine began: the data here is the account's, or the question's up)
})

// ---------- following the connection ----------
let busy = false, again = false, retry = 0
async function follow() {
  if (busy) { again = true; return }
  busy = true
  try {
    do {
      again = false
      const s = conn.hub.state
      if (s.hub && !s.server) { await signedOut(); status('off'); continue } // (the hub saying so; not reached: nothing known, nothing cleared)
      if (!s.server || !s.user) { stopEngine(); status('off'); continue }
      if (engine && engineUser === s.user.id) continue // (it follows the connection by itself from here)
      stopEngine()
      await begin(s.user.id)
    } while (again)
  } finally { busy = false }
}

function stopEngine() {
  shareStreams.stop()
  engine?.stop()
  engine = null
  engineUser = 0
  phase = 'idle'
}

/** The engine stopped for a sign-out (what's written down is given to it first: signedOut) */
let outgoing: Engine | null = null
function takeEngine() {
  const e = engine!
  stopEngine()
  outgoing = e
}

// ---------- signed out ----------
const one = (name: string, f: () => Promise<void>): Promise<void> =>
  navigator.locks?.request ? navigator.locks.request(name, f) as Promise<void> : f()
/**
 * The hub says no one's signed in: the account's data out of this browser (only if there was one here), what it hadn't sent kept for it.
 * Every dashboard may do it (the one leading here, as the hub tells it; any, opened signed out: accountReady): one at a time.
 */
async function signedOut() {
  if (engine) takeEngine()
  const e = outgoing
  outgoing = null
  await writing
  await one('tabcat:signout', async () => {
    await (handing = handing.then(() => handAll(e ?? undefined)).catch(console.error)) // (into what's kept, as the account's)
    await queued()
    await sharing
    // (and what never got there: for its account alone, the other accounts' that were here before too)
    const whose = (await keep.load())?.account
    if (whose) await missed.signedOut(whose, store.current())
    const k = await keep.load()
    if (e || k?.account || localStorage.getItem(DOC_USER)) {
      // (corecat's forget: what's not sent into Kept.held, the account's id gone, local.clear. An engine made only for it, if none ran)
      const f = e ?? createSync<Doc, Body>({ app: 'tabcat', local, keep })
      await f.forget()
      await f.settled()
      await clearHere()
    }
    await shareStreams.forget()
    await dropAccountsData()
    localStorage.removeItem(DOC_USER)
    void import('@corecat/ui/ask').then((m) => m.forgetRecentCommands()) // (the commands asked of askcat here: the account's words too)
  })
}

let clearing: Promise<void> | null = null
/** The doc as a browser never connected has it (the starter doc, untouched), and the undo history and what was kept aside of the account's
 *  gone with it (once each sign-out: corecat's forget may ask too) */
function clearHere() {
  return (clearing ??= (async () => {
    await store.replace(defaultDoc(), { by: 'remote' })
    await idb.set(PRISTINE, true)
    forget()
    channel?.postMessage({ forgot: true })
    for (const a of await kept.list()) if (a.kind === 'account') await kept.drop(a.id)
  })())
}

/** Every other copy of an account's data here: each account's space (once signed out, every account is) and each share's kept data, gone;
 *  what each account hadn't sent kept for it, as corecat's forget keeps it */
async function dropAccountsData() {
  const keys = await idb.keys()
  let spaces: Held = {}
  const shares = new Map<string, Held>()
  const addShare = (id: string, h: Held) => shares.set(id, joinHeld(shares.get(id) ?? {}, h))
  for (const key of keys.filter((x) => x.startsWith('space:'))) {
    const sp = await idb.get<Space>(key)
    await missed.signedOut(key.slice('space:'.length), sp?.doc ?? null)
    spaces = joinHeld(spaces, heldOf(sp?.kept))
    for (const [id, k] of Object.entries(sp?.shares ?? {})) addShare(id, heldOf(k as Kept<Body>))
    await idb.del(key)
  }
  if (Object.keys(spaces).length) {
    const k = await keep.load()
    const held = joinHeld(k?.held ?? {}, spaces)
    await keep.save(k?.account ? { ...k, held } : noOnes(joinHeld(heldOf(k), spaces)))
  }
  for (const key of keys) {
    const m = /^share:(.+):kept$/.exec(key)
    if (m) addShare(m[1]!, heldOf(await idb.get<Kept<Body>>(key)))
  }
  for (const [id, h] of shares) {
    if (Object.keys(h).length) await idb.set(`share:${id}:kept`, noOnes(h))
    else await idb.del(`share:${id}:kept`)
  }
  await idb.del('shares:list')
}

function later(ms = 15_000) {
  clearTimeout(retry)
  retry = window.setTimeout(() => void follow(), ms)
}

/** A workspace there twice, with one id (a shared one put in again before the mark came: see onList above): one kept, where the
 *  first was, as its share has it. Done as the server's changes are, not sent: the account's copy on the server has it once. */
function oneEach(d: Doc) {
  const at = new Map<string, number>(), out: Doc['workspaces'] = []
  for (const w of d.workspaces) {
    const i = at.get(w.id)
    if (i == null) { at.set(w.id, out.length); out.push(w) } else if (w.share && !out[i]!.share) out[i] = w
  }
  if (out.length !== d.workspaces.length) d.workspaces = out
}
const twice = (d: Doc) => new Set(d.workspaces.map((w) => w.id)).size !== d.workspaces.length

// ---------- each account's own data, as 1.x kept it (a space each) ----------
// Connected to another account than the data here is (the hub switched, say): what's here is put away as that account's, in this
// browser, and the other account's taken out (what it had here before, caught up by the engine as it starts); an account new to this
// browser starts afresh, the first connect then taking the account's data (asked for first, so it comes straight in place of the last
// account's: the starter doc isn't shown between them while this page stays open; an account with nothing yet has the starter doc). One account's data, shared
// workspaces with it, never goes into another's. Undo starts over.
const SPACE = (account: string) => `space:${account}`
type Space = { doc: Doc; kept: Kept<Body> | null; list: { account: string; refs: ShareRef[] } | null; shares: Record<string, unknown> }
async function switchSpace(from: string, to: string): Promise<boolean> {
  const back = await idb.get<Space>(SPACE(to))
  const first = back ? null : docOf(await conn.api<State>('GET', '/api/tabcat/sync/state'))
  const list = (await idb.get<Space['list']>('shares:list')) ?? null
  const shares: Record<string, unknown> = {}
  for (const r of list?.refs ?? []) { const k = await idb.get(`share:${r.id}:kept`); if (k !== undefined) shares[r.id] = k }
  // (what's held for accounts signed out here stays where it is, not in one account's space)
  const now = (await keep.load()) ?? null
  const held: Held = { ...now?.held }
  if (now) delete now.held
  await idb.set(SPACE(from), { doc: structuredClone(store.current()), kept: now, list, shares } satisfies Space)
  for (const id of Object.keys(shares)) await idb.del(`share:${id}:kept`)
  await idb.del('shares:list')
  if (back) {
    if (back.kept) { const all = joinHeld(held, back.kept.held ?? {}); delete back.kept.held; await keep.save({ ...back.kept, ...(Object.keys(all).length ? { held: all } : {}) }) }
    else if (Object.keys(held).length) await keep.save(noOnes(held))
    else await idb.del(KEPT)
    if (back.list) await idb.set('shares:list', back.list)
    for (const [id, k] of Object.entries(back.shares)) await idb.set(`share:${id}:kept`, k)
    await store.replace(back.doc, { by: 'remote' })
    await idb.del(SPACE(to))
  } else {
    if (Object.keys(held).length) await keep.save(noOnes(held)); else await idb.del(KEPT)
    await store.replace(first && hasData(first) ? first : defaultDoc(), { by: 'remote' })
    await idb.set(PRISTINE, true)
  }
  forget()
  return !!back?.kept
}

// Once in each browser: every shared workspace's data taken again from the server, whole. Before 2026-12-12 a browser could put an
// account's own workspace in twice as it was shared from another browser (see split.ts fill), the account's change then taking the
// content of the wrong one: shown empty there, though the share's data on the server was whole. A share with changes here not sent
// yet is left as it is (they'd be lost).
const REFILLED = 'shares:refilled:2026-12-12'
async function refillOnce() {
  if (await idb.get(REFILLED)) return
  const list = await idb.get<{ refs: ShareRef[] }>('shares:list')
  for (const r of list?.refs ?? []) {
    const k = await idb.get<Kept<Body>>(`share:${r.id}:kept`)
    if (k && !k.pending?.length && !Object.keys(k.held ?? {}).length) await idb.del(`share:${r.id}:kept`)
  }
  await idb.set(REFILLED, true)
}

// ---------- which account the data here is, before it's shown ----------
// After switching account (at the hub, or the server's own page), the page loaded again would show the account before's data until
// the server said who's connected and the switch above was done. So the account the data here was last in step with is kept
// (DOC_USER: the server and the account's id at the hub), and boot.ts waits (accountReady) when the hub says it's another one.
const DOC_USER = 'tabcat:docUser'
const whoIsIt = (h: { server: string | null; user?: { id: number } | null }) => (h.server && h.user ? `${h.server}|${h.user.id}` : '')
let isSettled = false, settle = () => {}
const settled = new Promise<void>((done) => { settle = () => { isSettled = true; done() } })
const sleep = (ms: number) => new Promise<null>((ok) => setTimeout(() => ok(null), ms))
/** Resolves once the data here may be shown: at once if it's no account's, or the hub (asked a moment) says it's the same account, or
 *  isn't reached; the hub saying no one's signed in, once the account's data is cleared (never shown); else when the data here is the
 *  connected account's (or, at worst, after a while). Back from the hub's /connect (conn.CONNECTING), with no account's data here: the
 *  same wait, so this browser's own data (or the starter) isn't shown for a moment before the account's, or the first-connect question.
 *  `bare`: nothing here but the untouched starter board: see bareReady. False: signed in, but the account's data couldn't be had yet */
export async function accountReady(bare: boolean): Promise<boolean> {
  const was = localStorage.getItem(DOC_USER)
  const back = sessionStorage.getItem(conn.CONNECTING)
  sessionStorage.removeItem(conn.CONNECTING)
  if (bare && !was) return bareReady()
  await anothers(was, !!back)
  return true
}
async function anothers(was: string | null, back: boolean) {
  if (!was && !back) return
  const c = await Promise.race([conn.startHub(), sleep(back ? 5000 : 1500)])
  if (c?.hub.hub && !c.hub.server) return was ? signedOut() : undefined
  const now = c ? whoIsIt(c.hub) : ''
  if (!now || now === was) return
  await Promise.race([settled, sleep(10_000)])
}

const HUB_IN = 4000, ALL_IN = 8000 // (ms from the start that the starter board is held back: for the hub's word, and for the account's data)
/** Nothing here but the starter board: not shown before it's known that no one's signed in (the hub says so, or can't be reached). Someone
 *  is: held back till all of the account's data is here, the shared workspaces' too, so it's all drawn at once. Not for ever: the server
 *  refusing, or not answering in time, what there is is shown (false: to say why), and the account's comes when it can */
async function bareReady(): Promise<boolean> {
  const end = performance.now() + ALL_IN
  await Promise.race([conn.startHub(), sleep(HUB_IN)])
  for (;;) {
    const h = conn.hub.state, sync = conn.state().sync
    if (!h.hub || !h.server) return true // (not signed in, or the hub not reached)
    if (asking || sync === 'waiting') return true // (the first-connect question: 1.x's data came meanwhile, say)
    if (sync === 'offline' || performance.now() > end) return accountHere()
    if (isSettled && (!leader || sharesKnown) && !coming.length && !store.current().workspaces.some((w) => w.stub)) return true
    await sleep(30)
  }
}
let sharesKnown = false // (the account's shares listed, each with its place here)

/** The shared workspaces followed, once the account's own data is in step: the engine's start may end with the server not answering
 *  ('offline'), and what it does as it tries again (an account's data cleared for another's, say) must not find the shares under way.
 *  Asked again every few seconds till then (the engine by itself: once a minute) */
function startShares(e: Engine) {
  const go = () => void sharing.then(() => lookShares(e.kept.account)).then(() => shareStreams.start()).catch((err) => console.warn('shares:', err)).then(() => { sharesKnown = true })
  if (e.status === 'synced' || e.status === 'sending') return go()
  const end = () => { clearInterval(again); off() }
  const again = window.setInterval(() => { if (engine !== e) end(); else void e.pull().catch(() => {}) }, 5000)
  const off = e.on((s) => {
    if (engine !== e) end()
    else if (s === 'synced') { end(); go() }
  })
}

/** What never got to the server of the shared workspaces here, the same */
async function lookShares(account: string) {
  const list = await idb.get<{ account: string; refs: ShareRef[] }>('shares:list')
  for (const r of list?.account === account ? list.refs : []) {
    const part = S.part(shown(), r.id), k = await idb.get<Kept<Body>>(`share:${r.id}:kept`)
    if (part && k?.account === account && r.role !== 'viewer') await missed.lookShare(r.id, part, k).catch((err) => console.warn('missed:', err))
  }
}

async function begin(user: number) {
  clearing = null
  status('sending')
  if (twice(store.current())) remote(oneEach)
  await handOn() // (the account's before, say, before its data is put away)
  try {
    const me = await conn.api<conn.Me>('GET', '/api/core/me')
    const account = String(me.space ?? me.id)
    let k = await keep.load()
    if (k?.account !== account) {
      // (1.x's data on its way into this browser first, then this: never both at once)
      await lateIn()
      const first = await alone(async () => {
        if (k?.account && await switchSpace(k.account, account)) k = await keep.load()
        return k?.account === account || await firstConnect(account, me)
      })
      if (!first) { status('waiting'); settle(); return }
    }
    settle() // (the data here is this account's now: shown)
    // (what never got to the server, found before anything of the server's takes it away: missed.ts)
    await queued()
    await missed.look(account, () => S.personal(shown()), (await keep.load())!)
    await handOn(() => { phase = 'starting' })
    const e = createSync<Doc, Body>({ app: 'tabcat', local, keep, every: 60_000 })
    e.on((s) => status(s))
    engine = e
    engineUser = user
    await e.start()
    if (engine !== e) return
    if (!e.kept.account) { stopEngine(); throw new Error('could not start') } // (the server not reached as it began: again later)
    phase = 'ready'
    localStorage.setItem(DOC_USER, whoIsIt(conn.state().hub))
    await handOn()
    await refillOnce()
    startShares(e)
  } catch (err) {
    settle()
    console.warn('sync:', err)
    if (!engine) { phase = 'idle'; void handOn(); status('offline'); later() }
  }
}

/** The changes made here, to the server: handed on by the dashboard that talks to it, written down by any other (see the top) */
function listen() {
  store.listen((after, steps, how, before) => {
    if (!steps.length || how.by === 'remote' || how.by === 'view') return
    if (how.label !== REPLACE && lost(before, after)) { if (leader) void recover(); return }
    if (joining) return // (the first connect takes them: firstConnect)
    if (how.peer && (!leader || how.early)) return // (that dashboard wrote it down; from one before 2.1, sent here)
    if (how.by === 'tidy' && !leader) return // (each browser does it for itself)
    const parts = partsOf(before, after, steps)
    if (!parts.length) return
    if (!direct()) { if (!how.peer) how.early = true; return keepEarly(parts) }
    pass(parts)
  })
}
const direct = () => leader && phase !== 'starting' && !backlog
function pass(parts: Part[]) { for (const p of parts) if (p.share) void toShare(engine?.kept.account ?? '', p.share, p.body); else send(p.body) }
missed.setPass((parts) => { if (direct()) pass(parts); else keepEarly(parts) })
/** A change as the server's to have it: the account's part, and each shared workspace's */
function partsOf(before: Doc, after: Doc, steps: Step[]): Part[] {
  if (!S.hasAny(before) && !S.hasAny(after)) return [{ share: null, body: body(steps) }]
  const out: Part[] = []
  // (split: the account's part, and each shared workspace's (one here before and after: one just joined or let go has no change of its own))
  const mine = diff(S.personal(before), S.personal(after))
  if (mine.length) out.push({ share: null, body: body(mine) })
  const was = S.here(before)
  for (const [id] of S.here(after)) {
    if (!was.has(id)) continue
    const ops = diff(S.part(before, id)!, S.part(after, id)!)
    if (ops.length) out.push({ share: id, body: body(ops) })
  }
  return out
}

/** The doc here lost its workspaces (read empty, say): not sent; the account's copy taken again in its place */
async function recover() {
  if (!engine) return
  console.warn('sync: the data here looks lost: the account\'s copy is taken again')
  stopEngine()
  try {
    const there = await conn.api<State>('GET', '/api/tabcat/sync/state')
    const k = await keep.load()
    const server = docOf(there)
    if (server) await store.change((x) => missed.guarded(x, (d) => { d.workspaces = S.rejoin(server.workspaces, d); d.trash = server.trash; d.look = server.look }), { by: 'remote' })
    if (k) await keep.save({ ...k, seq: there.head, copied: there.snapshot?.seq ?? 0 })
  } catch (e) { console.warn(e) }
  void follow()
}

/** Called once, from boot.ts, the doc loaded: the hub looked for; the dashboard that leads here talks to the server */
export function startSync() {
  listen()
  void conn.startHub().then(() => {
    channel?.postMessage({ ask: true })
    startDevices()
    startShareLive()
    const lead = async () => {
      leader = true
      uploadSoon()
      conn.hub.on('change', (s) => {
        // (signed out: the engine kept for follow() to forget, stopped before it would by itself; another account: stopped before it
        // starts over by itself)
        if (engine && s.hub && !s.server) takeEngine()
        else if (engine && (!s.server || s.user?.id !== engineUser)) stopEngine()
        void follow()
      })
      addEventListener('online', () => { if (!engine) void follow() })
      await handOn()
      await follow()
    }
    // (two locks, this version's first: whoever holds 'tabcat:sync' without it is from before 2.1 (oldLeads))
    if (navigator.locks?.request) void navigator.locks.request(LEADS, () => navigator.locks.request('tabcat:sync', () => lead().then(() => new Promise<void>(() => {}))))
    else void lead()
  })
}
/** This dashboard talks to the server for the browser (see above) */
export const isLeader = () => leader

// ---------- the first connect ----------
/** The account's data, as its copy and the changes after it make it; null: it has none */
function docOf(there: State): Doc | null {
  if (!there.snapshot && !there.ops.length) return null
  const d = store.docFrom(there.snapshot?.body ?? { workspaces: [] })
  for (const o of there.ops) apply(d, opsOf(o.body))
  return d
}
const hasData = (d: Doc | null) => !!d && (d.workspaces.length > 0 || d.trash.length > 0)

export type FirstChoice = 'import' | 'keep' | 'merge' | 'replace'
export type FirstInfo = { mine: Doc; theirs: Doc; server: string; who: string }
type Asker = (info: FirstInfo) => Promise<FirstChoice | null>
let asker: Asker = async () => null
/** Who asks the user (ui/FirstConnect.tsx's host) */
export function setAsker(fn: Asker) { asker = fn }
let asking: { account: string } | null = null
let putOff = false
/** Ask again (the question was put off: "Decide later") */
export function askAgain() { if (leader) { putOff = false; stopEngine(); void follow() } else channel?.postMessage({ again: true }) }
channel?.addEventListener('message', ({ data }: MessageEvent<{ again?: boolean }>) => { if (data.again && leader) askAgain() })

/**
 * This browser's data and the account's, put together the first time (true: done, the engine may start; false: put off). The account's
 * copy is taken in place of what's here (as the server has it: not sent back), then what's wanted made of it as one change of the user's
 * (`import`: an undo step, sent as the rest are).
 */
async function firstConnect(account: string, me: conn.Me): Promise<boolean> {
  if (asking) return false
  joining = true
  try { return await join(account, me) } finally { joining = false }
}
/** (on: what's changed here isn't handed on one by one; `mine` is read anew after each wait, and what came after it is sent at the end) */
let joining = false
async function join(account: string, me: conn.Me): Promise<boolean> {
  // (another account's shared workspaces: plain copies here, this account's own if kept; their placeholders left out)
  if (S.hasAny(store.current())) await store.change((d) => { d.workspaces = S.ownCopy(d).workspaces }, { by: 'remote' })
  // (what this account made here and hadn't sent when it was signed out: sent now, over its data; what's held for others stays theirs)
  const was = await keep.load()
  // (and what was written down for it as it was signed out, if any)
  const early = ((await idb.get<Early[]>(EARLY)) ?? []).filter((e) => e.account === account)
  for (const e of early) for (const p of e.parts) if (p.share) await toShare(account, p.share, p.body)
  const back = [...(was?.held?.[account] ?? []), ...early.flatMap((e) => e.parts.filter((p) => !p.share).map((p) => ({ id: crypto.randomUUID(), body: p.body })))]
  const others: Held = { ...was?.held }
  delete others[account]
  const keptAs = (seq: number, copied: number): Kept<Body> => ({ account, seq, copied, pending: back, ...(Object.keys(others).length ? { held: others } : {}) })
  /** This account's from here on, as `from` was when it was given to or taken from the server: what changed here since goes to it too */
  const ours = async (from: Doc, seq: number, copied: number) => {
    await keep.save(keptAs(seq, copied))
    const since = diff(S.personal(from), S.personal(store.current()))
    joining = false
    if (since.length) send(body(since))
    await queued()
    if (early.length) await strike(early)
  }
  const putBack = () => back.length ? store.change((d) => S.withPersonal(d, (p) => { for (const o of back) apply(p, opsOf(o.body)) }), { by: 'remote' }) : undefined
  let there = await conn.api<State>('GET', '/api/tabcat/sync/state')
  let mine = store.current()
  if (!there.snapshot && !there.ops.length) {
    // (an account with nothing yet: this browser's data starts it, a whole copy; another browser starting it the same moment: its wins)
    try {
      await conn.api('PUT', '/api/tabcat/sync/snapshot', { seq: 0, first: true, body: mine })
      await ours(mine, 0, 0)
      await putBack()
      await idb.del(PRISTINE)
      await missed.nothingMissed(account)
      return true
    } catch (e) {
      if (!(e instanceof conn.ApiError) || e.status !== 409) throw e
      there = await conn.api<State>('GET', '/api/tabcat/sync/state')
    }
  }
  const theirs = docOf(there) ?? store.docFrom({ workspaces: [] })
  const pristine = !!(await idb.get<boolean>(PRISTINE))
  mine = store.current()
  let choice: FirstChoice | 'theirs' | 'mine'
  if (!hasData(theirs)) choice = 'mine'
  else if (pristine || !hasData(mine)) choice = 'theirs'
  else {
    if (putOff) return false
    asking = { account }
    settle() // (asked over what's here: shown)
    try {
      const server = (() => { try { return new URL(conn.hub.state.server ?? '').host } catch { return conn.hub.state.server ?? '' } })()
      const got = await asker({ mine, theirs, server, who: me.name || me.username })
      if (!got) { putOff = true; return false }
      choice = got
    } finally { asking = null }
  }
  // (what this choice could lose: kept aside; the account's, before this browser's takes its place, saved on the server as well. Not
  // saved: not replaced, asked again once the server answers)
  if (choice === 'replace') await saveOnServer('replace')
  mine = store.current()
  const where = { server: conn.hub.state.server ?? '', who: me.username }
  if (choice === 'keep' || choice === 'merge' || choice === 'replace') await putAside({ kind: 'browser', doc: mine, ...where })
  if (choice === 'replace') await putAside({ kind: 'account', doc: theirs, ...where })
  let put = theirs
  await store.replace(theirs, { by: 'remote' }).then(() => { put = store.current() })
  await ours(put, there.head, there.snapshot?.seq ?? 0)
  await putBack()
  await idb.del(PRISTINE)
  // (then what's wanted, as a change of the user's: goes to the server once the engine starts, kept meanwhile)
  if (choice === 'import') await store.change((d) => { d.workspaces.push(imported(mine)) }, { by: 'import', label: 'import' })
  else if (choice === 'merge') await store.change((d) => { const m = merge(d, mine); d.workspaces = m.workspaces; d.trash = m.trash }, { by: 'import', label: 'merge' })
  else if (choice === 'replace' || choice === 'mine') await store.change((d) => { d.workspaces = structuredClone(mine.workspaces); d.trash = structuredClone(mine.trash); d.look = structuredClone(mine.look) }, { by: 'import', label: choice === 'replace' ? REPLACE : 'import' })
  for (const f of firstDone) f(choice)
  await missed.nothingMissed(account)
  return true
}
/** Told once the first connect is done, and how (for the toast that offers to undo it) */
export const firstDone = new Set<(how: FirstChoice | 'theirs' | 'mine') => void>()

// ---------- putting two docs together ----------
const IMPORTED = { en: 'Imported from this browser', ko: '이 브라우저에서 가져옴' }
const fold = (s: unknown) => String(s ?? '').trim().toLowerCase()

/** A node and all in it with ids of their own (none clashing with the account's) */
function fresh<T extends Node>(n: T): T {
  const c = structuredClone(n) as T
  const rec = (x: Node) => {
    x.id = uid()
    for (const k of KIDS) for (const y of ((x as Record<string, unknown>)[k] as Node[] | undefined) ?? []) rec(y)
  }
  rec(c)
  return c
}

/**
 * Choice 1, import: this browser's workspaces as one new workspace of the account's, "Imported from this browser": their categories, in
 * order (several workspaces: each category named "<workspace> · <category>"), with ids of their own.
 */
export function imported(mine: Doc): Workspace {
  const many = mine.workspaces.filter((w) => w.categories.length).length > 1
  const categories: Category[] = []
  for (const w of mine.workspaces) for (const c of w.categories) {
    const copy = fresh(c)
    if (many) copy.name = `${w.name} · ${c.name}`
    categories.push(copy)
  }
  return makeWorkspace({ name: IMPORTED[currentLang()], symbol: mine.workspaces[0]?.symbol || '📥', categories: categories.length ? categories : [makeCategory()] })
}

/**
 * Choice 3, merge: this browser's data into the account's. The rule:
 *  - a workspace, category or group is the same one as the account's if it has the same id, else the same name (letter case and the
 *    spaces around it aside) among those in the same place (workspaces; the same workspace's categories; the same category's groups); a
 *    folder likewise, among the same group's or folder's items. The same: what's in it put together (the account's name, symbol, colour
 *    and note kept); not: added at the end, as it is.
 *  - a link whose address is already in that group (anywhere in it, folders too) is left out: the same address once per group.
 *  - Recently deleted: both, an entry once. The settings: the account's.
 *  - anything added gets a new id if the account has that id elsewhere (so nothing of the account's moves).
 */
export function merge(theirs: Doc, mine: Doc): Doc {
  const out = structuredClone(theirs)
  const used = new Set<string>()
  const walk = (n: Node) => { used.add(n.id); for (const k of KIDS) for (const y of ((n as Record<string, unknown>)[k] as Node[] | undefined) ?? []) walk(y) }
  out.workspaces.forEach(walk)
  const ownIds = <T extends Node>(n: T): T => {
    const c = structuredClone(n)
    const rec = (x: Node) => {
      if (used.has(x.id)) x.id = uid()
      used.add(x.id)
      for (const k of KIDS) for (const y of ((x as Record<string, unknown>)[k] as Node[] | undefined) ?? []) rec(y)
    }
    rec(c)
    return c
  }
  const same = <T extends Node>(list: T[], n: T) => list.find((x) => x.id === n.id) ?? list.find((x) => x.type === n.type && fold(x.name) === fold(n.name) && fold(n.name) !== '')
  const urlsIn = (items: Item[], into = new Set<string>()): Set<string> => {
    for (const i of items) if (i.type === 'link') into.add(i.url); else urlsIn(i.items, into)
    return into
  }
  const items = (into: Item[], from: Item[], urls: Set<string>) => {
    for (const i of from) {
      if (i.type === 'link') {
        if (urls.has(i.url)) continue
        urls.add(i.url)
        into.push(ownIds(i))
      } else {
        const there = same(into.filter((x) => x.type === 'folder'), i)
        if (there && there.type === 'folder') items(there.items, i.items, urls)
        else {
          const f = ownIds({ ...i, items: [] })
          into.push(f)
          items(f.items, i.items, urls)
        }
      }
    }
  }
  const groups = (into: Group[], from: Group[]) => {
    for (const g of from) {
      const there = same(into, g)
      if (there) items(there.items, g.items, urlsIn(there.items))
      else { const n = ownIds({ ...g, items: [] }); into.push(n); items(n.items, g.items, new Set()) }
    }
  }
  for (const w of mine.workspaces) {
    const tw = same(out.workspaces, w)
    if (!tw) { out.workspaces.push(ownIds(w)); continue }
    for (const c of w.categories) {
      const tc = same(tw.categories, c)
      if (tc) groups(tc.groups, c.groups)
      else { const n = ownIds({ ...c, groups: [] }); tw.categories.push(n); groups(n.groups, c.groups) }
    }
  }
  const inTrash = new Set(out.trash.map((e) => e.id))
  for (const e of mine.trash) if (!inTrash.has(e.id)) out.trash.push(structuredClone(e))
  out.trash.sort((x, y) => (y.deletedAt || 0) - (x.deletedAt || 0))
  return out
}

// ---------- kept aside (in this browser: corecat's createAside, at the same IndexedDB key as before) ----------
/** `browser`: this browser's data from before it was connected; `account`: the account's, as it was before this browser's replaced it */
export type Aside = AsideOf<Doc>
export const kept = createAside<Doc>({ app: 'tabcat', store: { get: () => idb.get<Aside[]>(ASIDE), set: (l) => idb.set(ASIDE, l) } })
const putAside = (a: Omit<Aside, 'id' | 'at'>) => kept.put(a)
/** An account's data is here (connected, or the server not reached just now) */
export const accountHere = async () => !!(await keep.load())?.account
/** 1.x's data of this browser, come after the account's: kept aside as this browser's */
export const keepOld = (doc: Doc) => putAside({ kind: 'browser', doc, server: conn.hub.state.server ?? '', who: conn.state().me?.username ?? '' })
/** What's kept aside, put in: this browser's as a new workspace (as choice 1); the account's in place of what's there now (the account's
 *  data as it is saved on the server first, when connected). One undo step */
export async function useAside(id: string) {
  const a = await kept.get(id)
  if (!a) return
  if (a.kind === 'browser') await store.change((d) => { d.workspaces.push(imported(a.doc)) }, { by: 'user', label: 'import' })
  else {
    if (connected()) await saveOnServer('put back').catch((e) => console.warn('sync: not saved on the server first:', e))
    await store.change((d) => { d.workspaces = restored(a.doc.workspaces, d); d.trash = structuredClone(a.doc.trash) }, { by: 'user', label: REPLACE })
  }
}

// ---------- saved on the server (corecat's /sync/saved: the account's data as it was, before something that could lose it) ----------
// Saved before this browser's data replaces the account's (the first connect's "replace"), and before an earlier copy is put back in its
// place; the server keeps the last few a while. Listed in Settings; one put back is the user's change, one undo step, sent as the rest.
export type Saved = { id: number; at: number; seq: number; why: string; size: number }
const SAVED = '/api/tabcat/sync/saved'
const connected = () => !!conn.hub.state.server && !!conn.hub.state.user
/** The account's data on the server, saved as it is now (`why`: replace, restore, put back) */
export const saveOnServer = (why: string) => conn.api<Omit<Saved, 'size'>>('POST', SAVED, { why })
/** What's saved, newest first (`at`: seconds) */
export const savedOnServer = () => conn.api<{ saved: Saved[] }>('GET', SAVED).then((r) => r.saved)
export const dropSaved = (id: number) => conn.api('DELETE', `${SAVED}/${id}`)
/** One saved copy's data (null: the account had none then) */
export async function savedDoc(id: number): Promise<Doc | null> {
  const got = await conn.api<Omit<State, 'head'>>('GET', `${SAVED}/${id}`)
  return docOf({ ...got, head: 0 })
}
/** A saved copy in place of the account's data now (that saved first, so this can be put back too). False: it had nothing to put back */
export async function restoreSaved(id: number): Promise<boolean> {
  const d = await savedDoc(id)
  if (!hasData(d)) return false
  await saveOnServer('restore')
  await store.change((x) => { x.workspaces = restored(d!.workspaces, x); x.trash = structuredClone(d!.trash) }, { by: 'user', label: REPLACE })
  return true
}
/** The account's workspaces from `list` (an earlier copy), in its order, with the shared ones as they are now: a share the copy has that
 *  the account is in now stays where the copy had it; one it's no longer in is left out; one it's in now that the copy hasn't, kept at the
 *  end. (Who's in which share is the server's, not the data's: putting data back doesn't change it.) */
function restored(list: Workspace[], now: Doc): Workspace[] {
  const shared = new Map(now.workspaces.filter((w) => w.share).map((w) => [w.id, w]))
  const out: Workspace[] = []
  for (const w of list) {
    if (!w.share) out.push(structuredClone(w))
    else if (shared.get(w.id)?.share === w.share) { out.push(shared.get(w.id)!); shared.delete(w.id) }
  }
  return [...out, ...shared.values()]
}
export const sizeOf = (d: Doc) => ({ workspaces: d.workspaces.length, links: counts(d.workspaces).link })

export { SyncError }
