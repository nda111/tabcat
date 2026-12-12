// A symbol or a name that changes where it's shown, as 1.x's (growCard, morphSymbols, showPreview's springs; relabel, ghostOver):
// - a symbol: the new one springs in while the old one shrinks away where it was; what's beside it (a card's name and tools) slides
//   over rather than jumps when the symbol's room opens or closes. Whatever changed it: the editor's draft, a save, an undo, another
//   browser (useSymbolSwap, in each place a symbol is drawn).
// - a name changed elsewhere (another browser, through sync; another dashboard here): the old fades out where it was as the new fades
//   in (watchNames). Typed here, it just changes, as in 1.x.
// The old is a copy laid over the page (fixed, below dialogs) with how it looked kept on it, so it looks the same wherever it's drawn.
// Nothing moves while the app is still (stillNow()).
import { useLayoutEffect, useRef, type RefObject } from 'react'
import { easeOutSoft, stillNow, transitions } from '@corecat/ui/motion'
import { walk } from '../data/model'
import * as store from '../data/store'

const ms = (t: { duration: number }) => t.duration * 1000
const curve = (c: readonly number[]) => `cubic-bezier(${c.join(', ')})`
// (1.x's spring: a little past, and back)
const SPRING = 'cubic-bezier(.34, 1.32, .64, 1)'
const KEPT = ['display', 'placeItems', 'alignItems', 'justifyContent', 'width', 'height', 'fontSize', 'fontWeight', 'fontFamily', 'lineHeight', 'letterSpacing',
  'color', 'backgroundColor', 'borderRadius', 'objectFit', 'verticalAlign', 'whiteSpace', 'overflow', 'textOverflow', 'textAlign'] as const

/** A copy of `el` that looks as it does here, wherever it's put */
export function frozen(el: HTMLElement) {
  const copy = el.cloneNode(true) as HTMLElement
  const from = [el, ...el.querySelectorAll<HTMLElement>('*')], to = [copy, ...copy.querySelectorAll<HTMLElement>('*')]
  from.forEach((e, i) => {
    const cs = getComputedStyle(e), twin = to[i]!
    for (const k of KEPT) twin.style[k] = cs[k]
    twin.removeAttribute('id')
    twin.removeAttribute('data-id')
  })
  copy.setAttribute('aria-hidden', 'true')
  return copy
}
/** `copy` laid over the page at `at`, fading (and shrinking, for a symbol) away, then gone */
function leave(copy: HTMLElement, at: DOMRect, shrink: boolean) {
  copy.classList.add('swap-leaving')
  Object.assign(copy.style, { left: `${at.left}px`, top: `${at.top}px`, width: `${at.width}px`, height: `${at.height}px`, margin: '0' })
  document.body.append(copy)
  const a = copy.animate(shrink ? [{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'scale(.6)' }] : [{ opacity: 1 }, { opacity: 0 }],
    shrink ? { duration: ms(transitions.fast), easing: 'ease-in', fill: 'forwards' } : { duration: ms(transitions.base), easing: 'ease-in-out', fill: 'forwards' })
  a.finished.catch(() => {}).then(() => copy.remove())
}
const springIn = (el: Element) => el.animate([{ opacity: 0, transform: 'scale(.6)' }, { opacity: 1, transform: 'none' }], { duration: ms(transitions.base), easing: SPRING })

type Snap = { copy: HTMLElement | null; rect: DOMRect | null; beside: number | null }
/**
 * In a place a symbol is drawn, node `id`'s (another node there now: no swap, it's just shown): `key` says what it shows (another: it changed), `root` is what holds it there (drawn the same, whatever
 * the symbol), `sym` finds the symbol in it (none: no symbol), `beside` what's beside it, to slide over (a card's name and tools).
 */
export function useSymbolSwap(id: string, key: string, root: RefObject<HTMLElement | null>, sym: string, beside?: string) {
  key = `${id}\n${key}`
  const shown = useRef(key)
  const snap = useRef<Snap | null>(null)
  // (looked at while drawing, before the page changes: the old symbol, as it is)
  if (key === shown.current) snap.current = null
  else if (!snap.current && root.current && shown.current.split('\n')[0] === id) {
    const box = root.current, el = box.querySelector<HTMLElement>(sym), next = beside ? box.querySelector<HTMLElement>(beside) : null
    const rect = el?.getBoundingClientRect() ?? null
    snap.current = { copy: el && rect?.width && !stillNow() ? frozen(el) : null, rect, beside: next ? next.getBoundingClientRect().left - box.getBoundingClientRect().left : null }
  }
  useLayoutEffect(() => {
    if (key === shown.current) return
    const other = shown.current.split('\n')[0] !== id
    shown.current = key
    const was = snap.current, box = root.current
    snap.current = null
    if (other || !was || !box || stillNow()) return
    if (was.copy && was.rect) leave(was.copy, was.rect, true)
    const now = box.querySelector<HTMLElement>(sym)
    if (now) springIn(now)
    const next = beside ? box.querySelector<HTMLElement>(beside) : null
    if (next && was.beside != null) {
      const dx = was.beside - (next.getBoundingClientRect().left - box.getBoundingClientRect().left)
      if (Math.abs(dx) >= 0.5) next.animate([{ transform: `translateX(${dx}px)` }, { transform: 'none' }], { duration: ms(transitions.base), easing: curve(easeOutSoft) })
    }
  }, [key]) // eslint-disable-line react-hooks/exhaustive-deps
}

// ---- names changed elsewhere ----
/** Where node `id`'s name is shown: its own .name (in the sidebar, a tab, a card, a row), and the heading's for the workspace open */
function namesOf(id: string) {
  const q = CSS.escape(id)
  return [...document.querySelectorAll<HTMLElement>(`#ws-list [data-id="${q}"], #cat-bar [data-id="${q}"], #board [data-id="${q}"], #ws-head[data-ws="${q}"]`)]
    .flatMap((el) => [...el.querySelectorAll<HTMLElement>('.name, h1')].filter((x) => x.closest('[data-id], #ws-head') === el))
}
/** Once, at the start: names another browser or dashboard changed cross-fade */
export function watchNames() {
  return store.listen((after, steps, how, before) => {
    if (!steps.length || (how.by !== 'remote' && !how.peer) || document.hidden || stillNow()) return
    const was = new Map<string, string>()
    walk(before.workspaces, (n) => was.set(n.id, n.name))
    const changed: string[] = []
    walk(after.workspaces, (n) => { const w = was.get(n.id); if (w !== undefined && w !== n.name) changed.push(n.id) })
    if (!changed.length || changed.length > 200) return
    // (as they are now, before the page is drawn again)
    const olds = changed.flatMap((id) => namesOf(id).map((el, i) => ({ id, i, text: el.textContent, rect: el.getBoundingClientRect(), copy: frozen(el) })))
    requestAnimationFrame(() => {
      for (const o of olds) {
        const el = namesOf(o.id)[o.i]
        if (!el || el.textContent === o.text || !o.rect.width) continue
        leave(o.copy, o.rect, false)
        el.animate([{ opacity: 0 }, { opacity: 1 }], { duration: ms(transitions.base), easing: 'ease-in-out' })
      }
    })
  })
}
