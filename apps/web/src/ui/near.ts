// A board with a lot on it: a card's body (its note, its rows) is in the page only near sight, an empty room as high in its place
// (corecat's NearList, useNear: components/long-list). The cards themselves always are, so boxes, drags, drops and the board's height go
// on as they do. A board with no more than WHOLE rows has them all in the page, as ever.
import type { LongListHandle } from '@corecat/ui/components/long-list'
import { allLinks } from './links'
import { locate, type Group, type Item } from '../data/model'
import { current } from '../data/store'
import { items as picks } from './selection'

const WHOLE = 300
/** `from` for each of a board's columns */
export const wholeUpTo = (groups: Group[]) => {
  let n = 0
  for (const g of groups) if (!g.collapsed && (n += allLinks(g.items).length) > WHOLE) return 0
  return Infinity
}

/** The card on the board a link or folder is in */
export const cardOf = (id: string) => locate(current(), id)?.ancestors.find((a) => a.type === 'group')?.id ?? null

// (the cards rows are picked in: kept whole, for a drag to carry those rows. Asked of each card at each scroll: worked out once)
let cards: { picked: ReadonlySet<string>; doc: unknown; ids: Set<string | null> } | null = null
export const keepCard = (id: string) => {
  const picked = picks.get()
  if (!picked.size) return false
  if (cards?.picked !== picked || cards.doc !== current()) cards = { picked, doc: current(), ids: new Set([...picked].map(cardOf)) }
  return cards.ids.has(id)
}

/** About how high a card's body is, not seen yet (app.css: a row's padding and line; a note's lines are only guessed) */
export function bodyHeight(g: Group, narrow: boolean) {
  const row = narrow ? 36 : 26
  const rows = (list: Item[]): number => list.reduce((h, n) => h + row + (n.type === 'folder' && !n.collapsed ? (n.items.length ? rows(n.items) : 22) : 0), 0)
  const note = g.note ? 17 + 18 * g.note.split('\n').reduce((n, line) => n + Math.max(1, Math.ceil(line.length / 40)), 0) : 0
  return note + Math.max(30, 8 + rows(g.items))
}

// the board's columns, to have a card's body there now
const columns = new Set<LongListHandle>()
export const column = (h: LongListHandle | null) => { if (h) columns.add(h); return () => { if (h) columns.delete(h) } }
/** Card `id`'s body in the page now, for a moment at least: to find a row in it, and scroll to that */
export const bringCard = (id: string) => { for (const c of columns) if (c.bring(id)) return }
