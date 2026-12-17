// The left panel: tabcat, the workspaces (each with how many links), and the way to the trash, help, about and settings. On a
// computer it folds to a rail of its icons as 1.x's did (App, corecat's <Rail>; 18_v2_sidebar_rail.md): `folded`, its rows square, each says
// what it is beside the rail (data-tip-at="side"), a + at the workspaces' end, and tabcat's logo opens it again; on a phone it's in the
// drawer.
// The workspaces are a list (corecat lib/list): a click opens one, Ctrl/Shift pick; dragged, they're carried themselves, the others
// making room. Those shared with this account by others are a list of their own, below a line.
import { HelpCircle, Languages, MonitorDown, PanelLeft, Plus, Trash2, Users } from 'lucide-react'
import { useEffect, useRef, useState, type ComponentProps, type PointerEvent as ReactPointerEvent, type ReactNode } from 'react'
import { SideFoot, SideHead, SideRow } from '@corecat/ui/components/app-sidebar'
import { Bulb, NEWS_WORDS, NewsDialog, useNews } from '@corecat/ui/components/whats-new'
import { NEWS, RELEASES } from '../news'
import { ChoiceMenu } from '@corecat/ui/components/choice-menu'
import { AnimatePresence, motion, useIsPresent } from 'motion/react'
import { useList } from '@corecat/ui/lib/list'
import { meets } from '@corecat/ui/lib/marquee'
import { keysOf } from '@corecat/ui/lib/selection'
import { transitions } from '@corecat/ui/motion'
import { counts, makeWorkspace, makeCategory, makeGroup, type Workspace } from '../data/model'
import { changeNow, change } from '../data/store'
import { putNodes } from '../data/moves'
import { currentLang, t } from '../i18n'
import { useLang } from './lang'
import { languageOf, setLanguage } from './Settings'
import { useDoc } from './doc'
import { listed } from '../data/trash'
import { setUi } from './state'
import { openPanel } from './panels'
import { drag, type Payload } from './boardDrag'
import { asMove, LEAVING, movingNow, workspacePicks, type ItemProps, drawBox } from './selection'
import { Logo, Sym } from './Symbol'
import { useSymbolSwap } from './swap'
import { ActionMenu } from '@corecat/ui/components/action-menu'
import { edit, menuFor } from './menus'
import { AccountButton } from './Account'
import { useInstall } from './install'
import { MailButton, received, sw, useOwnerOf } from './Sharing'
import { Scrolls } from './scrolls'
import { foldingNow } from '@corecat/ui/lib/fold'

/** What glides as the sidebar folds to its rail and opens again (corecat's <Rail>; 1.x's PANEL_FLIP) */
export const SIDEBAR_FLIP = '.brand-logo > *, .brand .panel-toggle, .ws-item, .ws-split, .side-rows > *, [data-side-foot] > *' // (the logo itself: its button grows in the rail)

const linksIn = (w: Workspace) => counts([w]).link

/** A workspace's symbol in its row: a new one springs in, the old shrinking away (ui/swap.ts) */
function SymSlot({ id, symbol }: { id: string; symbol: string }) {
  const slot = useRef<HTMLSpanElement>(null)
  useSymbolSwap(id, symbol, slot, ':scope > .sym')
  return <span ref={slot} className="sym-slot"><Sym symbol={symbol} /></span>
}

/** A workspace in its list: what the list gives it, and its menu's, it takes as its own (on its way out, leaving: what's carried lands
 *  where it went, not on it) */
function WsItem({ id, fresh, moving, children, ...rest }: { id: string; fresh: boolean; moving: boolean; children: ReactNode } & Partial<ItemProps> & ComponentProps<'li'>) {
  const here = useIsPresent()
  return (
    <motion.li {...(rest as object)} {...(here ? {} : LEAVING)} data-id={id}
      layout="position" transition={{ layout: moving || foldingNow() ? { duration: 0 } : transitions.move }} initial={fresh && !moving ? { opacity: 0, scale: 0.85 } : false}
      animate={{ opacity: 1, scale: 1, transition: transitions.base }} exit={{ opacity: 0, scale: 0.96, transition: transitions.fast }}>
      {children}
    </motion.li>
  )
}

/** Workspaces, in order: one list (`mine`, or `theirs`: shared with this account by others, each put in order among its own) */
function WsList({ id, ws, active, folded, onPick, fresh, ownerOf }: { id: string; ws: Workspace[]; active: string; folded: boolean; onPick: (id: string) => void; fresh: (w: Workspace) => boolean; ownerOf: (w: Workspace) => string | undefined }) {
  const box = useRef<HTMLUListElement | null>(null)
  const list = useList<Payload>({
    drag, pick: workspacePicks, id: `ws:${id}`, keys: ws.map((w) => w.id), click: 'open', box: false,
    payload: (ids) => ({ kind: 'nodes', type: 'workspace', ids }),
    takes: (p) => p.kind === 'nodes' && p.type === 'workspace' && p.ids.every((x) => ws.some((w) => w.id === x)),
    onMove: (p, to) => { if (p.kind === 'nodes') asMove(() => void changeNow((d) => putNodes(d, p.ids, null, to.before) > 0 || false, { by: 'user', label: 'move' })) },
    onOpen: onPick,
    // (dragged near the list's top or bottom, it scrolls: the list's ScrollArea)
    scroller: () => box.current?.closest<HTMLElement>('[data-scroller]') ?? null,
  })
  const moving = movingNow()
  return (
    <ul className={`ws-list ws-${id}`} {...list.props} ref={(el) => { box.current = el; list.props.ref(el) }} aria-label={undefined}>
      <AnimatePresence initial={false}>{ws.map((w) => (
        <ActionMenu key={w.id} groups={menuFor(w)}><WsItem id={w.id} {...list.item(w.id)} fresh={fresh(w)} moving={moving}
          onDoubleClick={() => void edit(w)} className={`ws-item${w.id === active ? ' active' : ''}`}
          // (folded: its name, and whose it is; open: only whose, its name only when cut short)
          title={folded ? [w.name, received(w) ? ownerOf(w) : w.description].filter(Boolean).join('\n') : received(w) ? ownerOf(w) : undefined} data-tip-at="side" data-share={w.share || undefined}
          aria-current={w.id === active ? 'page' : undefined}>
          <SymSlot id={w.id} symbol={w.symbol} />
          <span className="name" data-rail-label="" data-tip-cut={received(w) || folded ? undefined : ''}>{w.name}</span>
          <span className="count" data-rail-label="">{linksIn(w)}</span>
        </WsItem></ActionMenu>
      ))}</AnimatePresence>
    </ul>
  )
}

/** A box drawn on the workspaces' empty space (below and between them) picks those it covers, both lists' (plain: those; Ctrl/⌘: added;
 *  Shift: each turned over); a click there lets go of them all */
function boxWorkspaces(e: ReactPointerEvent<HTMLElement>) {
  const at = e.target as Element
  if (at.closest('[data-pick], button, a, input')) return
  const keys = keysOf(e)
  drawBox(e, {
    box: (r, ev) => workspacePicks.box([...document.querySelectorAll<HTMLElement>('#ws-list [data-pick="workspaces"]:not([data-leaving])')].filter((x) => meets(x.getBoundingClientRect(), r)).map((x) => x.dataset.key!), keysOf(ev)),
    cancelled: () => workspacePicks.unbox(),
    done: (drawn) => workspacePicks.boxed(drawn || keys.ctrl || keys.shift),
  })
}

export function Sidebar({ workspaces, active, onPick, onClose, onOpen, folded = false }: { workspaces: Workspace[]; active: string; onPick: (id: string) => void; onClose: () => void; onOpen?: () => void; folded?: boolean }) {
  const add = () => void change((d) => {
    const w = makeWorkspace({ categories: [makeCategory({ groups: [makeGroup({ name: t('defInbox'), symbol: '📥', column: 0 })] })] })
    d.workspaces.push(w)
    return w.id
  }, { by: 'user', label: 'add-workspace' }).then((id) => typeof id === 'string' && onPick(id))
  const ownerOf = useOwnerOf()
  // (those shared with this account by others: apart, below a line; a shared workspace not here yet: not shown)
  const shown = workspaces.filter((w) => !w.stub)
  const mine = shown.filter((w) => !received(w)), theirs = shown.filter(received)
  // (those shown last time: a new one springs in, the others glide to their places, 1.x's)
  const seen = useRef(new Set(shown.map((w) => w.id)))
  useEffect(() => { seen.current = new Set(shown.map((w) => w.id)) })
  const list = (id: string, ws: Workspace[]) => <WsList id={id} ws={ws} active={active} folded={folded} onPick={onPick} fresh={(w) => !seen.current.has(w.id)} ownerOf={ownerOf} />
  return (
    <nav id="sidebar" className={onOpen ? undefined : 'side-panel'} aria-label={t('workspaces')} data-tip-side={onOpen ? undefined : ''} /* (in the rail: beside the rail) */>
      {/* (corecat's head, every app's: the logo and the name. Folded: the logo opens it, the panel button showing over it as the pointer
          comes, 1.x's; open beside the board: the logo folds it too. No tooltip on it) */}
      <SideHead className="brand" name="tabcat" logo={folded
        ? <button type="button" className="brand-logo rail-open" aria-label={t('expandSidebar')} data-no-tip="" onClick={onOpen}><Logo className="size-7 rail-logo" /></button>
        : onOpen
          ? <button type="button" className="brand-logo rail-shut" aria-label={t('collapseSidebar')} data-no-tip="" onClick={onClose}><Logo className="size-7" /></button>
          : <span className="brand-logo"><Logo className="size-7" /></span>}>
        {/* (folded: unseen over the logo, shown there as the pointer comes to it; it glides there as the panel folds, fading) */}
        <button type="button" className="panel-toggle" aria-label={t('collapseSidebar')} aria-hidden={folded || undefined} tabIndex={folded ? -1 : undefined} onClick={onClose}><PanelLeft className="size-[18px]" /></button>
      </SideHead>
      <div className="side-title" data-rail-label=""><span>{t('workspaces')}</span><button type="button" className="ws-add" aria-label={t('newWorkspace')} onClick={add}><Plus className="size-4" /></button></div>
      {/* (the workspaces, and what's below them on a short window, scroll with give and tabcat's slim bar: ui/scrolls.tsx, 1.x's) */}
      <Scrolls className="ws-list-scroll"><div id="ws-list" onPointerDown={boxWorkspaces}>
        {list('mine', mine)}
        {/* (the line goes with the last shared workspace, at once) */}
        {theirs.length > 0 && <motion.div layout="position" transition={{ layout: foldingNow() ? { duration: 0 } : transitions.move }} className="ws-split" title={sw('sharedWithYou')} data-tip-at="side"><Users className="size-[13px]" /><span className="label" data-rail-label="">{sw('shared')}</span></motion.div>}
        {theirs.length > 0 && list('theirs', theirs)}
        {/* (the Trash, after the last workspace, as bibcat's and dbcat's: what was deleted in the last 30 days, how many) */}
        <TrashRow folded={folded} />
        {/* (the rail: a new workspace at the list's end, as 1.x's) */}
        <button type="button" className="rail-add" aria-label={t('newWorkspace')} title={t('newWorkspace')} data-tip-at="side" onClick={add}><Plus className="size-[17px]" /></button>
      </div></Scrolls>
      <Scrolls className="side-foot-scroll"><div className="side-foot">
        {/* (every app's foot in the one order, Install the app, Mailbox, Account, Language, Settings, About, with tabcat's Help after
            Install the app (the user's round 4)) */}
        <Foot folded={folded} />
      </div></Scrolls>
    </nav>
  )
}
export { setUi }

const LANGS = [{ value: 'en', label: 'English' }, { value: 'ko', label: '한국어' }] as const

/** The Trash's row, after the workspaces (a workspace's look): how many things are in it; pressed, its dialog */
function TrashRow({ folded }: { folded: boolean }) {
  const n = listed(useDoc()).length
  return (
    <div id="btn-trash" role="button" tabIndex={0} className="ws-item ws-trash" title={folded ? t('trash') : undefined} data-tip-at="side"
      onClick={() => openPanel('trash')} onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openPanel('trash') } }}>
      <span className="sym-slot"><Trash2 className="size-4" /></span>
      <span className="name">{t('trash')}</span>
      <span className="count">{n || ''}</span>
    </div>
  )
}

/** "What's new" (corecat 1.7.0's): the bulb, lit while this browser hasn't opened the newest news (news.ts), and its window. corecat's
 *  SideFoot draws it after its own Install row; tabcat draws Install itself, with Help after it, so this is drawn here, under Install */
function NewsRow({ folded }: { folded: boolean }) {
  const lang = useLang()
  const [open, setOpen] = useState(false)
  const { lit, seen } = useNews(NEWS)
  const w = NEWS_WORDS[lang] ?? NEWS_WORDS.en
  return <>
    <SideRow id="side-news" icon={<Bulb lit={lit} />} data-news-lit={lit || undefined} onClick={() => { setOpen(true); seen() }} title={folded ? w.row : undefined} data-tip-at="side"
      label={<>{w.row}{lit && <span className="sr-only"> ({w.unseen})</span>}</>} />
    <NewsDialog open={open} onOpenChange={setOpen} lang={lang} news={NEWS} releases={RELEASES} />
  </>
}

/** Every app's foot (corecat's SideFoot): Install the app (while it can be, and shown in the sidebar), What's new, then tabcat's Help, Mailbox (with
 *  sharing), Account, Language (the language's own name; a menu: the browser's or one of the two), Settings, About */
function Foot({ folded }: { folded: boolean }) {
  const lang = useLang()
  const { offered, inSidebar, install } = useInstall()
  const look = useDoc().look
  const side = { 'data-tip-at': 'side' } as const
  return <>
    {/* (Install the app and What's new before Help: SideFoot's own rows, drawn here so Help can follow them) */}
    <div className="side-rows">
      {offered && inSidebar && <SideRow id="side-install" icon={<MonitorDown />} label={t('installTheApp')} onClick={() => void install()} title={folded ? t('installTheApp') : undefined} {...side} />}
      <NewsRow folded={folded} />
      <SideRow id="btn-help" icon={<HelpCircle />} label={t('help')} onClick={() => openPanel('help')} title={folded ? t('help') : undefined} {...side} />
    </div>
    <SideFoot lang={lang}
      mail={<MailButton />} account={<AccountButton />}
      language={(
        <ChoiceMenu fit label={t('language')} value={languageOf(look)} onChange={setLanguage}
          options={[{ value: 'auto', label: t('languageAuto') }, ...LANGS]}>
          <SideRow id="side-language" icon={<Languages />} label={LANGS.find((l) => l.value === currentLang())?.label ?? 'English'} {...side} />
        </ChoiceMenu>
      )}
      settings={() => openPanel('settings')} about={() => openPanel('about')} />
  </>
}
