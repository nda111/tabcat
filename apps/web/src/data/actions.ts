// What the user does to the board, as changes to the doc (store.change): each is one step of the undo history (D5)
import { t } from '../i18n'
import {
  ACCEPTS, children, insertNode, locate, makeCategory, makeFolder, makeGroup, makeLink, makeWorkspace, moveNode, removeNode, uid,
  type Doc, type Group, type Item, type Kind, type Link, type Node, type TrashEntry,
} from './model'
import { change } from './store'
import { addTrash } from './trash'

const MAKE = { workspace: makeWorkspace, category: makeCategory, group: makeGroup, folder: makeFolder, link: makeLink }
export type Fields = Record<string, string>

/** A new node in `parentId` (null: a workspace) at `index`; its id */
export function addNode(type: Kind, parentId: string | null, fields: Fields, index?: number, label?: string) {
  return change((d) => {
    const n = (MAKE[type] as (p: object) => Node)({ ...fields })
    if (type === 'category') (n as ReturnType<typeof makeCategory>).groups.push(makeGroup({ name: t('defInbox'), symbol: '📥', column: 0 }))
    if (type === 'workspace') (n as ReturnType<typeof makeWorkspace>).categories.push(makeCategory({ groups: [makeGroup({ name: t('defInbox'), symbol: '📥', column: 0 })] }))
    return insertNode(d, parentId, n, index) ? n.id : false
  }, { by: 'user', label: label ?? `add-${type}` }) as Promise<string | false>
}

const EDITABLE: Record<Kind, string[]> = {
  workspace: ['name', 'symbol', 'description'], category: ['name'], group: ['name', 'symbol', 'color', 'note'],
  folder: ['name', 'symbol'], link: ['url', 'name', 'symbol', 'description', 'icon'],
}
export function patchNode(id: string, fields: Record<string, unknown>, label = 'edit') {
  return change((d) => {
    const r = locate(d, id)
    if (!r) return false
    let any = false
    for (const [k, v] of Object.entries(fields)) {
      if (!EDITABLE[r.node.type].includes(k) && k !== 'column' && k !== 'collapsed') continue
      if ((r.node as Record<string, unknown>)[k] === v) continue
      ;(r.node as Record<string, unknown>)[k] = v
      any = true
    }
    return any ? true : false
  }, { by: 'user', label })
}

/** Out of the board, into Recently deleted (30 days; see trash.ts): with where it was, to be put back */
export function trashEntry(d: Doc, id: string): TrashEntry | null {
  const r = locate(d, id)
  if (!r) return null
  const trail = r.ancestors.map((a) => ({ id: a.id, type: a.type, name: (a as { name: string }).name, ...('symbol' in a && a.symbol ? { symbol: a.symbol as string } : {}) }))
  return { id: uid(), node: structuredClone(r.node), parentId: r.parent?.id ?? null, index: r.index, trail, deletedAt: Date.now() }
}
export function deleteNodes(ids: string[], label = 'delete') {
  return change((d) => {
    const entries: TrashEntry[] = []
    for (const id of ids) {
      const e = trashEntry(d, id)
      if (!e) continue
      if (d.workspaces.length === 1 && e.node.type === 'workspace') continue // (the last one stays)
      removeNode(d, id)
      entries.push(e)
    }
    if (!entries.length) return false
    addTrash(d, entries)
    return true
  }, { by: 'user', label })
}

export function moveTo(id: string, parentId: string | null, index?: number, label = 'move') {
  return change((d) => moveNode(d, id, parentId, index) || false, { by: 'user', label })
}
export const setDefaultGroup = (id: string | null) => change((d) => { d.look.defaultGroupId = id }, { by: 'user', label: 'default-group' })

const byName = new Intl.Collator(undefined, { numeric: true, sensitivity: 'base' })
/** A group's or folder's links and folders by name (folders first, as they were) */
export function sortItems(id: string) {
  return change((d) => {
    const list = children(locate(d, id)?.node) as Item[] | null
    if (!list) return false
    const name = (n: Item) => n.name
    list.sort((a, b) => (a.type === b.type ? byName.compare(name(a), name(b)) : a.type === 'folder' ? -1 : 1))
  }, { by: 'user', label: 'sort' })
}
/** The same address twice in a group (but its #part): the later ones out */
export function dedupeLinks(id: string) {
  return change((d) => {
    const r = locate(d, id)
    if (!r) return false
    const seen = new Set<string>(), gone: string[] = []
    const walk = (items: Item[]) => items.forEach((n) => { if (n.type === 'folder') walk(n.items); else { const k = n.url.replace(/#.*$/, ''); if (seen.has(k)) gone.push(n.id); else seen.add(k) } })
    walk((r.node as Group).items)
    if (!gone.length) return false
    const entries = gone.map((g) => trashEntry(d, g)!).filter(Boolean)
    for (const g of gone) removeNode(d, g)
    addTrash(d, entries)
  }, { by: 'user', label: 'dedupe' })
}
export const accepts = (parent: Node | null, child: Kind) => ACCEPTS[parent ? parent.type : 'root'].includes(child)
export type { Link }
