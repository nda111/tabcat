// The extension (05_v2_bridge.md): the dashboard talks to it over a port, one of two ways, the rest of the dashboard not knowing which:
//   - straight: chrome.runtime.connect(<its id>), where it lets the page (externally_connectable: tabcat.ghyeok.com; a test build,
//     localhost too)
//   - at a server's own site (another domain), once the person allowed that site from the extension's allow page: through the
//     connection script the extension puts in the page (apps/extension/entrypoints/tabcat-bridge.content.ts), with window.postMessage
// Asks go { id, cmd, args } -> { re: id, result } or { re: id, error }; it tells { event, data }. Its `caps` say what it can do; none
// found (a phone, another browser, not installed, not allowed here): the dashboard works without. Installed but not allowed at this
// site: `reach()` says 'needs-allow', for the card that offers it (ui/NoExtension.tsx).
import { family } from '@corecat/client'
import { APPS } from '@corecat/client/apps'

type Answer = { re: number; result?: unknown; error?: string }
type Told = { event: string; data?: unknown }
export type Hello = { app: string; version: string; caps: string[] }

/** A port to the extension, whichever way it goes */
type Port = {
  postMessage(m: object): void
  onMessage(fn: (m: Answer | Told) => void): void
  onDisconnect(fn: () => void): void
  disconnect(): void
}

let port: Port | null = null
let hello: Hello | null = null
let n = 0
const waiting = new Map<number, [(v: unknown) => void, (e: Error) => void]>()
const listeners = new Map<string, Set<(data: unknown) => void>>()
const chromeRuntime = () => (globalThis as { chrome?: typeof chrome }).chrome?.runtime

/** Straight (externally_connectable) */
function straight(id: string): Port | null {
  let p: chrome.runtime.Port
  try { p = chromeRuntime()!.connect(id) } catch { return null }
  return {
    postMessage: (m) => p.postMessage(m),
    onMessage: (fn) => p.onMessage.addListener(fn),
    onDisconnect: (fn) => p.onDisconnect.addListener(() => fn()),
    disconnect: () => p.disconnect(),
  }
}

/** Through the connection script in this page (a server's own site the person allowed) */
type Relayed = { tabcat?: string; to?: string; n?: number; op?: string; msg?: Answer | Told }
let relays = 0
function relayed(): Port {
  const id = ++relays
  const got = new Set<(m: Answer | Told) => void>()
  const gone = new Set<() => void>()
  let open = true
  const close = () => {
    if (!open) return
    open = false
    removeEventListener('message', heard)
    for (const fn of gone) fn()
  }
  const heard = (e: MessageEvent<Relayed>) => {
    const d = e.data
    if (e.source !== window || e.origin !== location.origin || d?.tabcat !== 'relay' || d.to !== 'page' || d.n !== id) return
    if (d.op === 'message' && d.msg) for (const fn of got) fn(d.msg)
    else if (d.op === 'closed') close()
  }
  addEventListener('message', heard)
  const say = (what: object) => postMessage({ tabcat: 'relay', to: 'extension', n: id, ...what }, location.origin)
  say({ op: 'open' })
  return {
    postMessage: (msg) => { if (open) say({ op: 'send', msg }) },
    onMessage: (fn) => void got.add(fn),
    onDisconnect: (fn) => void gone.add(fn),
    disconnect: () => { if (open) say({ op: 'close' }); close() },
  }
}

/** A port that answers hello in `wait` ms, and that hello; else null (the port let go) */
function tryPort(make: () => Port | null, wait: number): Promise<{ port: Port; hello: Hello } | null> {
  return new Promise((done) => {
    const p = make()
    if (!p) return done(null)
    let settled = false
    const end = (v: { port: Port; hello: Hello } | null) => { if (settled) return; settled = true; clearTimeout(timer); done(v) }
    const timer = setTimeout(() => { p.disconnect(); end(null) }, wait)
    p.onDisconnect(() => end(null))
    p.onMessage((m) => { if ('re' in m && m.re === 0 && !settled) end({ port: p, hello: m.result as Hello }) })
    p.postMessage({ id: 0, cmd: 'hello' })
  })
}

/** The extension, found (or null): asked once. Straight first; else through this page's connection script. */
let finding: Promise<Hello | null> | null = null
export function findExtension(wait = 1500): Promise<Hello | null> {
  finding ??= (async () => {
    let got: { port: Port; hello: Hello } | null = null
    if (chromeRuntime()?.connect) {
      for (const id of APPS.tabcat.extensions) if ((got = await tryPort(() => straight(id), wait))) break
    }
    // (the connection script marks the page as it's put in, at its start: no mark, no script, nothing to wait for)
    if (!got && document.documentElement.hasAttribute('data-tabcat-relay')) got = await tryPort(relayed, wait)
    if (!got) return null
    port = got.port; hello = got.hello
    port.onMessage((m) => {
      if ('re' in m) { const w = waiting.get(m.re); waiting.delete(m.re); if (w) (m.error != null ? w[1](new Error(m.error)) : w[0](m.result)) }
      else for (const fn of listeners.get(m.event) ?? []) fn(m.data)
    })
    port.onDisconnect(() => { port = null; for (const [, w] of waiting) w[1](new Error('gone')); waiting.clear() })
    return hello
  })()
  return finding
}

/** The extension from this page: 'ready' (found), 'needs-allow' (installed, but this site not allowed: the card offers it), 'none' */
let reaching: Promise<'ready' | 'needs-allow' | 'none'> | null = null
export function reach(): Promise<'ready' | 'needs-allow' | 'none'> {
  reaching ??= (async () => {
    if (await findExtension()) return 'ready'
    try { return (await family.extension('tabcat')).state } catch { return 'none' }
  })()
  return reaching
}
/** The extension's window asking to allow this site (from a click); false: it isn't installed */
export const allowHere = () => family.allow('tabcat')

export const extension = () => hello
export const can = (cap: string) => !!hello?.caps.includes(cap)
export function ask<T = unknown>(cmd: string, args: object = {}): Promise<T> {
  if (!port) return Promise.reject(new Error('no extension'))
  const id = ++n
  return new Promise<T>((ok, no) => { waiting.set(id, [ok as (v: unknown) => void, no]); port!.postMessage({ id, cmd, args }) })
}
export function on(event: string, fn: (data: unknown) => void) {
  if (!listeners.has(event)) listeners.set(event, new Set())
  listeners.get(event)!.add(fn)
  return () => listeners.get(event)!.delete(fn)
}
