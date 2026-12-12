// A group's note, as 1.x had it (its renderGroup, startNoteEdit, saveNote, holdNote / growNote): markdown (notes.ts; math typeset by
// math.ts), or, being written, the text itself in an editor as tall as its lines. A click on the note (not on a link or a task's box)
// writes it, as do the card's note button and its menu's Note (N); Ctrl+Enter, Esc or leaving it keeps what's written (unchanged, nothing).
// A task's box ticks it (one step to undo): the box fills, the tick pops, the strike sweeps across (note.css).
// Between the two the note grows or shrinks from the other's height while its text fades in over the other's fading out; held at the
// other's height while the board is measured, so what is below gets no slide of its own and just follows. One note is written at a time.
import { useEffect, useLayoutEffect, useReducer, useRef, useState, useSyncExternalStore } from 'react'
import { easeOutSoft, stillNow, transitions } from '@corecat/ui/motion'
import { scrollFeel } from '@corecat/ui/lib/scroll-feel'
import { patchNode } from '../data/actions'
import { readOnly } from '../data/shares'
import { current } from '../data/store'
import { words } from '../i18n'
import { mathPending, mathReady, typesetMath } from './math'
import { renderMarkdown, toggleTask } from './notes'
import './note.css'

const nw = words({
  placeholder: 'Markdown note…  (Ctrl+Enter to save)', clickTip: 'Click to edit note',
}, {
  placeholder: '마크다운 노트…  (Ctrl+Enter로 저장)', clickTip: '클릭해서 노트 수정',
})

// (1.x's own numbers, which @corecat/ui/motion doesn't have: the swap's spring (its .34s is transitions.panel's), the text's fade and the
// old text's going; closing up, easeOutSoft. Documented exceptions, as the search dock's.)
const SPRING = 'cubic-bezier(.34, 1.32, .64, 1)'
const GROW_MS = transitions.panel.duration * 1000
const SHUT_MS = 280
const FADE = { duration: 240, easing: 'ease-out' }
const GHOST_MS = 200
const EASE_OUT = `cubic-bezier(${easeOutSoft.join(', ')})`

// ---------- which note is being written ----------
let open: string | null = null
let flush: (() => void) | null = null // (the open editor's: keeps what's written)
const heard = new Set<() => void>()
const tell = () => heard.forEach((f) => f())
const listen = (f: () => void) => { heard.add(f); return () => void heard.delete(f) }

// what the note looked like just before the swap, for the one drawn in its place to grow from
type Morph = { id: string; edit: boolean; height: number; ghost: HTMLElement | null; at: number }
let morph: Morph | null = null
const noteOf = (id: string) => document.querySelector<HTMLElement>(`.group[data-id="${CSS.escape(id)}"] .group-body > :is(.note, .note-edit)`)

/** A copy of the note / editor to fade out over its replacement (text only: no background or border) */
function ghostOf(el: HTMLElement | null) {
  if (!el) return null
  const g = el.cloneNode(true) as HTMLElement
  if (el instanceof HTMLTextAreaElement) { const t = g as HTMLTextAreaElement; t.value = el.value; t.readOnly = true; t.tabIndex = -1 }
  g.removeAttribute('title')
  g.removeAttribute('data-note')
  g.classList.add('note-ghost')
  g.inert = true
  g.ariaHidden = 'true'
  return g
}
function remember(id: string, edit: boolean) {
  const el = noteOf(id)
  morph?.ghost?.remove()
  morph = { id, edit, height: el ? el.getBoundingClientRect().height : 0, ghost: stillNow() ? null : ghostOf(el), at: performance.now() }
}

/** The note of group `id` written (in a workspace this account only views, not); the one being written before is kept first */
export function startNote(id: string) {
  if (readOnly(current(), id)) return
  flush?.()
  remember(id, true)
  open = id
  tell()
}
function stopNote(id: string) {
  if (open !== id) return
  remember(id, false)
  open = null
  flush = null
  tell()
}
/** Whether group `id`'s note is being written */
export const useNoting = (id: string) => useSyncExternalStore(listen, () => open === id, () => false)

// a task just ticked (or unticked): it animates in the note drawn for it, carrying on from where it was in one drawn for it before
let ticked: { id: string; line: number; done: boolean; at: number } | null = null

/**
 * Code and display math wider than the card scroll sideways in it with give at their ends and tabcat's slim bar along their bottom, not
 * the browser's (corecat scroll-feel, axis x). Each is put in a box (.note-x) that clips it and holds its bar. Only what goes sideways is
 * theirs: the wheel's up and down and a finger go on to the board (scroll-feel's axis x would take the wheel's up and down as sideways,
 * as a row of tabs does: hidden from it while it looks). Returns what takes them away.
 */
function sideways(note: HTMLElement) {
  const feels: { destroy(): void }[] = [], gone = new AbortController(), on = { signal: gone.signal }
  const attach = (el: HTMLElement) => {
    if (el.parentElement?.classList.contains('note-x')) return
    const box = document.createElement('div'), thumb = document.createElement('div')
    box.className = 'note-x'
    thumb.className = 'corecat-thumb'
    thumb.hidden = true
    thumb.append(document.createElement('div'))
    el.replaceWith(box)
    box.append(el, thumb)
    // (a wheel turned up or down, or a finger, kept from the sideways scroll-feel while it's on its way through: restored after it)
    const hide = (e: Event) => {
      if (e instanceof WheelEvent ? !e.shiftKey && Math.abs(e.deltaY) >= Math.abs(e.deltaX) : true) {
        if (e instanceof WheelEvent) Object.defineProperties(e, { deltaY: { value: 0, configurable: true }, deltaX: { value: 0, configurable: true } })
        else Object.defineProperty(e, 'touches', { value: { length: 0 }, configurable: true })
      }
    }
    const show = (e: Event) => { for (const k of ['deltaX', 'deltaY', 'touches']) delete (e as unknown as Record<string, unknown>)[k] }
    for (const type of ['wheel', 'touchstart']) {
      box.addEventListener(type, hide, { ...on, capture: true, passive: true })
      box.addEventListener(type, show, { ...on, passive: true })
    }
    feels.push(scrollFeel(el, thumb, { axis: 'x', keys: false }))
  }
  const math = () => note.querySelectorAll<HTMLElement>('.math.display').forEach(attach)
  note.querySelectorAll<HTMLElement>('pre').forEach(attach)
  // (math once it's typeset: as wide as it will be)
  if (mathPending(note)) void mathReady().then(() => { if (!gone.signal.aborted) math() })
  else math()
  return () => { gone.abort(); feels.forEach((f) => f.destroy()) }
}

const NO_BOX = { paddingTop: '0px', paddingBottom: '0px', borderBottomWidth: '0px' }
// (for keyframes: a border between 0 and 1px is drawn 1px wide, so a -1px margin takes its place back while it fades)
const NONE = { height: '0px', paddingTop: '0px', paddingBottom: '0px', borderBottomColor: 'transparent', marginBottom: '-1px' }

export function Note({ id, note, editing }: { id: string; note: string; editing: boolean }) {
  const el = useRef<HTMLElement | null>(null)
  // (what was just written or ticked, shown at once while it's kept)
  const [shown, setShown] = useState<string | null>(null)
  const [, redraw] = useReducer((n: number) => n + 1, 0)
  const closing = useRef(false) // (emptied: a blank stand-in closes up in its place, so nothing below jumps)
  const value = shown ?? note
  const html = value ? renderMarkdown(value) : ''

  if (!editing && !value && morph?.id === id && !morph.edit && performance.now() - morph.at < 600) closing.current = true

  const keep = (to: string) => {
    if (to === note) return
    setShown(to)
    void patchNode(id, { note: to }, 'note').finally(() => setShown(null))
  }
  const save = (written: string) => { if (open !== id) return; keep(written); stopNote(id) }
  useEffect(() => {
    if (editing) flush = () => (el.current as HTMLTextAreaElement | null)?.blur()
  })
  // (gone while written: its card deleted, say)
  useEffect(() => () => { if (open === id) { open = null; flush = null; tell() } }, [id])

  useLayoutEffect(() => {
    if (!editing) return
    const ta = el.current as HTMLTextAreaElement | null
    if (!ta) return
    ta.focus({ preventScroll: true })
    ta.setSelectionRange(ta.value.length, ta.value.length)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [editing])

  // math, typeset; a task just ticked, animated
  useLayoutEffect(() => {
    const box = el.current
    if (editing || !box || !html) return
    typesetMath(box)
    const tick = ticked?.id === id && performance.now() - ticked.at < 600 ? ticked : null
    const li = tick && box.querySelector(`input[data-line="${tick.line}"]`)?.closest('li')
    if (li && !stillNow()) {
      li.classList.add(tick!.done ? 'ticking' : 'unticking')
      li.style.setProperty('--since', `${tick!.at - performance.now()}ms`)
    }
    return sideways(box)
  }, [editing, html, id])

  // the swap: from the other's height to its own
  useLayoutEffect(() => {
    const m = morph
    if (!m || m.id !== id || m.edit !== editing || performance.now() - m.at > 600) return
    morph = null
    const node = el.current
    const { height, ghost } = m
    const items = node?.parentElement?.querySelector(':scope > .items > *')
    // (in an empty group the whole body opens and closes instead, with the editor: Folds)
    if (!node || stillNow() || (!height && !items)) { ghost?.remove(); if (closing.current) { closing.current = false; redraw() } return }
    Object.assign(node.style, { height: `${height}px`, minHeight: '0', overflow: 'hidden' }, height ? {} : NO_BOX)
    if (ghost) {
      const r = node.getBoundingClientRect()
      Object.assign(ghost.style, { left: `${r.left}px`, top: `${r.top}px`, width: `${r.width}px`, height: `${height}px` })
      document.body.append(ghost)
    }
    const hidden = !editing ? [...node.children] as HTMLElement[] : []
    const grow = () => {
      if (!node.isConnected) { ghost?.remove(); return }
      Object.assign(node.style, { height: '', minHeight: '' }, height ? {} : { paddingTop: '', paddingBottom: '', borderBottomWidth: '' })
      const gone = node.classList.contains('note-spacer')
      const to = gone ? 0 : node.getBoundingClientRect().height
      node.style.minHeight = '0' // (the editor's min-height would cut the start of the morph)
      node.animate([height ? { height: `${height}px` } : NONE, gone ? NONE : { height: `${to}px` }], { duration: gone ? SHUT_MS : GROW_MS, easing: gone ? EASE_OUT : SPRING })
        .finished.catch(() => {}).then(() => {
          if (gone) { closing.current = false; redraw() } else { node.style.overflow = ''; node.style.minHeight = '' }
        })
      if (node instanceof HTMLTextAreaElement) node.animate([{ color: 'transparent' }, { color: getComputedStyle(node).color }], FADE)
      else for (const child of hidden) { child.style.opacity = ''; child.animate([{ opacity: 0 }, { opacity: 1 }], FADE) }
      ghost?.animate([{ opacity: 1, height: `${height}px` }, { opacity: 0, height: `${to}px` }], { ...FADE, duration: GHOST_MS, fill: 'forwards' })
        .finished.catch(() => {}).then(() => ghost.remove())
    }
    // (after the board has been measured, the note at the other's height; math changes the note's size once typeset: held until then, so
    // it goes straight to its final size)
    if (mathPending(node)) {
      for (const child of hidden) child.style.opacity = '0'
      void mathReady().then(() => requestAnimationFrame(grow))
    } else requestAnimationFrame(grow)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [editing])

  if (editing) {
    return (
      <textarea ref={(n) => { el.current = n }} className="note-edit" defaultValue={note} placeholder={nw('placeholder')} spellCheck={false}
        onBlur={(e) => save(e.currentTarget.value)}
        onKeyDown={(e) => { if (e.key === 'Escape' || (e.key === 'Enter' && (e.ctrlKey || e.metaKey))) { e.preventDefault(); e.stopPropagation(); e.currentTarget.blur() } }} />
    )
  }
  if (!value) return closing.current ? <div ref={(n) => { el.current = n }} className="note-spacer" /> : null
  const ro = readOnly(current(), id)
  return (
    <div ref={(n) => { el.current = n }} className="note" data-note="" title={ro ? undefined : nw('clickTip')} dangerouslySetInnerHTML={{ __html: html }}
      onClick={(e) => {
        const at = e.target as HTMLElement
        if (at.closest('a, .corecat-thumb')) return
        if (at.matches('input[type=checkbox][data-line]')) {
          e.preventDefault()
          const line = +(at as HTMLInputElement).dataset.line!
          if (ro) { void patchNode(id, { note: toggleTask(value, line) }, 'task'); return }
          ticked = { id, line, done: (at as HTMLInputElement).checked, at: performance.now() }
          const to = toggleTask(value, line)
          setShown(to)
          void patchNode(id, { note: to }, 'task').finally(() => setShown(null))
          return
        }
        startNote(id)
      }} />
  )
}
