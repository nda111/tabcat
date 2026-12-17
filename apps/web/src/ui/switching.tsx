// Another workspace or category, as 1.x's switchBoard and switchCats (its app.js):
// - the board (BoardSwitch): the cards there leave as if deleted (fading, shrinking a little, quickly), then the new ones arrive as if
//   added, one after another (fading in, springing up from a little smaller). The old cards are a copy laid over the board, the new
//   board drawn at once under it, its cards held back until the old are gone.
// - the workspace's heading and categories (useWorkspaceSwitch): the old tabs fade out where they were as the new ones settle in from
//   just above, one after another; the old heading fades out where it was as the new one fades in with the first tab. (+ glides to its
//   new place: Board.tsx's CategoryBar.) 1.x put the new heading in at once; here it cross-fades along with the tabs.
// Nothing moves while the app is still (stillNow()).
import { Component, createRef, useLayoutEffect, useRef, type ReactNode, type RefObject } from 'react'
import { easeOutSoft, stillNow } from '@corecat/ui/motion'
import { frozen } from './swap'

const curve = (c: readonly number[]) => `cubic-bezier(${c.join(', ')})`
// (1.x's: SPRING, its spring with a little past; EASE_OUT, tabcat's soft landing; going, quick off and away)
export const SPRING_CURVE = [0.34, 1.32, 0.64, 1] as const
const SPRING = curve(SPRING_CURVE)
const EASE_OUT = curve(easeOutSoft)
const GOING = 'cubic-bezier(.4, 0, 1, 1)'
/** 1.x's switchBoard: the old cards leave (ms), the new arrive (ms), each this much after the one before (ms, up to the tenth) */
export const BOARD = { leave: 150, arrive: 340, stagger: 25 }
/** 1.x's switchCats: the old tabs fade (ms), the new settle in (ms) after a moment (ms), each this much after the one before (up to the eighth) */
export const CATS = { leave: 180, arrive: 320, delay: 60, stagger: 30 }
const CARDS = '.tc-group, .add-group, .empty'

type Copy = { copy: HTMLElement; scrolled: [HTMLElement, number, number][] }
/** The board, `of` what (workspace/category): another, its cards leave and the new ones arrive. Its box has to be placed itself ("relative"). */
export class BoardSwitch extends Component<{ of: string; className?: string; children: ReactNode }> {
  box = createRef<HTMLDivElement>()
  override getSnapshotBeforeUpdate(before: { of: string }): Copy | null {
    const board = this.box.current?.querySelector<HTMLElement>(':scope > .board')
    if (before.of === this.props.of || stillNow() || !board) return null
    // (not found by what the page looks for; scrolled as it is, a note in it too; without the slim bars, which only show while scrolling)
    const copy = board.cloneNode(true) as HTMLElement, from = [board, ...board.querySelectorAll<HTMLElement>('*')], to = [copy, ...copy.querySelectorAll<HTMLElement>('*')]
    const scrolled: [HTMLElement, number, number][] = []
    from.forEach((e, i) => {
      const twin = to[i]!
      if (e.scrollTop || e.scrollLeft) scrolled.push([twin, e.scrollTop, e.scrollLeft])
      // (nor taken for one of a list's things: corecat lib/list, lib/drag)
      for (const name of ['id', 'data-id', 'role', 'name', 'aria-label', 'data-pick', 'data-key', 'data-list', 'data-picked', 'data-cursor']) twin.removeAttribute(name)
    })
    copy.querySelectorAll('.corecat-thumb, [data-fading]').forEach((e) => e.remove())
    copy.dataset.fading = ''
    copy.inert = true
    copy.ariaHidden = 'true'
    Object.assign(copy.style, { position: 'absolute', inset: '0', zIndex: '15', pointerEvents: 'none', margin: '0', width: 'auto', height: 'auto', overflow: 'hidden', background: 'transparent' })
    return { copy, scrolled }
  }
  override componentDidUpdate(_: unknown, __: unknown, was: Copy | null) {
    if (!was) return
    const box = this.box.current!, { copy } = was
    box.querySelectorAll(':scope > [data-fading]').forEach((e) => e.remove())
    box.append(copy)
    for (const [e, top, left] of was.scrolled) { e.scrollTop = top; e.scrollLeft = left }
    // the old cards: from how they show (a hidden New group card stays hidden), fading and shrinking away
    const old = [...copy.querySelectorAll<HTMLElement>(CARDS)].filter((e) => e.getClientRects().length && getComputedStyle(e).opacity !== '0')
    const leaving = old.map((e) => e.animate([{ opacity: getComputedStyle(e).opacity, transform: 'none' }, { opacity: 0, transform: 'scale(.92)' }],
      { duration: BOARD.leave, easing: GOING, fill: 'forwards' }))
    const gone = () => copy.remove()
    if (leaving.length) Promise.all(leaving.map((a) => a.finished)).then(gone, gone)
    else gone()
    // the new ones, once those have gone: the groups, or an empty category's grey New group card
    const wait = leaving.length ? BOARD.leave : 0
    const board = box.querySelector<HTMLElement>(':scope > .board')
    if (!board) return
    const now = [...board.querySelectorAll<HTMLElement>(board.classList.contains('empty-cat') ? '.col:first-child .add-group, .empty' : '.tc-group, .empty')]
    now.forEach((e, i) => {
      e.animate([{ opacity: 0, transform: 'scale(.94)' }, { opacity: 1, transform: 'none' }],
        { duration: BOARD.arrive, easing: SPRING, delay: wait + Math.min(i, 10) * BOARD.stagger, fill: 'backwards' })
    })
  }
  override render() {
    return <div ref={this.box} className={this.props.className}>{this.props.children}</div>
  }
}

type Snap = { tabs: { copy: HTMLElement; left: number; top: number; width: number; height: number }[]; head: { copy: HTMLElement; rect: DOMRect }[] }
const HEAD = ':scope > .ws-title > .ws-sym, :scope > .ws-title > h1, :scope > .desc'
/** Another workspace in `main` (#main): its heading cross-fades and its category tabs fade over, as 1.x's switchCats */
export function useWorkspaceSwitch(ws: string, main: RefObject<HTMLElement | null>) {
  const shown = useRef(ws)
  const snap = useRef<Snap | null>(null)
  // (looked at while drawing, before the page changes: the tabs and the heading as they are)
  if (ws === shown.current) snap.current = null
  else if (!snap.current && main.current && !stillNow()) {
    const barBox = main.current.querySelector<HTMLElement>('.cat-bar-box'), at = barBox?.getBoundingClientRect()
    const head = main.current.querySelector<HTMLElement>('#ws-head')
    snap.current = {
      tabs: at ? [...barBox!.querySelectorAll<HTMLElement>('#cat-bar .cat-tab')].flatMap((tab) => {
        const r = tab.getBoundingClientRect()
        if (!r.width) return []
        const copy = tab.cloneNode(true) as HTMLElement
        for (const e of [copy, ...copy.querySelectorAll<HTMLElement>('*')]) for (const name of ['id', 'data-id', 'role', 'aria-selected', 'data-pick', 'data-key', 'data-picked', 'data-cursor']) e.removeAttribute(name)
        copy.classList.replace('cat-tab', 'cat-tab-leaving') // (not found as a tab: looks as one, app.css)
        return [{ copy, left: r.left - at.left, top: r.top - at.top, width: r.width, height: r.height }]
      }) : [],
      head: head ? [...head.querySelectorAll<HTMLElement>(HEAD)].flatMap((el) => { const rect = el.getBoundingClientRect(); return rect.width ? [{ copy: frozen(el), rect }] : [] }) : [],
    }
  }
  useLayoutEffect(() => {
    if (ws === shown.current) return
    shown.current = ws
    const was = snap.current, box = main.current
    snap.current = null
    if (!was || !box || stillNow()) return
    const fadeOut = (copy: HTMLElement) => copy.animate([{ opacity: 1 }, { opacity: 0 }], { duration: CATS.leave, easing: 'ease-out', fill: 'forwards' })
      .finished.catch(() => {}).then(() => copy.remove())
    // the old tabs fade out where they were (over the bar, clipped by it as it is)
    const barBox = box.querySelector<HTMLElement>('.cat-bar-box')
    if (barBox) for (const t of was.tabs) {
      t.copy.dataset.fading = ''
      t.copy.inert = true
      t.copy.ariaHidden = 'true'
      Object.assign(t.copy.style, { position: 'absolute', left: `${t.left}px`, top: `${t.top}px`, width: `${t.width}px`, height: `${t.height}px`, margin: '0', pointerEvents: 'none', zIndex: '15', boxSizing: 'border-box' })
      barBox.append(t.copy)
      fadeOut(t.copy)
    }
    // the new ones settle in from just above, one after another
    box.querySelectorAll<HTMLElement>('#cat-bar .cat-tab').forEach((tab, i) => tab.animate([{ opacity: 0, transform: 'translateY(-10px)' }, { opacity: 1, transform: 'none' }],
      { duration: CATS.arrive, easing: EASE_OUT, delay: CATS.delay + Math.min(i, 8) * CATS.stagger, fill: 'backwards' }))
    // the heading: the old fades out where it was, the new fades in with the first tab
    for (const h of was.head) {
      h.copy.classList.add('swap-leaving')
      h.copy.dataset.fading = ''
      Object.assign(h.copy.style, { left: `${h.rect.left}px`, top: `${h.rect.top}px`, width: `${h.rect.width}px`, height: `${h.rect.height}px`, margin: '0' })
      document.body.append(h.copy)
      fadeOut(h.copy)
    }
    box.querySelector('#ws-head')?.querySelectorAll<HTMLElement>(HEAD).forEach((el) => el.animate([{ opacity: 0 }, { opacity: 1 }],
      { duration: CATS.arrive, easing: EASE_OUT, delay: CATS.delay, fill: 'backwards' }))
  }, [ws]) // eslint-disable-line react-hooks/exhaustive-deps
}
