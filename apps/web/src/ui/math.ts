// Math in notes, typeset by MathJax (bundled with the dashboard, loaded the first time a note has math: nothing fetched from elsewhere).
// No extension loaded on demand, no \href, \style, \class, \cssId or \data (a note may be someone else's, in a shared workspace).
import mathjaxUrl from 'mathjax/es5/tex-svg.js?url'

type MJ = { startup: { promise: Promise<void> }; typesetClear: () => void; typesetPromise: (els: Element[]) => Promise<void> }
let loading: Promise<void> | null = null
function load() {
  loading ??= new Promise<void>((ok, no) => {
    (window as unknown as { MathJax: object }).MathJax = {
      tex: { inlineMath: [['\\(', '\\)']], displayMath: [['\\[', '\\]']], processEscapes: false, packages: { '[-]': ['html', 'require'] }, autoload: { html: [], require: [] } },
      svg: { fontCache: 'local' },
      startup: { typeset: false },
    }
    const s = document.createElement('script')
    s.src = mathjaxUrl
    s.async = true
    s.onload = () => (window as unknown as { MathJax: MJ }).MathJax.startup.promise.then(ok, no)
    s.onerror = () => { loading = null; no(new Error('MathJax')) }
    document.head.append(s)
  })
  return loading
}
const SAFE_HREF = /^(#|https?:|mailto:)/i
function safeLinks(el: Element) {
  for (const n of el.querySelectorAll('*')) for (const at of [...n.attributes]) {
    if (at.localName !== 'href') continue
    if (!SAFE_HREF.test(at.value.trim())) n.removeAttributeNode(at)
    else if (n.localName === 'a') { n.setAttribute('target', '_blank'); n.setAttribute('rel', 'noopener noreferrer') }
  }
}
const cache = new Map<string, Node>()
const keyOf = (el: Element) => `${el.className}|${el.textContent}`
let queue: Promise<unknown> = Promise.resolve()
export function typesetMath(root: ParentNode) {
  const els: Element[] = []
  for (const el of root.querySelectorAll('.math:not([data-typeset])')) {
    const done = cache.get(keyOf(el))
    if (done) { el.replaceChildren(done.cloneNode(true)); (el as HTMLElement).dataset.typeset = '' } else els.push(el)
  }
  if (!els.length) return
  queue = queue.then(load).then(() => {
    const live = els.filter((el) => el.isConnected)
    const keys = live.map(keyOf)
    for (const el of live) (el as HTMLElement).dataset.typeset = ''
    const mj = (window as unknown as { MathJax: MJ }).MathJax
    mj.typesetClear()
    return mj.typesetPromise(live).then(() => { live.forEach(safeLinks); live.forEach((el, i) => { if (el.firstElementChild) cache.set(keys[i]!, el.firstElementChild.cloneNode(true)) }) })
  }).catch(() => {})
}
/** Settles once every math element queued so far is typeset (or given up on) */
export const mathReady = () => queue
/** Whether math in `root` is still to be drawn (it changes the note's size once it is) */
export const mathPending = (root: ParentNode) => [...root.querySelectorAll('.math')].some((m) => !m.querySelector('mjx-container'))
