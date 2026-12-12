// tabcat's data, as 1.x had it (lib/store.js), unchanged: what a 1.x extension kept and a 1.x server's changes describe reads as it is.
//
//   Doc        { workspaces: Workspace[], trash: TrashEntry[], look: Look }        (look: the settings kept in step between browsers)
//   Workspace  { id, type: 'workspace', name, symbol, description, categories: Category[] }
//   Category   { id, type: 'category', name, groups: Group[] }
//   Group      { id, type: 'group', name, symbol, color, note, collapsed, column, items: (Folder | Link)[] }   (column: its board column)
//   Folder     { id, type: 'folder', name, symbol, collapsed, items: (Folder | Link)[] }
//   Link       { id, type: 'link', url, name, icon, description, createdAt }
// A node may carry fields this version doesn't know (a newer one's): they're kept as they are.
import { t } from '../i18n'

export type Kind = 'workspace' | 'category' | 'group' | 'folder' | 'link'
type Base = { id: string; [more: string]: unknown }
export type Link = Base & { type: 'link'; url: string; name: string; icon: string; description: string; createdAt: number }
export type Folder = Base & { type: 'folder'; name: string; symbol: string; collapsed: boolean; items: Item[] }
export type Item = Folder | Link
export type Group = Base & { type: 'group'; name: string; symbol: string; color: string; note: string; collapsed: boolean; column: number | null; items: Item[] }
export type Category = Base & { type: 'category'; name: string; groups: Group[] }
export type Workspace = Base & { type: 'workspace'; name: string; symbol: string; description: string; categories: Category[]; share?: string
  /** a shared workspace not here yet (its stub, from the account's data, until its share's data comes: @corecat/client/share's split.ts): not shown */
  stub?: boolean }
export type Node = Workspace | Category | Group | Folder | Link
export type TrashEntry = { id: string; node: Node; parentId: string | null; index: number; trail: { id: string; type: Kind; name: string; symbol?: string }[]; deletedAt: number }
export type Look = {
  theme: 'auto' | 'light' | 'dark'; accent?: string; language: string; columns: number; closeOnSave: boolean; groupTabs: boolean
  autoSuspendMinutes: number; checkUpdates: boolean; defaultGroupId: string | null; fontScale: number
  /** on (the default): always animate; system: follow the system's "reduce motion" */
  motion?: 'on' | 'system'
}
export type Doc = { workspaces: Workspace[]; trash: TrashEntry[]; look: Look }

export const DEFAULT_LOOK: Look = {
  theme: 'auto', language: 'auto', columns: 5, closeOnSave: true, groupTabs: true, autoSuspendMinutes: 0, checkUpdates: true, defaultGroupId: null, fontScale: 2, motion: 'on',
}
export const LOOK_KEYS = ['theme', 'accent', 'language', 'columns', 'closeOnSave', 'groupTabs', 'autoSuspendMinutes', 'checkUpdates', 'defaultGroupId', 'fontScale', 'motion'] as const

export const ACCEPTS: Record<Kind | 'root', Kind[]> = {
  root: ['workspace'], workspace: ['category'], category: ['group'], group: ['link', 'folder'], folder: ['link', 'folder'], link: [],
}
export const KIDS = ['categories', 'groups', 'items'] as const
export const MAX_COLUMNS = 8
export const MAX_FOLDER_DEPTH = 4
export const GROUP_COLORS = ['red', 'orange', 'yellow', 'green', 'cyan', 'blue', 'purple', 'pink']
const OLD_COLORS: Record<string, string> = { lime: 'green', teal: 'cyan', sky: 'blue' }
export const LOGO_SYMBOL = ':tabcat:'
/** The CSW Studio family's logos, each a symbol (`:pdfcat:`…), in its app's colour; tabcat's first (1.x knew only it) */
export const FAMILY = ['tabcat', 'pdfcat', 'bibcat', 'hubcat', 'corecat', 'cswstudio'] as const
export type FamilyLogo = (typeof FAMILY)[number]
export const FAMILY_SYMBOLS = FAMILY.map((n) => `:${n}:`)
export const FAMILY_NAMES: Record<FamilyLogo, string> = { tabcat: 'tabcat', pdfcat: 'pdfcat', bibcat: 'bibcat', hubcat: 'hubcat', corecat: 'corecat', cswstudio: 'CSW Studio' }

export const uid = () => Math.random().toString(36).slice(2, 10) + Date.now().toString(36).slice(-4)
const toColumn = (v: unknown) => (Number.isInteger(v) && (v as number) >= 0 && (v as number) < 64 ? (v as number) : null)
const toColor = (c: unknown) => (typeof c === 'string' && GROUP_COLORS.includes(c) ? c : OLD_COLORS[c as string] || (typeof c === 'string' && /^[a-z]{1,20}$/.test(c) ? c : ''))
export const normalizeSymbol = (s: unknown) => { const v = String(s ?? '').trim(); return /^[a-z]$/.test(v) ? v.toUpperCase() : v }
const toSymbol = (s: unknown) => { const v = normalizeSymbol(s); return v.length <= 32 && !/\p{Cc}/u.test(v) ? v : '' }
export const isLetterSymbol = (s: string) => /^[A-Z0-9]$/.test(s)
export const isLogoSymbol = (s: string) => FAMILY_SYMBOLS.includes(s)
/** Whose logo a logo symbol is */
export const logoOf = (s: string) => s.slice(1, -1) as FamilyLogo
/** A symbol as the start of a tab group's title: emoji only (the logo as a cat) */
export const textSymbol = (s: string) => (s === LOGO_SYMBOL ? '🐱' : s && !isLetterSymbol(s) && !/^:[\w-]+:$/.test(s) ? s : '')

// (a node's own fields, but its type: its index signature aside)
type Known<T> = keyof { [K in keyof T as string extends K ? never : K]: T[K] }
type P<T> = Partial<Pick<T, Exclude<Known<T>, 'type'>>>
export const makeWorkspace = (p: P<Workspace> = {}): Workspace => ({ id: uid(), type: 'workspace', name: p.name || t('defWorkspace'), symbol: p.symbol || '', description: p.description || '', categories: p.categories || [] })
export const makeCategory = (p: P<Category> = {}): Category => ({ id: uid(), type: 'category', name: p.name || t('defCategory'), groups: p.groups || [] })
export const makeGroup = (p: P<Group> = {}): Group => ({ id: uid(), type: 'group', name: p.name || t('defGroup'), symbol: p.symbol || '', color: toColor(p.color), note: p.note || '', collapsed: false, column: toColumn(p.column), items: p.items || [] })
export const makeFolder = (p: P<Folder> = {}): Folder => ({ id: uid(), type: 'folder', name: p.name || t('defFolder'), symbol: p.symbol || '', collapsed: false, items: p.items || [] })
export const makeLink = (p: P<Link> = {}): Link => ({ id: uid(), type: 'link', url: p.url || '', name: p.name || p.url || t('defLink'), icon: p.icon || '', description: p.description || '', createdAt: Date.now() })
const MAKE = { workspace: makeWorkspace, category: makeCategory, group: makeGroup, folder: makeFolder, link: makeLink }

export function defaultDoc(): Doc {
  return {
    workspaces: [makeWorkspace({
      name: t('defWorkspace'), symbol: '🐱',
      categories: [makeCategory({ name: t('defCategory'), groups: [
        makeGroup({ name: t('defInbox'), symbol: '📥', column: 0 }),
        makeGroup({ name: t('defStart'), symbol: LOGO_SYMBOL, column: 1, items: [
          makeLink({ name: 'Google', url: 'https://www.google.com/' }),
          makeLink({ name: 'YouTube', url: 'https://www.youtube.com/' }),
          makeLink({ name: 'GitHub', url: 'https://github.com/' }),
          makeFolder({ name: t('defSampleFolder'), items: [
            makeLink({ name: 'Wikipedia', url: 'https://www.wikipedia.org/' }),
            makeFolder({ name: t('defNestedFolder'), items: [makeLink({ name: 'tabcat', url: 'https://github.com/nda111/tabcat' })] }),
          ] }),
        ] }),
      ] })],
    })],
    trash: [],
    look: { ...DEFAULT_LOOK },
  }
}

/* ---------- the tree ---------- */

export function children(node: Node | null | undefined): Node[] | null {
  if (!node) return null
  switch (node.type) {
    case 'workspace': return node.categories
    case 'category': return node.groups
    case 'group': case 'folder': return node.items
    default: return null
  }
}
type Located = { node: Node; list: Node[]; index: number; parent: Node | null; ancestors: Node[] }
export function locate(doc: { workspaces: Workspace[] }, id: string): Located | null {
  const stack: Node[] = []
  const rec = (list: Node[], parent: Node | null): Located | null => {
    for (let i = 0; i < list.length; i++) {
      const n = list[i]!
      if (n.id === id) return { node: n, list, index: i, parent, ancestors: [...stack] }
      const c = children(n)
      if (c) { stack.push(n); const r = rec(c, n); stack.pop(); if (r) return r }
    }
    return null
  }
  return rec(doc.workspaces, null)
}
export function walk(list: Node[], cb: (n: Node, ancestors: Node[]) => void, ancestors: Node[] = []) {
  for (const n of list) { cb(n, ancestors); const c = children(n); if (c) walk(c, cb, [...ancestors, n]) }
}
export const folderHeight = (n: Node): number => (n?.type === 'folder' ? 1 + Math.max(0, ...n.items.map(folderHeight)) : 0)
export function folderDepth(doc: Doc, parentId: string | null) {
  const r = parentId ? locate(doc, parentId) : null
  return r ? [...r.ancestors, r.node].filter((n) => n.type === 'folder').length : 0
}
export const fitsDepth = (doc: Doc, parentId: string | null, node: Node) => folderDepth(doc, parentId) + folderHeight(node) <= MAX_FOLDER_DEPTH
export function contains(node: Node, id: string) {
  let found = false
  const c = children(node)
  if (c) walk(c, (n) => { if (n.id === id) found = true })
  return found
}
export function allGroups(doc: Doc) {
  return doc.workspaces.flatMap((ws) => ws.categories.flatMap((cat) => cat.groups.map((group) => ({ ws, cat, group }))))
}
/** A category's groups as its board shows them with `columns` columns: column by column, top to bottom */
export function boardOrder(cat: Category, columns: number) {
  const n = Math.min(MAX_COLUMNS, Math.max(1, columns || DEFAULT_LOOK.columns))
  const col = (g: Group, i: number) => Math.min(g.column ?? i % n, n - 1)
  return cat.groups.map((g, i) => [col(g, i), i, g] as const).sort((a, b) => a[0] - b[0] || a[1] - b[1]).map((x) => x[2])
}

function listOf(doc: Doc, parentId: string | null): { list: Node[]; parent: Node | null } | null {
  if (!parentId) return { list: doc.workspaces, parent: null }
  const p = locate(doc, parentId)
  const list = p && children(p.node)
  return list ? { list, parent: p!.node } : null
}
export function insertNode(doc: Doc, parentId: string | null, node: Node, index?: number | null) {
  const at = listOf(doc, parentId)
  if (!at || !ACCEPTS[at.parent ? at.parent.type : 'root'].includes(node.type) || !fitsDepth(doc, parentId, node)) return false
  if (at.parent?.type === 'group' && !at.list.length) at.parent.collapsed = false // (first item: show it)
  at.list.splice(index == null || index > at.list.length ? at.list.length : index, 0, node)
  return true
}
export function moveNode(doc: Doc, id: string, parentId: string | null, index?: number | null) {
  const src = locate(doc, id)
  const at = listOf(doc, parentId)
  if (!src || !at) return false
  if (!ACCEPTS[at.parent ? at.parent.type : 'root'].includes(src.node.type)) return false
  if (at.parent && (at.parent.id === id || contains(src.node, at.parent.id))) return false
  if (!fitsDepth(doc, parentId, src.node)) return false
  if (at.parent?.type === 'group' && !at.list.length) at.parent.collapsed = false
  let i = index == null || index > at.list.length ? at.list.length : index
  if (at.list === src.list && i > src.index) i--
  src.list.splice(src.index, 1)
  at.list.splice(i, 0, src.node)
  return true
}
export function removeNode(doc: Doc, id: string) {
  const r = locate(doc, id)
  if (!r) return null
  r.list.splice(r.index, 1)
  return r.node
}
/** A deep copy with fresh ids (importing, duplicating) */
export function reId<T extends Node>(node: T): T {
  const copy = { ...node, id: uid() } as T
  delete (copy as Record<string, unknown>).share // (a copy of a shared workspace: one's own)
  delete (copy as Record<string, unknown>).stub
  for (const k of KIDS) if (Array.isArray((node as Record<string, unknown>)[k])) (copy as Record<string, unknown>)[k] = ((node as Record<string, Node[]>)[k]!).map(reId)
  return copy
}
/** A group to put things in: `preferredId` if it's still there (a folder too with allowFolder), else the first group, made if need be */
export function ensureGroup(doc: Doc, preferredId?: string | null, { allowFolder = false } = {}) {
  if (preferredId) {
    const r = locate(doc, preferredId)
    if (r && (r.node.type === 'group' || (allowFolder && r.node.type === 'folder'))) return preferredId
  }
  if (!doc.workspaces.length) doc.workspaces.push(makeWorkspace({ name: t('defWorkspace'), symbol: '🐱' }))
  const ws = doc.workspaces[0]!
  if (!ws.categories.length) ws.categories.push(makeCategory({ name: t('defCategory') }))
  const cat = ws.categories[0]!
  if (!cat.groups.length) cat.groups.push(makeGroup({ name: t('defInbox'), symbol: '📥' }))
  return cat.groups[0]!.id
}

/* ---------- reading what came from elsewhere (1.x's, a file, the server) ---------- */

const KINDS: Kind[] = ['workspace', 'category', 'group', 'folder', 'link']
export function normalizeNode(n: unknown): Node | null {
  if (!n || typeof n !== 'object' || !KINDS.includes((n as Node).type)) return null
  const raw = n as Record<string, unknown>
  const base = MAKE[raw.type as Kind]() as Record<string, unknown>
  const out: Record<string, unknown> = { ...base, ...raw, id: raw.id || base.id }
  if ('symbol' in base) out.symbol = toSymbol(raw.symbol)
  if ('column' in base) out.column = toColumn(raw.column)
  if ('color' in base) out.color = toColor(raw.color)
  // (a shared workspace's stub, as the account's data keeps it ({ id, type, share }): a placeholder until its share's data comes)
  if (raw.type === 'workspace' && typeof raw.share === 'string' && !Array.isArray(raw.categories)) out.stub = true
  for (const k of KIDS) if (k in base) out[k] = (Array.isArray(raw[k]) ? raw[k] as unknown[] : []).map(normalizeNode).filter(Boolean)
  // unplaced groups pinned to the column they show in, so later edits don't reshuffle them
  if (out.type === 'category') (out.groups as Group[]).forEach((g, i) => { if (g.column == null) g.column = i % DEFAULT_LOOK.columns })
  return out as Node
}
export function normalizeWorkspaces(raw: unknown): Workspace[] {
  const list = raw && typeof raw === 'object' && Array.isArray((raw as { workspaces?: unknown }).workspaces) ? (raw as { workspaces: unknown[] }).workspaces : null
  return list ? list.map(normalizeNode).filter((n): n is Workspace => n?.type === 'workspace') : []
}
export function lookOf(settings: unknown): Look {
  const s = (settings && typeof settings === 'object' ? settings : {}) as Record<string, unknown>
  const out: Record<string, unknown> = { ...DEFAULT_LOOK }
  for (const k of LOOK_KEYS) if (k in s && s[k] !== undefined) out[k] = s[k]
  return out as Look
}

/** How many of each kind: workspaces, categories, groups, folders, links */
export function counts(workspaces: Node[]) {
  const c = { workspace: 0, category: 0, group: 0, folder: 0, link: 0 }
  walk(workspaces, (n) => { c[n.type]++ })
  return c
}

// No two groups share a name (case aside) and symbol, so a tab group can be traced back to its group by its title. After a change, a
// group new or renamed into a clash gets a number ("Reading 2"); ones that clashed already are left.
const groupKey = (g: Group) => `${g.name.trim().toLowerCase()}|${g.symbol}`
export const groupKeys = (doc: Doc) => new Map(allGroups(doc).map(({ group }) => [group.id, groupKey(group)]))
export function keepGroupsApart(doc: Doc, before: Map<string, string>) {
  const groups = allGroups(doc).map((e) => e.group)
  const taken = new Map<string, number>()
  for (const g of groups) taken.set(groupKey(g), (taken.get(groupKey(g)) ?? 0) + 1)
  for (const g of groups) {
    if (before.get(g.id) === groupKey(g) || (taken.get(groupKey(g)) ?? 0) < 2) continue
    taken.set(groupKey(g), taken.get(groupKey(g))! - 1)
    const base = g.name.trim() || t('defGroup')
    for (let i = 2; ; i++) {
      const name = `${base} ${i}`
      if (!taken.has(groupKey({ ...g, name }))) { g.name = name; break }
    }
    taken.set(groupKey(g), 1)
  }
}
