// What a right click (or a card's ⋯, or a long press) offers on a workspace, category, group, folder or link. Its groups in every CSW Studio
// app's order (csw-studio/.claude/tasks/07_context_menus.md, tabcat's 62): open, make or change, copy or share, arrange or pick, remove
import { Copy, ExternalLink, FolderPlus, Link2, NotebookText, Pencil, Plus, Save, SortAsc, Trash2, AppWindow, Eraser, X, ChevronDown, ChevronRight, LogOut, Users } from 'lucide-react'
import { toast } from 'sonner'
import type { MenuItem } from '@corecat/ui/components/action-menu'
import { addNode, dedupeLinks, deleteNodes, patchNode, setDefaultGroup, sortItems } from '../data/actions'
import { counts, locate, type Group, type Node } from '../data/model'
import { change } from '../data/store'
import { clearSelection, groups, items } from './selection'
import { undoToast } from './undo'
import { current } from '../data/store'
import { t } from '../i18n'
import { openEditor } from './Editor'
import { startNote } from './Note'
import { clearPreview } from './preview'
import { allLinks } from './links'
import { openLinks } from './open'
import { confirmDialog } from './Confirm'
import { readOnly, roleOf } from '../data/shares'
import { endShare, openShare, sw } from './Sharing'
import { state as connState } from '../data/hub'

export async function edit(node: Node) {
  const v = await openEditor(node.type, Object.fromEntries(Object.entries(node).filter(([, x]) => typeof x === 'string')) as Record<string, string> & { id: string })
  // (what was typed showed on the board meanwhile (Editor.tsx): let go of once what was saved is in, so nothing flicks back between)
  try { if (v) await patchNode(node.id, v) } finally { clearPreview() }
}
export async function add(type: 'link' | 'folder' | 'group', parentId: string, index?: number) {
  const v = await openEditor(type, {})
  if (v) await addNode(type, parentId, v, index)
}
export async function remove(node: Node) {
  if (node.type === 'workspace' && node.share && await endShare(node)) return // (a shared one: left, or deleted for everyone)
  if (node.type === 'workspace' || (node.type === 'category' && counts([node]).link)) {
    const n = counts([node]).link
    if (!(await confirmDialog({ title: t('del_workspace', { name: node.name }), text: n ? t('del_links', { n }) : '', ok: t('m_delete'), danger: true }))) return
  }
  if (await deleteNodes([node.id])) undoToast(t('deleted', { name: node.name }))
}

// (what's picked on the board: corecat's selections, ui/selection.ts)
const selection = () => ({ groups: groups.get(), items: items.get() })

/** What's picked (ui/selection.ts), deleted: groups after asking if they hold links */
export async function removePicked() {
  const sel = selection()
  const d = current()
  const ids = [...(sel.groups.size ? sel.groups : sel.items)].filter((id) => locate(d, id))
  if (!ids.length) return
  const nodes = ids.map((id) => locate(d, id)!.node)
  if (sel.groups.size) {
    const n = counts(nodes).link
    if (n && !(await confirmDialog({ title: nodes.length === 1 ? t('del_group', { name: nodes[0]!.name as string }) : t('del_groups', { n: nodes.length }), text: t('del_links', { n }), ok: t('m_delete'), danger: true }))) return
  }
  clearSelection()
  if (await deleteNodes(ids)) undoToast(nodes.length === 1 ? t('deleted', { name: nodes[0]!.name as string }) : sel.groups.size ? t('deletedGroups', { n: nodes.length }) : t('deletedN', { n: nodes.length }))
}

/** The menu of what's picked (several links and folders, or several groups) */
function pickedMenu(): MenuItem[][] | null {
  const sel = selection()
  const pool = sel.groups.size > 1 ? sel.groups : sel.items.size > 1 ? sel.items : null
  if (!pool) return null
  const d = current()
  const nodes = [...pool].map((id) => locate(d, id)?.node).filter((n): n is Node => !!n)
  const urls = [...new Set(nodes.flatMap((n) => (n.type === 'link' ? [n.url] : 'items' in n ? allLinks(n.items as never).map((l) => l.url) : [])))]
  const open: MenuItem[] = urls.length ? [
    { label: t('m_openLinks', { n: urls.length }), icon: ExternalLink, shortcut: 'O', key: { key: 'o' }, run: () => openLinks(urls) },
    { label: t('m_openAllWindow'), icon: AppWindow, shortcut: 'W', key: { key: 'w' }, run: () => openLinks(urls, { newWindow: true }) },
  ] : []
  const fold = (collapsed: boolean) => void change((x) => { for (const n of nodes) { const r = locate(x, n.id); if (r) (r.node as Group).collapsed = collapsed } }, { by: 'view' })
  const copy: MenuItem[] = !sel.groups.size && urls.length ? [{ label: t('m_copyUrls'), icon: Copy, shortcut: 'C', key: { key: 'c' }, run: () => void navigator.clipboard.writeText(urls.join('\n')).then(() => toast(t('copiedN', { n: urls.length }))) }] : []
  return [
    [...open, ...(sel.groups.size ? [
      { label: t('m_collapseAll'), icon: ChevronRight, run: () => fold(true) },
      { label: t('m_expandAll'), icon: ChevronDown, run: () => fold(false) },
    ] : [])],
    copy,
    [{ label: t('m_clearSel'), icon: X, shortcut: 'X', key: { key: 'x' }, run: clearSelection }],
    [{ label: t('m_deleteItems', { n: nodes.length }), icon: Trash2, destructive: true, shortcut: 'D', key: { key: 'd' }, run: () => void removePicked() }],
  ].filter((g) => g.length)
}

export function menuFor(node: Node): MenuItem[][] {
  const sel = selection()
  if ((sel.items.has(node.id) || sel.groups.has(node.id))) { const m = pickedMenu(); if (m) return m }
  const del: MenuItem = { label: t('m_delete'), icon: Trash2, destructive: true, shortcut: 'D', key: { key: 'd' }, focuses: node.type === 'workspace', run: () => void remove(node) }
  const editItem: MenuItem = { label: t('m_edit'), icon: Pencil, shortcut: 'E', key: { key: 'e' }, focuses: true, run: () => void edit(node) }
  const ro = readOnly(current(), node.id)
  if (node.type === 'link') return [[
    { label: t('m_open'), icon: ExternalLink, shortcut: 'O', key: { key: 'o' }, run: () => openLinks([node.url], { active: true }) },
    { label: t('m_openWindow'), icon: AppWindow, shortcut: 'W', key: { key: 'w' }, run: () => openLinks([node.url], { newWindow: true }) },
  ], ...(ro ? [] : [[editItem]]), [{ label: t('m_copyUrl'), icon: Copy, shortcut: 'C', key: { key: 'c' }, run: () => void navigator.clipboard.writeText(node.url).then(() => toast(t('copied'))) }], ...(ro ? [] : [[del]])]
  if (node.type === 'workspace') {
    // (connected: Share…; one shared with this account by someone else: Leave in place of Delete; a viewer: nothing that changes it)
    const sharing = !!(connState().hub.server && connState().hub.user)
    const role = node.share ? roleOf(node.share) : null
    const share: MenuItem[] = sharing ? [{ label: sw('share'), icon: Users, shortcut: 'S', key: { key: 's' }, focuses: true, run: () => openShare(node) }] : []
    if (role && role !== 'owner') return [...(ro ? [] : [[editItem]]), ...(share.length ? [share] : []), [{ label: sw('leave'), icon: LogOut, destructive: true, shortcut: 'D', key: { key: 'd' }, run: () => void endShare(node) }]]
    return [[editItem], ...(share.length ? [share] : []), [del]]
  }
  if (ro) {
    // (in a workspace this account only views: opening and copying only)
    const ls = node.type === 'category' ? [] : allLinks(node.items)
    return ls.length ? [[{ label: t('m_openAll', { n: ls.length }), icon: ExternalLink, shortcut: 'O', key: { key: 'o' }, run: () => openLinks(ls.map((l) => l.url)) },
      { label: t('m_openAllWindow'), icon: AppWindow, shortcut: 'W', key: { key: 'w' }, run: () => openLinks(ls.map((l) => l.url), { newWindow: true }) }]] : []
  }
  if (node.type === 'category') return [[editItem], [del]]
  const links = allLinks(node.items)
  const open: MenuItem[] = links.length ? [
    { label: t('m_openAll', { n: links.length }), icon: ExternalLink, shortcut: 'O', key: { key: 'o' }, run: () => openLinks(links.map((l) => l.url)) },
    { label: t('m_openAllWindow'), icon: AppWindow, shortcut: 'W', key: { key: 'w' }, run: () => openLinks(links.map((l) => l.url), { newWindow: true }) },
  ] : []
  const isDefault = current().look.defaultGroupId === node.id
  // (Add ▸: a link or a folder, its two near-twin rows in one; also the card head's own buttons)
  const addTo: MenuItem = { label: t('m_add'), icon: Plus, items: [
    { label: t('m_aLink'), icon: Link2, focuses: true, run: () => void add('link', node.id) },
    { label: t('m_aFolder'), icon: FolderPlus, focuses: true, run: () => void add('folder', node.id) },
  ] }
  return [
    open,
    [editItem, ...(node.type === 'group' ? [{ label: t('editNote'), icon: NotebookText, shortcut: 'N', key: { key: 'n' }, focuses: true, run: () => startNote(node.id) } satisfies MenuItem] : []), addTo],
    [{ label: t('m_sort'), icon: SortAsc, shortcut: 'S', key: { key: 's' }, run: () => void sortItems(node.id) },
      ...(node.type === 'group' ? [{ label: t('m_dedupe'), icon: Eraser, run: () => void dedupeLinks(node.id) } satisfies MenuItem,
        { label: isDefault ? t('m_unsetDefault') : t('m_setDefault'), icon: Save, run: () => void setDefaultGroup(isDefault ? null : node.id) } satisfies MenuItem] : [])],
    [del],
  ].filter((g) => g.length)
}
