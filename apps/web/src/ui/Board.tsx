// The workspace open: its name, the columns control and its categories (tabs along the top), and the board: its groups in columns, a
// gap between two cards (a click: a new group there) and, below each column's last card, a New group card that shows as the pointer
// comes near. The category tabs are one list, each column of cards another (corecat lib/list: picked by clicks, Ctrl, Shift and keys;
// dragged, the things themselves carried, the others making room; the columns share one selection, so cards move between them);
// merging, a new column and the rest are the board's (boardDrag.ts). A box drawn on empty board picks the cards it covers, across
// columns (corecat lib/list's useListBox).
// A narrow screen: the groups in one column, in board order (08_v2_mobile.md).
import { useEffect, useRef, type ComponentProps, type ReactNode } from 'react'
import { Columns3, Menu, Plus } from 'lucide-react'
import { AnimatePresence, LayoutGroup, motion, useIsPresent } from 'motion/react'
import { ActionMenu } from '@corecat/ui/components/action-menu'
import { NearList } from '@corecat/ui/components/long-list'
import { NumberInput } from '@corecat/ui/components/number-input'
import { useList, useListBox } from '@corecat/ui/lib/list'
import type { Keys } from '@corecat/ui/lib/selection'
import { scrollFeel } from '@corecat/ui/lib/scroll-feel'
import { transitions } from '@corecat/ui/motion'
import { boardOrder, counts, locate, makeCategory, MAX_COLUMNS, type Category, type Doc, type Group, type Workspace } from '../data/model'
import { columnOf, moveGroups, newGroupWith, putNodes } from '../data/moves'
import { openEditor } from './Editor'
import { change, changeNow, current } from '../data/store'
import { t } from '../i18n'
import { drag, type Payload } from './boardDrag'
import { clickFolds, GroupCard } from './GroupCard'
import { edit, menuFor, removePicked } from './menus'
import { SearchDock } from './Search'
import { column, keepCard, wholeUpTo } from './near'
import { asMove, categoryPicks, clearSelection, groups, items, LEAVING, letGoOfField, movingNow, type ItemProps } from './selection'
import { shownInstead, setUi, useUi } from './state'
import { Sym } from './Symbol'
import { useSymbolSwap } from './swap'
import { dropUrls } from './urls'
import { RoleChip, ShareButton } from '@corecat/ui/share'
import { openShare, useSharing } from './Sharing'
import { Thumb, useScrollFeel } from './scrolls'
import { roleOf } from '../data/shares'
import { BoardSwitch, SPRING_CURVE, useWorkspaceSwitch } from './switching'

/** A category's tab: what the list gives it, and its menu's, it takes as its own. On its way out, leaving (what's carried lands where
 *  it went, not on it; gone by a drop: at once) */
function CatTab({ id, active, moving, fresh, children, ...rest }: { id: string; active: boolean; moving: boolean; fresh: boolean; children: ReactNode } & Partial<ItemProps> & ComponentProps<'button'>) {
  const here = useIsPresent()
  return (
    <motion.button type="button" {...(rest as object)} {...(here ? {} : LEAVING)} data-id={id} role="tab" aria-selected={active} className={`cat-tab${active ? ' active' : ''}${here || !moving ? '' : ' moved-away'}`}
      layout="position" transition={{ layout: moving ? { duration: 0 } : transitions.move }} initial={fresh && !moving ? { opacity: 0, scale: 0.85 } : false} animate={{ opacity: 1, scale: 1, transition: transitions.base }}
      exit={{ opacity: 0, scale: 0.85, transition: transitions.fast }}>
      {children}
    </motion.button>
  )
}

function CategoryBar({ ws, active, columns, narrow }: { ws: Workspace; active: string; columns: number; narrow: boolean }) {
  const ui = useUi()
  const addCat = () => void change((d) => {
    const w = d.workspaces.find((x) => x.id === ws.id)!
    const c = makeCategory()
    w.categories.push(c)
    return c.id
  }, { by: 'user', label: 'add-category' }).then((id) => typeof id === 'string' && setUi({ categories: { ...ui.categories, [ws.id]: id } }))
  const setColumns = (n: number) => void change((d) => { d.look.columns = Math.min(MAX_COLUMNS, Math.max(1, n)) }, { by: 'user', label: 'columns' })
  const open = (c: Category) => setUi({ categories: { ...ui.categories, [ws.id]: c.id } })
  // (the tabs shown last time, in this workspace: a new one springs in, the others glide to their places)
  const seen = useRef({ ws: ws.id, ids: new Set(ws.categories.map((c) => c.id)) })
  if (seen.current.ws !== ws.id) seen.current = { ws: ws.id, ids: new Set(ws.categories.map((c) => c.id)) }
  useEffect(() => { seen.current = { ws: ws.id, ids: new Set(ws.categories.map((c) => c.id)) } })
  // (another workspace: + glides to its new place with 1.x's spring, as the tabs fade over: ui/switching.tsx)
  const lastWs = useRef(ws.id)
  const switched = lastWs.current !== ws.id
  useEffect(() => { lastWs.current = ws.id })
  // (more tabs than fit: the bar scrolls sideways with give at its ends, the wheel's up and down too, a slim bar along its bottom)
  const bar = useRef<HTMLDivElement>(null), thumb = useRef<HTMLDivElement>(null)
  useEffect(() => { const feel = scrollFeel(bar.current!, thumb.current!, { axis: 'x' }); return () => feel.destroy() }, [])
  // (its tabs: a list. A click opens one, Ctrl/Shift pick; dragged, the tabs themselves are carried, the others making room; held over
  // another tab a moment, a drag of something else opens it: boardDrag.ts)
  const list = useList<Payload>({
    drag, pick: categoryPicks, id: `cats:${ws.id}`, keys: ws.categories.map((c) => c.id), axis: 'x', click: 'open', box: false,
    payload: (ids) => ({ kind: 'nodes', type: 'category', ids }),
    takes: (p) => p.kind === 'nodes' && p.type === 'category' && p.ids.every((id) => ws.categories.some((c) => c.id === id)),
    onMove: (p, to) => { if (p.kind === 'nodes') asMove(() => void changeNow((d) => putNodes(d, p.ids, ws.id, to.before) > 0 || false, { by: 'user', label: 'move' })) },
    onOpen: (id) => { const c = ws.categories.find((x) => x.id === id); if (c) open(c) },
    scroller: () => bar.current,
  })
  const moving = movingNow()
  return (
    <div className="cat-bar-box">
    <div id="cat-bar" {...list.props} ref={(el) => { bar.current = el; list.props.ref(el) }} role="tablist" aria-multiselectable={undefined} aria-orientation={undefined}>
      {!narrow && (
        <div className="col-ctl" aria-label={t('columns')}>
          <span className="inline-flex" title={t('columns')}><Columns3 className="size-4 text-muted-foreground" aria-hidden /></span>
          <NumberInput look="stepper" label={t('columns')} less={t('fewerColumns')} more={t('moreColumns')} value={columns} min={1} max={MAX_COLUMNS} onChange={setColumns} />
          <span className="tools-split" />
        </div>
      )}
      {/* (a category deleted: its tab shrinks away, the others and + gliding into its place. Another workspace: the last one's fade out
          where they were and its own settle in, not as if deleted and added: ui/switching.tsx) */}
      <AnimatePresence key={ws.id} initial={false} mode="popLayout">
      {ws.categories.map((c) => (
        <ActionMenu key={c.id} groups={menuFor(c)}>
          <CatTab id={c.id} {...list.item(c.id)} onDoubleClick={() => void edit(c)} active={c.id === active} moving={moving}
            fresh={!seen.current.ids.has(c.id)} onClick={(e) => { if (e.detail === 0) open(c) /* (keys) */ }}>
            <span className="name">{c.name}</span><span className="count">{counts([c]).link}</span>
            {/* (the line under the one open glides to the next opened: 1.x's slideCatLine) */}
            {c.id === active && <motion.span layoutId={`cat-line:${ws.id}`} className="cat-line" transition={transitions.move} aria-hidden />}
          </CatTab>
        </ActionMenu>
      ))}
      </AnimatePresence>
      <motion.button type="button" layout="position" transition={{ layout: switched ? { duration: 0.38, ease: SPRING_CURVE } : transitions.move }} className="icon-btn cat-add" data-ws={ws.id} aria-label={t('newCategory')} onClick={addCat}><Plus className="size-4" /></motion.button>
    </div>
    <div ref={thumb} className="corecat-thumb" hidden><div /></div>
    </div>
  )
}

/** A new group in `column` of the category on the board, before `beforeId` or after `afterId` (else at the column's end) */
async function addGroup(cat: Category, column: number, at: { beforeId?: string; afterId?: string | null }) {
  const v = await openEditor('group', {})
  if (!v) return
  await newGroupWith(cat.id, column, at, [], false, 'add-group', (d, id) => {
    const g = (d.workspaces.flatMap((w) => w.categories).find((c) => c.id === cat.id)?.groups.find((x) => x.id === id))
    if (g) Object.assign(g, { name: v.name, symbol: v.symbol ?? '', color: v.color ?? '', note: v.note ?? '' })
  })
}

/** Where groups dropped in a column's list go: before `before` (in its column), else after the column's last other card (in its
 *  column), else at the end of column `column` */
function placeIn(cat: Category, keys: readonly string[], column: number, ids: string[], before: string | null) {
  const d = current(), c = (d.workspaces.flatMap((w) => w.categories).find((x) => x.id === cat.id) ?? cat), at = (id: string) => c.groups.find((g) => g.id === id)
  const next = before ? at(before) : undefined
  if (next) return moveGroups(ids, cat.id, columnOf(d, c, next), { beforeId: next.id })
  const last = [...keys].reverse().map(at).find((g) => g && !ids.includes(g.id))
  return last ? moveGroups(ids, cat.id, columnOf(d, c, last), { afterId: last.id }) : moveGroups(ids, cat.id, column, {})
}

/** One column of cards: a list (all of them sharing the `groups` selection, so cards move between columns). Its box is the board's */
function Column({ cat, index, gs, whole, narrow, card, children }: { cat: Category; index: number; gs: Group[]; whole: number; narrow: boolean; card: (g: Group, item: ItemProps) => ReactNode; children?: ReactNode }) {
  const keys = gs.map((g) => g.id)
  const clicked = (id: string, k: Keys, at: Element | null) => {
    const g = gs.find((x) => x.id === id)
    if (k.ctrl || k.shift || groups.get().size) return groups.toggle(id)
    if (g && (g.items.length || g.note) && clickFolds(at)) void change((d) => { const r = locate(d, id); if (r) (r.node as Group).collapsed = !g.collapsed }, { by: 'view' })
  }
  const list = useList<Payload>({
    drag, pick: groups, id: String(index), keys, box: false,
    payload: (ids) => ({ kind: 'nodes', type: 'group', ids }),
    takes: (p) => p.kind === 'nodes' && p.type === 'group',
    onMove: (p, to) => { if (p.kind === 'nodes') asMove(() => void placeIn(cat, keys, index, p.ids, to.before)) },
    // (clicked as 1.x: Ctrl/⌘ or Shift, or any click while cards are picked, picks or unpicks it; else its head's empty space folds it.
    // Enter: a click without keys)
    click: (id, k, at) => clicked(id, k, at),
    onOpen: (id) => clicked(id, { ctrl: false, shift: false }, null),
    scroller: () => document.getElementById('board'),
  })
  const d = current()
  return (
    <div className="col" data-col={index} {...list.props}>
      {/* (a card's body only near sight, on a board with a lot on it: near.ts) */}
      <NearList ref={column} keys={keys} from={whole} keep={keepCard} scroller={() => document.getElementById('board')}>
      <AnimatePresence initial={false}>
        {gs.flatMap((g, k) => [
          // (a motion part, so it's let go of when it goes: AnimatePresence keeps any other for ever)
          k > 0 && !narrow ? <motion.div key={`gap:${g.id}`} exit={{ opacity: 0, transition: { duration: 0 } }} className="gap-slot" data-no-pick="" data-before={g.id} title={t('newGroupHere')} onClick={() => void addGroup(cat, columnOf(d, cat, g), { beforeId: g.id })} /> : null,
          card(g, list.item(g.id)),
        ])}
      </AnimatePresence>
      </NearList>
      {children}
    </div>
  )
}

function Columns({ cat, columns, groupTabs, narrow, defaultId }: { cat: Category; columns: number; groupTabs: boolean; narrow: boolean; defaultId: string | null }) {
  // (the groups shown last time: one that wasn't is new, and pops in; one that was has come from another column, and glides)
  const seen = useRef<Set<string>>(new Set())
  useEffect(() => { seen.current = new Set(cat.groups.map((g) => g.id)) })
  const card = (g: Group, item: ItemProps) => <GroupCard key={g.id} group={g} groupTabs={groupTabs} isDefault={g.id === defaultId} fresh={!seen.current.has(g.id)} item={item} />
  const whole = wholeUpTo(cat.groups)
  if (narrow) return <div className="columns narrow"><Column cat={cat} index={0} whole={whole} gs={boardOrder(cat, columns)} narrow card={card}>{!cat.groups.length && <div className="empty">{t('noGroups')}</div>}</Column></div>
  const n = Math.min(MAX_COLUMNS, Math.max(1, columns))
  const cols = Array.from({ length: n }, () => [] as Group[])
  cat.groups.forEach((g, i) => cols[Math.min(g.column ?? i % n, n - 1)]!.push(g))
  const d = current()
  return (
    <div className="columns">
      {cols.map((gs, i) => (
        <Column key={i} cat={cat} index={i} gs={gs} whole={whole} narrow={false} card={card}>
          <div className="col-tail">
            <button type="button" className="add-group" data-no-pick="" data-col={i} aria-label={t('newGroup')} onClick={() => {
              const last = gs.at(-1)
              void addGroup(cat, last ? columnOf(d, cat, last) : i, { afterId: last?.id ?? null })
            }}><Plus className="size-7" /></button>
          </div>
        </Column>
      ))}
    </div>
  )
}

// A box drawn on empty board space picks the cards it covers, across columns (Ctrl/⌘: adds to them; Shift: turns each over: the
// selection's box), letting go of the rows picked; a plain click there lets go of what's picked (corecat lib/list's useListBox; New group
// and the gaps between cards are their own: data-no-pick). Within a card: its rows' own (Items.tsx)
const boardPicks = { ...groups, boxed: (drawn: boolean) => { items.clear(); groups.boxed(drawn) } }

export function Main({ doc, ws, narrow, onMenu }: { doc: Doc; ws: Workspace; narrow: boolean; onMenu: () => void }) {
  const ui = useUi()
  const board = useRef<HTMLDivElement>(null), boardThumb = useRef<HTMLDivElement>(null)
  // (up and down: give at the ends and tabcat's slim bar, 1.x's; sideways, when the columns are wider: the browser's, with no bar. The
  // board stays the one that scrolls, its content in one box for the bar to follow it, from category to category)
  useScrollFeel(board, boardThumb)
  const box = useListBox({ pick: boardPicks })
  const open = ui.categories[ws.id], find = (id?: string) => ws.categories.find((c) => c.id === id)
  const cat = find(open) ?? find(shownInstead(open)) ?? ws.categories[0]
  const sharing = useSharing()
  // (the workspace's symbol changed: the new springs in, the old shrinking away, its name sliding over: ui/swap.ts)
  const title = useRef<HTMLDivElement>(null)
  // (another workspace: its heading and categories fade over the last one's, its cards arriving as those leave: ui/switching.tsx)
  const main = useRef<HTMLElement>(null)
  useWorkspaceSwitch(ws.id, main)
  useSymbolSwap(ws.id, ws.symbol, title, ':scope > .ws-sym', ':scope > h1')
  // Delete: what's picked deleted; Esc: let go of it
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement | null)?.closest('input, textarea, select, [contenteditable], [role=dialog], [role=menu]')) return
      if (!groups.get().size && !items.get().size) return
      if (e.defaultPrevented) return // (an Escape that closed a menu, say: what's picked stays until the next)
      if (e.key === 'Escape') clearSelection()
      else if (e.key === 'Delete' || e.key === 'Backspace') { e.preventDefault(); void removePicked() }
    }
    addEventListener('keydown', onKey)
    return () => removeEventListener('keydown', onKey)
  }, [])
  useEffect(() => clearSelection(), [cat?.id])
  return (
    <main id="main" ref={main}>
      <div id="topbar">
        {narrow && <button type="button" className="panel-toggle" aria-label={t('menu')} onClick={onMenu}><Menu className="size-[18px]" /></button>}
        <div id="ws-head" data-ws={ws.id}><div className="ws-title" ref={title} onDoubleClick={() => void edit(ws)}>{ws.symbol ? <Sym symbol={ws.symbol} className="ws-sym" /> : null}<h1>{ws.name}</h1></div>{ws.description ? <span className="desc">{ws.description}</span> : null}
          {sharing && <ShareButton root={{ id: ws.id, share: ws.share }} onOpen={() => openShare(ws)} />}
          {sharing && ws.share && <RoleChip role={roleOf(ws.share)} />}</div>
      </div>
      <CategoryBar ws={ws} active={cat?.id ?? ''} columns={doc.look.columns} narrow={narrow} />
      {/* (another category or workspace: the cards there leave, then the new ones arrive, 1.x's switchBoard) */}
      <BoardSwitch of={`${ws.id}/${cat?.id ?? ''}`} className="board-box">
      <div id="board" ref={(el) => { board.current = el; box.props.ref(el) }} data-parent={cat?.id} className={cat && !cat.groups.length ? 'board empty-cat' : 'board'}
        onPointerDown={(e) => { if (!(e.target as Element).closest('#board .tc-group')) letGoOfField(e); box.props.onPointerDown(e) }}
        onDragOver={(e) => { if (cat && e.dataTransfer.types.includes('text/uri-list')) e.preventDefault() }}
        onDrop={(e) => { if (cat) dropUrls(e, cat) }}>
        <div className="board-content">
          {cat ? <LayoutGroup id={cat.id}><Columns key={cat.id} cat={cat} columns={doc.look.columns} groupTabs={doc.look.groupTabs} narrow={narrow} defaultId={doc.look.defaultGroupId} /></LayoutGroup> : <div className="empty">{t('noGroups')}</div>}
        </div>
      </div>
      <Thumb ref={boardThumb} />
      </BoardSwitch>
      <SearchDock />
    </main>
  )
}
