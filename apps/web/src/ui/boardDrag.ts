// Dragging on the dashboard (D4): what's pressed and moved (links and folders, groups, categories, workspaces, or tabs from the open
// tabs panel) is carried by corecat's drag (lib/drag: the things themselves, see-through; the drop line, what it'd go into lit, the click
// after a drop eaten). A place in a list (rows in a card or folder, cards in a column, category tabs, workspaces) is the list's
// (corecat lib/list: the others make room; Items.tsx, Board.tsx, Sidebar.tsx). Each other part of the page says, by a resolver, what a
// drop over it would be; the board's are here, asked before the lists' (they win where they apply):
//   links and folders: into a folder (the middle of its head), into a group (its card, outside its rows), onto a category's tab (its
//     first group) or a workspace (its first category's first group), onto empty board space (a new group there; past the last
//     column: a new column with a new group)
//   groups: the middle of another card (about half its height: merged, after asking), between two columns (a column opened there),
//     past the last column (a new column), a category's tab, a workspace
//   links, folders, groups and open tabs: onto the category bar's + (a new category made, holding them)
//   categories: onto a workspace.
//   open tabs (from the open tabs panel): as links, saved (between rows by a line, into a folder or group, a new group...).
// Held a second over a category's tab or a workspace, it opens (dwell), for the drop to go where it should there. Sent to another
// category or workspace, what's carried shrinks into its tab, which bumps as it lands.
// Where a merge or a folder's middle is is judged by where things are laid out (without the room the lists make as the pointer moves:
// `home`), so the drop doesn't flicker between going into a thing and making room beside it.
import { createDrag, dwell, type Drop, type Point } from '@corecat/ui/lib/drag'
import { fitsDepth, locate, MAX_COLUMNS, uid, type Category, type Kind, type Node } from '../data/model'
import {
  columnOf, columnsOf, insertColumn, insertPlan, mergeGroups, moveGroups, moveItems, newGroupWith, saveTabsAsGroup,
  sendToCategory, sendToNewCategory, sendToWorkspace,
} from '../data/moves'
import { current } from '../data/store'
import { saveTabs, type Tab } from '../data/tabs'
import { t } from '../i18n'
import { confirmDialog } from './Confirm'
import { getUi, openNew, setUi } from './state'

export type { Drop }
export type Payload =
  | { kind: 'nodes'; type: Kind; ids: string[] }
  | { kind: 'tabs'; tabs: Tab[] }
/** The page's one drag (<html data-dragging> says `tabs` or the type of what's carried) */
export const drag = createDrag<Payload>({ kind: (p) => (p.kind === 'tabs' ? 'tabs' : p.type) })

const body = () => document.body
const hLine = (r: DOMRect, before: boolean) => ({ parent: body(), left: r.left + 4, top: (before ? r.top : r.bottom) - 1, width: r.width - 8, height: 2 })
const idsOf = (p: Payload) => (p.kind === 'nodes' ? p.ids : [])
const inside = (el: Element, p: Payload) => p.kind === 'nodes' && p.ids.some((id) => el.closest(`[data-id="${CSS.escape(id)}"]`))
const catOnBoard = () => { const id = (document.querySelector('#board') as HTMLElement | null)?.dataset.parent; return id ? locate(current(), id)?.node as Category | undefined : undefined }
const beforeIdAt = (list: Element, index: number) => (list.children[index] as HTMLElement | undefined)?.dataset.id ?? null
// (moved by so much now: by the room a list makes while dragging, its own and that of the things it's in)
const shiftOf = (el: Element) => {
  let x = 0, y = 0
  for (let e: Element | null = el; e && e.id !== 'board'; e = e.parentElement) {
    const [tx = 0, ty = 0] = getComputedStyle(e).translate.split(' ').map(parseFloat).filter((n) => !Number.isNaN(n))
    x += tx; y += ty
  }
  return { x, y }
}
/** Where `el` is laid out: where it was as the drag began, whatever room the lists make meanwhile */
export const home = (el: Element) => { const r = el.getBoundingClientRect(), s = shiftOf(el); return new DOMRect(r.left - s.x, r.top - s.y, r.width, r.height) }
/** A card's merge band: its middle, all but this much of its height at the top and at the bottom */
const MERGE_EDGE = 0.26
const within = (r: DOMRect, at: Point, top: number, bottom: number) => at.x >= r.left && at.x <= r.right && at.y > r.top + top && at.y < r.bottom - bottom

/** What a drop of `p` with a parent and a place does: tabs saved there, nodes moved there */
const putThere = (p: Payload, parentId: string, beforeId: string | null) => () => {
  if (p.kind === 'tabs') {
    const parent = locate(current(), parentId)?.node as { items?: Node[] } | undefined
    const at = beforeId ? parent?.items?.findIndex((n) => n.id === beforeId) ?? -1 : -1
    return saveTabs(p.tabs, parentId, at < 0 ? undefined : at)
  }
  return moveItems(p.ids, parentId, beforeId)
}
const newGroup = (p: Payload, cat: Category, column: number, at: { beforeId?: string | null; afterId?: string | null }, newColumn = false) => () =>
  p.kind === 'tabs' ? saveTabsAsGroup(p.tabs, cat.id, column, at, newColumn) : newGroupWith(cat.id, column, at, p.ids, newColumn)

// (the height of an upright line: as far down as the taller of the columns beside it reaches)
function columnLine(cols: Element[], top: number, board: DOMRect) {
  const bottom = Math.max(...cols.map((c) => { const last = [...c.querySelectorAll(':scope > .tc-group')].at(-1); return last ? last.getBoundingClientRect().bottom : top + 66 }))
  return Math.max(40, Math.min(bottom, board.bottom - 12) - top)
}

/** Past the right edge of the last column (fewer than 8): a new column */
function newColumnDrop(p: Payload, at: Point, type: string): Drop | null {
  const board = document.querySelector<HTMLElement>('#board'), cat = catOnBoard()
  if (!board || !cat || type === 'category' || type === 'workspace') return null
  const d = current(), n = columnsOf(d)
  if (n >= MAX_COLUMNS) return null
  const last = [...board.querySelectorAll('.columns > .col')].at(-1)
  if (!last) return null
  const lr = last.getBoundingClientRect(), br = board.getBoundingClientRect()
  const edge = Math.min(lr.right, br.right - board.offsetWidth + board.clientWidth)
  if (lr.right > edge + 1 || at.x < edge - 16 || at.x > br.right || at.y < br.top || at.y > br.bottom) return null
  const line = { parent: body(), left: Math.min(edge + 6, br.right - (board.offsetWidth - board.clientWidth) - 5), top: lr.top, width: 3, height: columnLine([last], lr.top, br) }
  if (type === 'group') return { key: 'new-column', line, run: () => moveGroups(idsOf(p), cat.id, n, {}, true) }
  return { key: 'new-column', line, run: newGroup(p, cat, n, {}, true) }
}

/** A group between two columns (or before the first): a column opened there */
function columnGapDrop(p: Payload, at: Point): Drop | null {
  const board = document.querySelector<HTMLElement>('#board'), cat = catOnBoard()
  if (!board || !cat || p.kind !== 'nodes' || p.type !== 'group') return null
  const cols = [...board.querySelectorAll('.columns > .col')]
  const br = board.getBoundingClientRect()
  const gap = (k: number, line: Drop['line']): Drop | null => insertPlan(current(), cat, k, p.ids) ? { key: `gap:${k}`, line, run: () => insertColumn(p.ids, cat.id, k) } : null
  const first = cols[0]?.getBoundingClientRect()
  if (first && first.left >= br.left - 1 && at.x <= first.left + 8 && at.x >= br.left && at.y >= first.top)
    return gap(0, { parent: body(), left: Math.max(br.left + 2, first.left - 7), top: first.top, width: 3, height: columnLine([cols[0]!], first.top, br) })
  for (let i = 0; i < cols.length - 1; i++) {
    const a = cols[i]!.getBoundingClientRect(), b = cols[i + 1]!.getBoundingClientRect()
    if (at.x < a.right - 8 || at.x > b.left + 8 || at.y < a.top) continue
    return gap(i + 1, { parent: body(), left: (a.right + b.left) / 2 - 1.5, top: a.top, width: 3, height: columnLine([cols[i]!, cols[i + 1]!], a.top, br) })
  }
  return null
}

function itemDrop(p: Payload, at: Point, el: Element, type: string): Drop | null {
  if (el.closest('#tabs-panel')) return null
  const depthOk = (parentId: string) => p.kind !== 'nodes' || type !== 'folder' || p.ids.every((id) => { const n = locate(current(), id)?.node; return !n || fitsDepth(current(), parentId, n) })
  // into a folder: the middle of its head, where it's laid out (its top 30% is before it; a folded one's bottom quarter, after it)
  if (el.closest('#board .tc-group')) for (const head of document.querySelectorAll<HTMLElement>('#board .item.folder > .folder-head')) {
    const item = head.parentElement!
    if (head.closest('.corecat-carried')) continue
    const r = home(head)
    if (!within(r, at, r.height * 0.3, item.classList.contains('collapsed') ? r.height * 0.25 : 0)) continue
    if (inside(item, p) || !depthOk(item.dataset.id!)) return null
    return { key: `in:${item.dataset.id}`, into: head, run: putThere(p, item.dataset.id!, null) }
  }
  const list = el.closest<HTMLElement>('#board .items')
  const item = el.closest<HTMLElement>('#board .item')
  // (links and folders carried: a place among rows is their lists'. Open tabs: shown by a line here)
  const rows = p.kind === 'nodes'
  if (item && !(list && item.contains(list))) {
    if (rows || inside(item, p)) return null
    const parentList = item.parentElement!
    const parentId = parentList.dataset.parent!
    const index = [...parentList.children].indexOf(item)
    const r = (item.dataset.type === 'folder' ? item.querySelector(':scope > .folder-head')! : item).getBoundingClientRect()
    const before = item.dataset.type === 'folder' ? at.y < r.top + r.height * 0.3 : at.y < r.top + r.height / 2
    return { key: `${before ? 'b' : 'a'}:${item.dataset.id}`, line: hLine(r, before), run: putThere(p, parentId, before ? item.dataset.id! : beforeIdAt(parentList, index + 1)) }
  }
  if (list) {
    if (rows || inside(list, p) || !depthOk(list.dataset.parent!)) return null
    return { key: `in:${list.dataset.parent}`, into: list, run: putThere(p, list.dataset.parent!, null) }
  }
  const card = el.closest<HTMLElement>('#board .tc-group')
  if (card) return depthOk(card.dataset.id!) ? { key: `in:${card.dataset.id}`, into: card, run: putThere(p, card.dataset.id!, null) } : null
  const tab = el.closest<HTMLElement>('#cat-bar .cat-tab')
  if (tab) return { key: `cat:${tab.dataset.id}`, into: tab, run: p.kind === 'tabs' ? async () => { const g = firstGroupOf(tab.dataset.id!); if (g) await saveTabs(p.tabs, g) } : () => sendToCategory(p.ids, tab.dataset.id!) }
  const added = newCategoryDrop(p, el)
  if (added) return added
  const ws = el.closest<HTMLElement>('#ws-list .ws-item')
  if (ws) return wsDrop(p, ws)
  const board = el.closest('#board'), cat = catOnBoard()
  if (board && cat) {
    const slot = el.closest<HTMLElement>('.gap-slot')
    if (slot) {
      const g = cat.groups.find((x) => x.id === slot.dataset.before)
      const r = slot.getBoundingClientRect()
      if (g) return { key: `slot:${g.id}`, line: { parent: body(), left: r.left + 4, top: r.top + r.height / 2 - 1, width: r.width - 8, height: 2 }, run: newGroup(p, cat, columnOf(current(), cat, g), { beforeId: g.id }) }
    }
    const col = el.closest<HTMLElement>('.col') ?? board.querySelector<HTMLElement>('.col:last-child')
    if (!col) return null
    const end = columnEnd(cat, col)
    return { key: `new:${col.dataset.col}`, into: col.querySelector('.add-group') ?? undefined, run: newGroup(p, cat, end.column, { afterId: end.afterId }) }
  }
  return null
}
/** The category bar's +: a new category there with what's carried in it, and opened (the user's choice; undone, the page is back on the
 *  category it was on: state.ts openNew) */
function newCategoryDrop(p: Payload, el: Element): Drop | null {
  const add = el.closest<HTMLElement>('#cat-bar .cat-add'), ws = add?.dataset.ws
  if (!add || !ws) return null
  return { key: 'new-category', into: add, run: () => {
    const id = uid(), from = catOnBoard()?.id
    if (p.kind === 'tabs') return saveTabsAsGroup(p.tabs, { newIn: ws, id }, 0, {}).then((made) => { if (made) openNew(ws, id, from) })
    // (there at once, so what's carried lands in its place on the new board)
    const done = sendToNewCategory(p.ids, ws, id)
    openNew(ws, id, from)
    return done
  } }
}
const firstGroupOf = (catId: string) => { const c = locate(current(), catId)?.node as Category | undefined; return c?.groups[0]?.id ?? null }
function wsDrop(p: Payload, ws: HTMLElement): Drop | null {
  if (inside(ws, p)) return null
  const id = ws.dataset.id!
  if (p.kind === 'tabs') return { key: `ws:${id}`, into: ws, run: async () => {
    const w = current().workspaces.find((x) => x.id === id)
    const g = w?.categories[0]?.groups[0]?.id
    if (g) await saveTabs(p.tabs, g)
  } }
  return { key: `ws:${id}`, into: ws, run: () => sendToWorkspace(p.ids, id) }
}
/** The bottom of visible column `col`: after its last group, in that group's own column */
function columnEnd(cat: Category, col: HTMLElement) {
  const last = [...col.querySelectorAll<HTMLElement>(':scope > .tc-group')].at(-1)
  const g = last && cat.groups.find((x) => x.id === last.dataset.id)
  return g ? { column: columnOf(current(), cat, g), afterId: g.id } : { column: +col.dataset.col!, afterId: null }
}

function groupDrop(p: Payload & { kind: 'nodes' }, at: Point, el: Element): Drop | null {
  const cat = catOnBoard()
  const col = cat && el.closest<HTMLElement>('#board .col')
  if (cat && col) {
    // the middle of another card (about half its height), where it's laid out (one card carried): merged into it, after asking.
    // Elsewhere in the column, a place among its cards: the column's list (Board.tsx)
    if (p.ids.length !== 1) return null
    for (const card of col.querySelectorAll<HTMLElement>(':scope > .tc-group[data-key]:not([data-leaving])')) {
      if (card.dataset.key === p.ids[0] || card.classList.contains('corecat-carried')) continue
      const r = home(card)
      if (within(r, at, r.height * MERGE_EDGE, r.height * MERGE_EDGE)) return { key: `merge:${card.dataset.key}`, into: card, run: () => askMerge(p.ids[0]!, card.dataset.key!) }
    }
    return null
  }
  const tab = el.closest<HTMLElement>('#cat-bar .cat-tab')
  if (tab) return tab.dataset.id === cat?.id ? null : { key: `cat:${tab.dataset.id}`, into: tab, run: () => sendToCategory(p.ids, tab.dataset.id!) }
  const added = newCategoryDrop(p, el)
  if (added) return added
  const ws = el.closest<HTMLElement>('#ws-list .ws-item')
  if (ws) return wsDrop(p, ws)
  return null
}
async function askMerge(fromId: string, intoId: string) {
  const d = current()
  const from = locate(d, fromId)?.node, into = locate(d, intoId)?.node
  if (!from || !into || from.type !== 'group' || into.type !== 'group') return
  const n = from.items.length
  if (!(await confirmDialog({ title: t('mergeTitle', { from: from.name, into: into.name }), text: t('mergeText', { n, from: from.name, into: into.name }), ok: t('mergeOk') }))) return
  await mergeGroups(fromId, intoId)
}

// (a category among the tabs, a workspace among the workspaces: their lists')
function catDrop(p: Payload & { kind: 'nodes' }, el: Element): Drop | null {
  const ws = el.closest<HTMLElement>('#ws-list .ws-item')
  if (ws && !p.ids.some((id) => locate(current(), id)?.parent?.id === ws.dataset.id)) return wsDrop(p, ws)
  return null
}

// Held a second over a category's tab or a workspace: it opens
const held = dwell(1000)
function springOver(el: Element | null | undefined) {
  const target = el && el.matches('#cat-bar .cat-tab, #ws-list .ws-item') ? el : null
  const id = (target as HTMLElement | null)?.dataset.id
  const open = target && (target.matches('.cat-tab') ? document.querySelector('#board')?.getAttribute('data-parent') === id : getUi().workspace === id)
  held.over(open ? null : target, (el) => {
    const id = (el as HTMLElement).dataset.id!
    if (el.matches('.cat-tab')) { const ws = locate(current(), id)?.parent?.id; if (ws) setUi({ categories: { ...getUi().categories, [ws]: id } }) }
    else setUi({ workspace: id })
  })
}
drag.onDragEnd(held.stop)

drag.addResolver((p, at, el) => {
  if (el.closest('#tabs-panel, [role=dialog], [role=menu]')) return null
  const type = p.kind === 'tabs' ? 'link' : p.type
  const extra = el.closest('#board') && (newColumnDrop(p, at, type) || columnGapDrop(p, at))
  let drop: Drop | null = extra || null
  if (!drop) {
    if (type === 'link' || type === 'folder') drop = itemDrop(p, at, el, type)
    else if (p.kind === 'nodes' && type === 'group') drop = groupDrop(p, at, el)
    else if (p.kind === 'nodes' && type === 'category') drop = catDrop(p, el)
  }
  springOver(drop?.into)
  return drop
})
