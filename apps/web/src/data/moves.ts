// Moves made by dragging (D4), each one undo step (label 'move'): links and folders into a group or folder, groups to a place in a
// column (a column opened between two, or a new one at the end), merged into another group, or sent to another category or workspace;
// categories and workspaces put in order or moved. 1.x's (web/js/app.js: moveToColumn, insertColumn, moveOps, mergeGroups, targetOps).
// Drawn at once (store.changeNow), for what's carried to glide into where it went as it's let go.
import { t } from '../i18n'
import {
  boardOrder, contains, DEFAULT_LOOK, fitsDepth, insertNode, locate, makeCategory, makeGroup, makeLink, MAX_COLUMNS, moveNode,
  type Category, type Doc, type Group, type Node, type Workspace,
} from './model'
import * as ext from '../ext'
import { change, changeNow, current, type TabInfo } from './store'

const how = (label = 'move') => ({ by: 'user', label })
export const columnsOf = (d: Doc) => Math.min(MAX_COLUMNS, Math.max(1, d.look.columns || DEFAULT_LOOK.columns))
/** A group's column (an unplaced one's by its place, as the board shows it) */
export const columnOf = (d: Doc, cat: Category, g: Group) => Math.min(g.column ?? cat.groups.indexOf(g) % columnsOf(d), MAX_COLUMNS - 1)

/** Puts `ids` side by side, in their order, into `parentId` before the child `beforeId` (null: at the end). In `d`, in place */
export function putNodes(d: Doc, ids: string[], parentId: string | null, beforeId: string | null) {
  let moved = 0
  for (const id of ids) {
    const p = parentId ? locate(d, parentId)?.node : null
    const list = parentId ? (p && 'items' in p ? p.items : p && 'groups' in p ? p.groups : p && 'categories' in p ? p.categories : null) as Node[] | null : d.workspaces
    if (!list) continue
    const src = locate(d, id)
    if (!src || (p && (p.id === id || contains(src.node, p.id)))) continue
    if (parentId && !fitsDepth(d, parentId, src.node) && src.parent?.id !== parentId) continue
    const at = beforeId ? list.findIndex((n) => n.id === beforeId) : -1
    if (moveNode(d, id, parentId, at < 0 ? list.length : at)) moved++
  }
  return moved
}

/** Links and folders (in order) into group or folder `parentId`, before `beforeId` (null: at its end) */
export const moveItems = (ids: string[], parentId: string, beforeId: string | null) =>
  changeNow((d) => putNodes(d, ids, parentId, beforeId) > 0 || false, how())

/** Groups `ids` into `column` of category `catId`: before group `beforeId`, after `afterId`, or at the end of that column */
export function placeGroups(d: Doc, ids: string[], catId: string, column: number, { beforeId = null, afterId = null }: { beforeId?: string | null; afterId?: string | null } = {}) {
  const cat = locate(d, catId)?.node as Category | undefined
  if (!cat || cat.type !== 'category') return false
  let prev: string | null = null
  for (const id of ids) {
    const r = locate(d, id)
    if (!r || r.node.type !== 'group') continue
    let index: number
    if (prev) index = cat.groups.findIndex((g) => g.id === prev) + 1
    else if (beforeId) index = cat.groups.findIndex((g) => g.id === beforeId)
    else if (afterId) index = cat.groups.findIndex((g) => g.id === afterId) + 1
    else {
      const rest = cat.groups.filter((g) => !ids.includes(g.id) && columnOf(d, cat, g) === column)
      index = rest.length ? cat.groups.indexOf(rest.at(-1)!) + 1 : cat.groups.length
    }
    if (index < 0) index = cat.groups.length
    moveNode(d, id, catId, index)
    ;(r.node as Group).column = column
    prev = id
  }
  return true
}
export const moveGroups = (ids: string[], catId: string, column: number, at: { beforeId?: string | null; afterId?: string | null } = {}, newColumn = false) =>
  changeNow((d) => {
    if (newColumn) d.look.columns = Math.min(MAX_COLUMNS, columnsOf(d) + 1)
    return placeGroups(d, ids, catId, column, at)
  }, how())

/** How to open a column at `k` (between columns k-1 and k) for groups `moving`: the columns on the side with an empty one shift one
 *  step towards it (the nearer side; the right if tied); with none empty, a column is added (up to 8). Null: no room */
export function insertPlan(d: Doc, cat: Category, k: number, moving: string[]) {
  const n = columnsOf(d)
  const lists = Array.from({ length: n }, (_, i) => cat.groups.filter((g) => !moving.includes(g.id) && Math.min(columnOf(d, cat, g), n - 1) === i))
  let right = -1, left = -1
  for (let j = k; j < n; j++) if (!lists[j]!.length) { right = j; break }
  for (let j = k - 1; j >= 0; j--) if (!lists[j]!.length) { left = j; break }
  if (right >= 0 && (left < 0 || right - k <= k - 1 - left)) return { from: k, to: right - 1, by: 1, target: k, add: false }
  if (left >= 0) return { from: left + 1, to: k - 1, by: -1, target: k - 1, add: false }
  if (n < MAX_COLUMNS) return { from: k, to: Infinity, by: 1, target: k, add: true }
  return null
}
export const insertColumn = (ids: string[], catId: string, k: number) => changeNow((d) => {
  const cat = locate(d, catId)?.node as Category | undefined
  if (!cat) return false
  const plan = insertPlan(d, cat, k, ids)
  if (!plan) return false
  if (plan.add) d.look.columns = Math.min(MAX_COLUMNS, columnsOf(d) + 1)
  for (const g of cat.groups) {
    if (ids.includes(g.id)) continue
    const c = columnOf(d, cat, g)
    if (c >= plan.from && c <= plan.to) g.column = c + plan.by
  }
  for (const id of ids) { const g = locate(d, id)?.node as Group | undefined; if (g) g.column = plan.target }
  return true
}, how())

/** Group `fromId`'s links, folders and note to the end of group `intoId`, which it then leaves for */
export const mergeGroups = (fromId: string, intoId: string) => change((d) => {
  const from = locate(d, fromId)?.node as Group | undefined, into = locate(d, intoId)?.node as Group | undefined
  if (!from || !into || from.type !== 'group' || into.type !== 'group' || from === into) return false
  into.items.push(...from.items)
  into.note = [into.note, from.note].filter((n) => n && n.trim()).join('\n\n---\n\n')
  into.collapsed = false
  const r = locate(d, fromId)!
  r.list.splice(r.index, 1)
  if (d.look.defaultGroupId === fromId) d.look.defaultGroupId = intoId
  return true
}, how('merge'))

/** The first group of category `catId` (made if it has none: "Inbox", column 0) */
function firstGroup(d: Doc, catId: string) {
  const cat = locate(d, catId)?.node as Category | undefined
  if (!cat || cat.type !== 'category') return null
  if (!cat.groups.length) cat.groups.push(makeGroup({ name: t('defInbox'), symbol: '📥', column: 0 }))
  return boardOrder(cat, columnsOf(d))[0]!.id
}
function firstCategory(d: Doc, wsId: string) {
  const ws = locate(d, wsId)?.node as Workspace | undefined
  if (!ws || ws.type !== 'workspace') return null
  if (!ws.categories.length) ws.categories.push(makeCategory())
  return ws.categories[0]!.id
}

/** What's dragged onto category `catId`'s tab: groups go to it (to the end of the column they were in); links and folders to its first group */
export const sendToCategory = (ids: string[], catId: string) => changeNow((d) => {
  const first = locate(d, ids[0]!)?.node
  if (!first) return false
  if (first.type === 'group') {
    const cat = locate(d, catId)?.node as Category | undefined
    if (!cat || cat.type !== 'category') return false
    for (const id of ids) {
      const r = locate(d, id)
      if (!r || r.parent?.id === catId) continue
      const col = Math.min((r.node as Group).column ?? 0, columnsOf(d) - 1)
      placeGroups(d, [id], catId, col)
    }
    return true
  }
  const g = firstGroup(d, catId)
  return !!g && putNodes(d, ids, g, null) > 0
}, how())

/** What's dragged onto the category bar's + : a new category at the end of workspace `wsId`, holding it: groups, each in the column it
 *  was in; links and folders in a new group there. One undo step: undone, the category's gone too. `catId`: the new one's id */
export const sendToNewCategory = (ids: string[], wsId: string, catId: string) =>
  // (made once, outside, as newGroupWith's)
  ((cat, group) => changeNow((d) => {
    const ws = locate(d, wsId)?.node as Workspace | undefined, first = locate(d, ids[0]!)?.node
    if (!ws || ws.type !== 'workspace' || !first) return false
    ws.categories.push(structuredClone(cat))
    if (first.type !== 'group') return insertNode(d, cat.id, structuredClone(group)) && putNodes(d, ids, group.id, null) > 0
    for (const id of ids) placeGroups(d, [id], cat.id, Math.min((locate(d, id)?.node as Group | undefined)?.column ?? 0, columnsOf(d) - 1))
    return true
  }, how()))({ ...makeCategory(), id: catId }, makeGroup({ column: 0 }))

/** What's dragged onto workspace `wsId` in the sidebar: a category to its end; groups, links and folders as onto its first category */
export const sendToWorkspace = (ids: string[], wsId: string) => changeNow((d) => {
  const first = locate(d, ids[0]!)?.node
  if (!first) return false
  if (first.type === 'category') return putNodes(d, ids, wsId, null) > 0 || false
  const cat = firstCategory(d, wsId)
  if (!cat) return false
  if (first.type === 'group') {
    for (const id of ids) {
      const r = locate(d, id)
      if (!r || r.parent?.id === cat) continue
      placeGroups(d, [id], cat, Math.min((r.node as Group).column ?? 0, columnsOf(d) - 1))
    }
    return true
  }
  const g = firstGroup(d, cat)
  return !!g && putNodes(d, ids, g, null) > 0
}, how())

/** A new group in category `catId`'s `column` (before `beforeId` / after `afterId`, else at the column's end; `newColumn`: one more
 *  column first), holding links and folders `ids` moved there; or (fill) what `fill` puts in it. Its id */
export const newGroupWith = (catId: string, column: number, at: { beforeId?: string | null; afterId?: string | null }, ids: string[], newColumn = false, label = 'move', fill?: (d: Doc, groupId: string) => void, name?: string) =>
  // (made once, outside: the change is drawn at once and then kept, the same group both times)
  ((made) => changeNow((d) => {
    if (newColumn) d.look.columns = Math.min(MAX_COLUMNS, columnsOf(d) + 1)
    const g = structuredClone(made)
    if (!insertNode(d, catId, g)) return false
    placeGroups(d, [g.id], catId, column, at)
    if (ids.length) putNodes(d, ids, g.id, null)
    fill?.(d, g.id)
    return g.id
  }, how(label)))(makeGroup({ name: name || t('defGroup'), column })) as Promise<string | false>

/** Open tabs dropped where there's no group yet: a new group made with them, in category `into` (or a new one at the end of a
 *  workspace: `{ newIn }`, its id `id`). One undo step; closed after, if the settings say so */
export async function saveTabsAsGroup(tabs: { id: number; url: string; title: string; favIconUrl: string }[], into: string | { newIn: string; id: string }, column: number, at: { beforeId?: string | null; afterId?: string | null }, newColumn = false) {
  const ok = tabs.filter((x) => x.url)
  if (!ok.length) return false
  const close = current().look.closeOnSave && ext.can('closeTabs')
  const closed = close ? await ext.ask<TabInfo[]>('closeTabs', { tabIds: ok.map((x) => x.id) }).catch(() => undefined) : undefined
  return change((d) => {
    if (newColumn) d.look.columns = Math.min(MAX_COLUMNS, columnsOf(d) + 1)
    let catId = into
    if (typeof catId !== 'string') {
      const ws = locate(d, catId.newIn)?.node as Workspace | undefined
      if (!ws || ws.type !== 'workspace') return false
      ws.categories.push({ ...makeCategory(), id: catId.id })
      catId = catId.id
    }
    const g = makeGroup({ name: t('defGroup'), column })
    if (!insertNode(d, catId, g)) return false
    placeGroups(d, [g.id], catId, column, at)
    for (const x of ok) insertNode(d, g.id, makeLink({ url: x.url, name: x.title || x.url, icon: /^https?:/.test(x.favIconUrl) ? x.favIconUrl : '' }))
    return g.id
  }, { by: 'user', label: 'save', closed }) as Promise<string | false>
}
