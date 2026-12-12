// The connection script: put in the pages of a server's own site the person allowed for tabcat (lib/sites.ts; registered at run time,
// so a classic script of one file). Only a way through: nothing of the extension's is given to the page, and the page's origin is
// checked by the extension (lib/bridge.ts).
//   - family protocol 1's one-shot messages (other apps asking tabcat: corecat's runBridge, answered by answerFamily)
//   - the dashboard's port: the page and this script talk with window.postMessage (`tabcat: 'relay'`, the page's own origin), this
//     script holds chrome.runtime.connect({ name: 'tabcat-dashboard' }) and passes messages both ways. The page's side: apps/web's
//     ext.ts. Either end let go (the page says close, or the extension disconnects), the other is told.
import { runBridge } from '@corecat/extension/bridge'

type FromPage = { tabcat?: string; to?: string; n?: number; op?: 'open' | 'send' | 'close'; msg?: unknown }

export default defineContentScript({
  registration: 'runtime',
  main() {
    runBridge('tabcat')
    const w = window as unknown as { __tabcatRelay?: true }
    if (w.__tabcatRelay) return // (put in twice: once is enough)
    w.__tabcatRelay = true

    const ports = new Map<number, chrome.runtime.Port>()
    const tell = (n: number, what: object) => postMessage({ tabcat: 'relay', to: 'page', n, ...what }, location.origin)
    addEventListener('message', (e: MessageEvent<FromPage>) => {
      const d = e.data
      if (e.source !== window || e.origin !== location.origin || d?.tabcat !== 'relay' || d.to !== 'extension' || typeof d.n !== 'number') return
      const n = d.n
      if (d.op === 'open') {
        let port: chrome.runtime.Port
        try { port = chrome.runtime.connect({ name: 'tabcat-dashboard' }) } catch { return tell(n, { op: 'closed' }) } // (the extension updated since)
        ports.set(n, port)
        port.onMessage.addListener((msg) => tell(n, { op: 'message', msg }))
        port.onDisconnect.addListener(() => { void chrome.runtime.lastError; ports.delete(n); tell(n, { op: 'closed' }) })
        tell(n, { op: 'opened' })
      } else if (d.op === 'send') {
        const port = ports.get(n)
        if (!port) return tell(n, { op: 'closed' })
        try { port.postMessage(d.msg) } catch { ports.delete(n); tell(n, { op: 'closed' }) }
      } else if (d.op === 'close') {
        ports.get(n)?.disconnect()
        ports.delete(n)
      }
    })
    // (here: the page's own script, which runs after this, sees the mark and asks; without it, it doesn't wait for an answer)
    const mark = () => document.documentElement?.setAttribute('data-tabcat-relay', '')
    if (document.documentElement) mark()
    else document.addEventListener('readystatechange', mark, { once: true })
  },
})
