// A group's links and folders (folders within folders, a guide line beside what's in each): each card's and each folder's rows one list
// (corecat lib/list, all sharing the `items` selection, so rows move between them). Clicked as 1.x: a click opens a link (Ctrl/⌘: in
// the background) or folds a folder; Shift-click picks or unpicks one (rows of one card at a time); dragged, the rows themselves are carried (and the others picked), the rows where it'd go making
// room. Into a folder's middle, and onto what isn't a list, is the board's (boardDrag.ts). Rows glide when the order changes (a drop or
// keys: corecat's glide), grow in and shrink away; a folder folds (ui/Folds.tsx).
import { ChevronDown, Folder as FolderIcon } from 'lucide-react'
import { useRef, type PointerEvent as ReactPointerEvent, type ReactNode } from 'react'
import { AnimatePresence, motion, useIsPresent } from 'motion/react'
import { transitions } from '@corecat/ui/motion'
import { ActionMenu } from '@corecat/ui/components/action-menu'
import { useList } from '@corecat/ui/lib/list'
import type { Keys } from '@corecat/ui/lib/selection'
import { fitsDepth, locate, type Folder, type Item, type Link } from '../data/model'
import { moveItems } from '../data/moves'
import { change, current } from '../data/store'
import { t } from '../i18n'
import { drag, type Payload } from './boardDrag'
import { Favicon } from './Favicon'
import { Folds } from './Folds'
import { edit, menuFor } from './menus'
import { openLinks } from './open'
import { asMove, boxLook, groups, items as picks, LEAVING, movingNow, outermost, type ItemProps } from './selection'
import { Sym } from './Symbol'
import { useSymbolSwap } from './swap'
import { isPicSymbol } from './text'

// (what a link's icon comes from, when it has no symbol or icon of its own: its site)
const siteOf = (url: string) => { try { return new URL(url).origin } catch { return url } }

/**
 * A row: it glides to its new place when the order changes (motion's layout, as the cards; moved by a drop or keys, corecat glides it
 * instead), a new one grows in, one taken out shrinks away (1.x's FLIP, pop and fold-out). On its way out it's no longer one of the
 * list's: no id, nothing to press, leaving (what's carried lands where it went, not on it); gone by a drop, at once. `item`: what the
 * list gives it (a folder's; a link's goes on its link)
 */
function Row({ id, type, className, item, children }: { id: string; type: 'link' | 'folder'; className: string; item?: ItemProps; children: ReactNode }) {
  const here = useIsPresent()
  const moving = movingNow()
  return (
    <motion.li
      {...item} {...(here ? {} : LEAVING)}
      layout="position" transition={{ layout: moving ? { duration: 0 } : transitions.move }}
      initial={moving ? false : { opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1, height: 'auto', transition: transitions.base }}
      exit={{ opacity: 0, scale: 0.96, height: 0, overflow: 'clip', transition: transitions.fast }}
      className={here ? `item${className}` : `leaving${moving ? ' moved-away' : ''}${className}`} data-id={here ? id : undefined} data-type={type}
    >
      {children}
    </motion.li>
  )
}

function LinkRow({ link, item }: { link: Link; item: ItemProps }) {
  const icon = link.symbol ? (isPicSymbol(link.symbol as string) ? <img className="fav" alt="" draggable={false} src={link.symbol as string} /> : <Sym symbol={link.symbol as string} />) : <Favicon url={link.url} icon={link.icon} />
  const open = (bg: boolean) => openLinks([link.url], { active: !bg })
  // (its symbol or icon changed: the new one springs in, the old shrinking away: ui/swap.ts)
  const row = useRef<HTMLAnchorElement>(null)
  useSymbolSwap(link.id, (link.symbol as string) || link.icon || siteOf(link.url), row, ':scope > :is(.fav, .sym)')
  return (
    <Row id={link.id} type="link" className="">
      <ActionMenu groups={menuFor(link)}>
        <a ref={row} {...item} className="link-row" href={link.url} title={[link.name || link.url, link.url, link.description].filter(Boolean).join('\n')} draggable={false}
          // (a click opens it: the list's; the browser's own, only by keys)
          onClick={(e) => { e.preventDefault(); if (e.detail === 0) open(false) }}
          onAuxClick={(e) => { if (e.button === 1) { e.preventDefault(); open(true) } }}>
          {icon}<span className="name">{link.name}</span>{link.description ? <span className="desc">{link.description}</span> : null}
        </a>
      </ActionMenu>
    </Row>
  )
}

function FolderRow({ folder, item }: { folder: Folder; item: ItemProps }) {
  const toggle = () => void change((d) => { const r = locate(d, folder.id); if (r) (r.node as Folder).collapsed = !folder.collapsed }, { by: 'view' })
  const head = useRef<HTMLDivElement>(null)
  useSymbolSwap(folder.id, folder.symbol, head, ':scope > .sym')
  return (
    <Row id={folder.id} type="folder" className={` folder${folder.collapsed ? ' collapsed' : ''}`} item={item}>
      <ActionMenu groups={menuFor(folder)}>
        {/* (a click folds it: the list's) */}
        <div ref={head} className="folder-head" onDoubleClick={() => void edit(folder)} role="button" tabIndex={0} aria-expanded={!folder.collapsed}
          onKeyDown={(e) => { if (e.key === 'Enter') toggle() }}>
          <span className="twisty"><ChevronDown className="size-[13px]" /></span>
          {folder.symbol ? <Sym symbol={folder.symbol} /> : <span className="sym sym-icon"><FolderIcon className="size-[15px]" /></span>}
          <span className="node-line"><span className="name" data-tip-cut="">{folder.name}</span><span className="count">{folder.items.length}</span></span>
        </div>
      </ActionMenu>
      <Folds open={!folder.collapsed}><Items items={folder.items} parent={folder.id} nested /></Folds>
    </Row>
  )
}

/** The card a row is in, on the board (not one on its way out of another) */
const cardOf = (key: string) => [...document.querySelectorAll(`#board [data-pick="items"][data-key="${CSS.escape(key)}"]`)].find((x) => !x.closest('[data-leaving]'))?.closest<HTMLElement>('.group')?.dataset.id ?? null

/** Links and folders carried, whichever they are */
const rowsOf = (keys: string[]): Payload | null => {
  const ids = outermost(keys), d = current()
  const nodes = ids.map((id) => locate(d, id)?.node)
  if (!ids.length || nodes.some((n) => !n || (n.type !== 'link' && n.type !== 'folder'))) return null
  return { kind: 'nodes', type: nodes.some((n) => n!.type === 'folder') ? 'folder' : 'link', ids }
}

const NONE: Keys = { ctrl: false, shift: false }

export function Items({ items, parent, nested = false }: { items: Item[]; parent: string; nested?: boolean }) {
  // (clicked as 1.x: Shift-click picks or unpicks a row, as does any click on one in the card whose rows are picked (only rows of that
  // card are picked together); otherwise a click opens a link (Ctrl/⌘: in the background) or folds a folder. Enter: a click without keys)
  const clicked = (key: string, k: Keys) => {
    const n = items.find((x) => x.id === key)
    if (!n) return
    const card = cardOf(key), first = [...picks.get()][0], pickedCard = first ? cardOf(first) : null
    if (k.shift || (pickedCard && card === pickedCard)) { if (!pickedCard || card === pickedCard) picks.toggle(key); return }
    picks.clear()
    if (n.type === 'link') openLinks([n.url], { active: !k.ctrl })
    else void change((d) => { const r = locate(d, n.id); if (r) (r.node as Folder).collapsed = !n.collapsed }, { by: 'view' })
  }
  const list = useList<Payload>({
    drag, pick: picks, id: parent, keys: items.map((n) => n.id),
    payload: rowsOf,
    // (links and folders, a folder only where it fits: so deep, at most)
    takes: (p) => p.kind === 'nodes' && (p.type === 'link' || p.type === 'folder') && p.ids.every((id) => {
      const r = locate(current(), id)
      return !!r && (r.node.type === 'link' || r.parent?.id === parent || fitsDepth(current(), parent, r.node))
    }),
    onMove: (p, to) => { if (p.kind === 'nodes') asMove(() => void moveItems(p.ids, parent, to.before)) },
    click: (key, k) => clicked(key, k),
    onOpen: (key) => clicked(key, NONE),
    scroller: () => document.getElementById('board'),
  })
  // (a box among the rows, the list's own: only with Shift, as 1.x, drawn dashed; none while cards are picked, a click there being the
  // card's. A press on a folder's empty space isn't one on the folder)
  const down = (e: ReactPointerEvent<HTMLElement>) => {
    if (e.shiftKey && !groups.get().size) { list.props.onPointerDown(e); if (e.isPropagationStopped()) boxLook('picking-items') }
    if (nested && e.target === e.currentTarget) e.stopPropagation()
  }
  return (
    <ul className="items" data-parent={parent} data-empty={nested ? t('emptyFolder') : t('dropTabsHere')} {...list.props} onPointerDown={down}>
      <AnimatePresence initial={false}>
        {items.map((n) => (n.type === 'folder'
          ? <FolderRow key={n.id} folder={n} item={list.item(n.id)} />
          : <LinkRow key={n.id} link={n} item={list.item(n.id)} />))}
      </AnimatePresence>
    </ul>
  )
}
