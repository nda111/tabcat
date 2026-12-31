// askcat moving around this page (corecat 1.13's page view tools, addPageView): open a workspace or a group, show the search's
// results, pick links, scroll to something. They only change what's shown, at once, with no card and no undo; data changes stay the
// plugin's server tools. They're offered only from this page, while it's open.
//
// Opening a workspace (or a group in another one) leaves where the page was on a trail that Back goes back along, one place a Back
// (corecat's useBack, held as many steps as the trail is long: App.tsx's useViewBack), after what's open over the page has closed.
import { useSyncExternalStore } from 'react'
import { addPageView } from '@corecat/client'
import { useBack } from '@corecat/ui/lib/back'
import { locate, type Doc, type Node, type Workspace } from '../data/model'
import { current } from '../data/store'
import { reveal, searchCount, showSearch } from './Search'
import { groups, items } from './selection'
import { getUi, setUi, type Ui } from './state'

type Shown = Pick<Ui, 'workspace' | 'categories'>
const here = (): Shown => { const ui = getUi(); return { workspace: ui.workspace, categories: ui.categories } }
const TRAIL_MOST = 20

// (the places askcat moved the page away from, newest last)
let trail: Shown[] = []
const heard = new Set<() => void>()
const tell = () => heard.forEach((f) => f())

/** What's shown changed by `move`: where the page was put on the trail when the workspace or category shown changes */
function go(move: () => void) {
  const before = here()
  move()
  const after = here(), ws = after.workspace
  if (ws !== before.workspace || (ws && after.categories[ws] !== before.categories[ws])) { trail = [...trail, before].slice(-TRAIL_MOST); tell() }
}

/** One Back: the place before the latest move */
function goBack() {
  const to = trail.at(-1)
  trail = trail.slice(0, -1)
  tell()
  if (to) setUi({ workspace: to.workspace, categories: { ...getUi().categories, ...to.categories } })
}

/** Back along askcat's moves, for the page (App.tsx): each Back one place back, until the trail is gone */
export function useViewBack() {
  const n = useSyncExternalStore((f) => { heard.add(f); return () => void heard.delete(f) }, () => trail.length)
  useBack(true, n, goBack)
}

const text = (v: unknown) => (typeof v === 'string' ? v.trim() : '')
const fold = (s: string) => s.normalize('NFC').toLocaleLowerCase()
const quote = (s: string) => `“${s}”`
const tabsIn = (n: Node): number => n.type === 'link' ? 1 : (n.type === 'workspace' ? n.categories : n.type === 'category' ? n.groups : n.items).reduce((s: number, k: Node) => s + tabsIn(k), 0)
const ids = (v: unknown) => (Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string' && !!x.trim()).map((x) => x.trim()) : [])

/** A thing on the board by its id, or by its name among those of these kinds (the first, in the board's order) */
function findOne(doc: Doc, key: string, kinds: Node['type'][], what: string) {
  if (!key) throw new Error(`Give the ${what}'s id or name.`)
  const byId = locate(doc, key)
  if (byId && kinds.includes(byId.node.type)) return byId
  const want = fold(key)
  let hit: ReturnType<typeof locate> = null
  const rec = (list: Node[]) => {
    for (const n of list) {
      if (hit) return
      if (kinds.includes(n.type) && fold((n as { name?: string }).name ?? '') === want) { hit = locate(doc, n.id); return }
      const kids = n.type === 'workspace' ? n.categories : n.type === 'category' ? n.groups : n.type === 'link' ? [] : n.items
      rec(kids)
    }
  }
  rec(doc.workspaces.filter((w) => !w.stub))
  if (!hit) throw new Error(`No ${what} here is called or has the id ${quote(key)}. Use tabcat_search or tabcat_workspaces first.`)
  return hit as NonNullable<ReturnType<typeof locate>>
}

function openWorkspace(args: Record<string, unknown>) {
  const doc = current()
  const { node } = findOne(doc, text(args.workspace), ['workspace'], 'workspace')
  const ws = node as Workspace
  if (ws.stub) throw new Error(`${quote(ws.name)} is a shared workspace whose data isn't on this page yet.`)
  const cat = text(args.category) ? findOne(doc, text(args.category), ['category'], 'category') : null
  if (cat && cat.ancestors[0]?.id !== ws.id) throw new Error(`The category ${quote(text(args.category))} isn't in ${quote(ws.name)}.`)
  go(() => reveal(cat?.node ?? ws, cat ? [ws] : []))
  const shownCat = ws.categories.find((c) => c.id === getUi().categories[ws.id]) ?? ws.categories[0]
  return `The workspace ${quote(ws.name)} is shown${shownCat ? `, its category ${quote(shownCat.name)}` : ''}: ${tabsIn(ws)} saved tabs in all.`
}

function openGroup(args: Record<string, unknown>) {
  const r = findOne(current(), text(args.group), ['group', 'folder'], 'group or folder')
  go(() => reveal(r.node, r.ancestors))
  const where = r.ancestors.filter((a) => a.type === 'workspace' || a.type === 'category').map((a) => (a as { name: string }).name).join(' › ')
  return `${quote((r.node as { name: string }).name)} is shown, scrolled to (${where}): ${tabsIn(r.node)} tabs.`
}

function search(args: Record<string, unknown>) {
  const words = text(args.words)
  if (!words) throw new Error('Give the words to look for.')
  showSearch(words)
  const n = searchCount(current(), words)
  return `The search shows what ${quote(words)} finds: ${n.links} saved tabs and ${n.places} groups, folders or workspaces.`
}

function select(args: Record<string, unknown>) {
  const doc = current()
  const want = ids(args.ids)
  if (!want.length) { groups.clear(); items.clear(); return 'Nothing is picked now.' }
  const found = want.map((id) => { const r = locate(doc, id); if (!r) throw new Error(`No saved tab, folder or group has the id ${id}. Use tabcat_search first.`); return r })
  const kinds = new Set(found.map((r) => (r.node.type === 'group' ? 'group' : r.node.type === 'link' || r.node.type === 'folder' ? 'item' : 'other')))
  if (kinds.has('other')) throw new Error('Pick saved tabs, folders or groups (not workspaces or categories).')
  if (kinds.size > 1) throw new Error('Pick groups, or tabs and folders: one kind at a time, as the board does.')
  const ws = found[0]!.ancestors[0]
  const away = found.filter((r) => r.ancestors[0]?.id !== ws?.id).length
  go(() => reveal(found[0]!.node, found[0]!.ancestors))
  if (kinds.has('group')) groups.set(found.map((r) => r.node.id))
  else items.set(found.map((r) => r.node.id))
  return `${found.length} picked on the board${away ? ` (${away} of them in other workspaces, not shown)` : ''}, the first scrolled to. The person can act on them, or ask about them.`
}

function scrollTo(args: Record<string, unknown>) {
  const r = locate(current(), text(args.id))
  if (!r) throw new Error(`Nothing on the board has the id ${quote(text(args.id))}. Use tabcat_search first.`)
  go(() => reveal(r.node, r.ancestors))
  return `${quote((r.node as { name?: string }).name || (r.node as { url?: string }).url || '')} is scrolled to and flashed.`
}

// (the done lines name no argument that may be an id: the person reads them in the cat's bubble)
const ID = { type: 'string', description: 'Its id (as tabcat_search or tabcat_workspaces give it) or its name' }

/** Offered while this page is open (boot.ts) */
export function startViews() {
  addPageView({ name: 'open_workspace', about: 'Open a workspace on this page and show it (and one of its categories, if given).',
    params: { type: 'object', properties: { workspace: ID, category: { type: 'string', description: 'A category of it to show: its id or name' } }, required: ['workspace'] },
    done: { en: 'Opened the workspace', ko: '작업 공간을 열었어요' }, run: openWorkspace })
  addPageView({ name: 'open_group', about: 'Show a group or folder on this page: its workspace and category opened, unfolded, scrolled to.',
    params: { type: 'object', properties: { group: ID }, required: ['group'] },
    done: { en: 'Showed the group', ko: '그룹을 보여 드렸어요' }, run: openGroup })
  addPageView({ name: 'search', about: "Show the board's search with these words and its results, for the person to see and choose from.",
    params: { type: 'object', properties: { words: { type: 'string', description: 'The words to look for' } }, required: ['words'] },
    done: { en: 'Searched for “{words}”', ko: '“{words}”(으)로 검색했어요' }, run: search })
  addPageView({ name: 'select', about: 'Pick saved tabs and folders, or groups, on the board by their ids, as the person would (none: let go of all).',
    params: { type: 'object', properties: { ids: { type: 'array', items: { type: 'string' }, description: 'Their ids, all tabs and folders, or all groups' } }, required: ['ids'] },
    done: { en: 'Picked them on the board', ko: '보드에서 골라 두었어요' }, run: select })
  addPageView({ name: 'scroll_to', about: 'Scroll the board to a saved tab, folder or group by its id (its workspace opened), and flash it.',
    params: { type: 'object', properties: { id: { type: 'string', description: 'Its id' } }, required: ['id'] },
    done: { en: 'Scrolled to it', ko: '그곳으로 옮겨 보여 드렸어요' }, run: scrollTo })
}
