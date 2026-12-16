// What's picked on the dashboard, by corecat's lists (lib/list, lib/selection: click, Ctrl/⌘-click, Shift-click, a box, keys):
// - groups: the cards, across all the board's columns (one selection, so they move between columns);
// - items: links and folders, across all cards and folders (rows move between them);
// - workspaces and categories: each list its own.
// Groups or items, not both: picking one kind lets go of the other. Delete deletes what's picked (Board.tsx, menus.tsx); Esc, or a
// click on empty space, lets go.
// Cards and rows take clicks as 1.x did: each list's `click` is 1.x's rule (Board.tsx's columns, Items.tsx). While cards are picked,
// the page is in 1.x's select mode (body.select-mode: the cards' buttons and links still, a click anywhere on a card picks or unpicks
// it). A thing on its way out (an exit animation) is marked `LEAVING`: corecat lands nothing on it.
import { useSyncExternalStore } from 'react'
import type { useList } from '@corecat/ui/lib/list'
import { createSelection } from '@corecat/ui/lib/selection'
import { boxing, marquee } from '@corecat/ui/lib/marquee'
import { locate } from '../data/model'
import { current } from '../data/store'

/** What a list gives each of its things (corecat lib/list) */
export type ItemProps = ReturnType<ReturnType<typeof useList<unknown>>['item']>

/** Laid over a thing of a list on its way out: still drawn for its exit, but not one of the list's to press or land on */
export const LEAVING = { 'data-leaving': '', inert: true } as const

export const groups = createSelection('groups')
export const items = createSelection('items')
export const workspacePicks = createSelection('workspaces')
export const categoryPicks = createSelection('categories')

// (while a box is drawn, only what it covers changes: the select mode, its dimming, and the other kind let go of wait until it's let go,
// or they'd come and go each time the box reaches a card and leaves it)
const selectMode = () => { if (!boxing.get()) document.body.classList.toggle('select-mode', groups.get().size > 0) }
groups.subscribe(() => {
  if (!boxing.get() && groups.get().size && items.get().size) items.clear()
  selectMode()
})
items.subscribe(() => { if (!boxing.get() && items.get().size && groups.get().size) groups.clear() })
boxing.subscribe(selectMode)

export function clearSelection() { groups.clear(); items.clear() }

// (everything picked, of any kind: a phone's Back lets go of it before it leaves the page (App.tsx))
const all = [groups, items, workspacePicks, categoryPicks]
export const clearAllPicks = () => { for (const sel of all) sel.clear() }
const anyPicked = () => all.some((sel) => sel.get().size > 0)
export const useAnyPicked = () => useSyncExternalStore((fn) => { const stops = all.map((sel) => sel.subscribe(fn)); return () => stops.forEach((stop) => stop()) }, anyPicked)

// (workspaces and category tabs, picked: a press anywhere else, without Ctrl/⌘ or Shift, lets go of them, as a desktop's lists do. A
// press on one of those picked keeps them (it may drag them all); one in a menu is the menu's)
if (typeof window !== 'undefined') addEventListener('pointerdown', (e) => {
  if (e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey) return
  const at = e.target as Element | null
  if (at?.closest('[role=menu], [data-slot=context-menu-content], [role=dialog]')) return
  for (const sel of [workspacePicks, categoryPicks]) {
    if (!sel.get().size) continue
    if (sel === workspacePicks && at?.closest('#sidebar') && !at.closest('[data-pick], button, a, input')) continue // (Sidebar's box, or its click)
    const on = at?.closest<HTMLElement>('[data-pick][data-picked]')
    if (on && sel.has(on.dataset.key!)) continue
    sel.clear()
  }
}, true)
/** Without those inside another of them (a link in a picked folder goes with the folder) */
export const outermost = (ids: string[]) => ids.filter((x) => !ids.some((o) => o !== x && locate(current(), x)?.ancestors.some((a) => a.id === o)))

// (a list's move being drawn now: corecat glides it, so motion's layout glide is off for it; on again from the next frame)
let moving = false
export const movingNow = () => moving
export function asMove<T>(fn: () => T): T {
  moving = true
  requestAnimationFrame(() => requestAnimationFrame(() => { moving = false }))
  return fn()
}

/** A press that may start a box (corecat's marquee, which keeps the focus where it was): a field that has the focus (the search) let
 *  go first, so it knows it was clicked away from */
export function letGoOfField(e: { target: EventTarget | null }) {
  const f = document.activeElement
  if (f instanceof HTMLElement && f.matches('input, textarea, [contenteditable=""], [contenteditable=true]') && !f.contains(e.target as Node)) f.blur()
}

/** corecat's marquee, a field that has the focus let go first (`letGoOfField`) */
export const drawBox: typeof marquee = (e, opts) => {
  if ('target' in e) letGoOfField(e as { target: EventTarget | null })
  return marquee(e, opts)
}

/** The box a list starts on this press (corecat lib/list's own, which it doesn't say how to draw), drawn with `className` too */
export function boxLook(className: string) {
  const on = () => document.querySelector('.corecat-marquee')?.classList.add(className)
  const off = () => { removeEventListener('pointermove', on); removeEventListener('pointerup', off); removeEventListener('pointercancel', off) }
  addEventListener('pointermove', on)
  addEventListener('pointerup', off)
  addEventListener('pointercancel', off)
}
