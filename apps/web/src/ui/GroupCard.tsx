// A group's card: its symbol, name and how many links; its tools (add a link or folder, its note, open all, more); its note; its links.
// Right-click (or ⋯): what can be done to it. It's one of its column's list (Board.tsx: corecat lib/list), clicked as in 1.x: a click
// on its head's empty space folds or unfolds it; Ctrl/⌘- or Shift-click picks or unpicks it, as does any click on it while cards are
// picked. Its head drags it (and the others picked), see-through; its own buttons are neither.
// It glides to its new place when it moves (motion's layout; into another column too: its layoutId; a drop or keys: corecat's glide
// instead), pops in when new and shrinks away when taken out; its body folds (ui/Folds.tsx).
import { useRef } from 'react'
import { motion, useIsPresent } from 'motion/react'
import { ChevronDown, ExternalLink, FolderPlus, Link2, MoreHorizontal, NotebookText } from 'lucide-react'
import { useNear } from '@corecat/ui/components/long-list'
import { transitions } from '@corecat/ui/motion'
import { ActionMenu } from '@corecat/ui/components/action-menu'
import { ButtonMenu } from '@corecat/ui/components/button-menu'
import { change } from '../data/store'
import { locate, textSymbol, type Group } from '../data/model'
import { t } from '../i18n'
import { Folds } from './Folds'
import { Items } from './Items'
import { allLinks } from './links'
import { add, edit, menuFor } from './menus'
import { bodyHeight } from './near'
import { Note, startNote, useNoting } from './Note'
import { openLinks } from './open'
import { groups, LEAVING, movingNow, type ItemProps } from './selection'
import { Sym } from './Symbol'
import { useNarrow } from './state'
import { useSymbolSwap } from './swap'

// (1.x's: a click on these in a card's head doesn't fold it)
const HEAD_KEEP = '.name, .node-sym, button, textarea, input'
/** Whether a click on a card, pressed on `at`, folds it (1.x: on its head's empty space, not on its name, symbol or a button) */
export const clickFolds = (at: Element | null) => !at?.closest(HEAD_KEEP)

/** `fresh`: new on the board (it pops in), rather than come from another column (it glides from there). `item`: what its column's
 *  list gives it (corecat lib/list) */
export function GroupCard({ group, groupTabs, isDefault, fresh = false, item }: { group: Group; groupTabs: boolean; isDefault?: boolean; fresh?: boolean; item?: ItemProps }) {
  const noting = useNoting(group.id)
  const links = allLinks(group.items)
  const empty = !group.items.length && !group.note && !noting
  const toggle = () => { if (!empty) void change((d) => { const r = locate(d, group.id); if (r) (r.node as Group).collapsed = !group.collapsed }, { by: 'view' }) }
  const title = textSymbol(group.symbol) ? `${textSymbol(group.symbol)} ${group.name}` : group.name
  const style = group.color ? { '--g': `var(--group-${group.color})`, '--g-dark': `var(--group-${group.color}-dark)` } as React.CSSProperties : undefined
  // (on its way out it's no longer the board's: no id, nothing to press, leaving (what's carried lands where it went, not on it). Gone
  // by a drop or keys: at once)
  const here = useIsPresent()
  const moving = movingNow()
  // (its symbol changed, typed in the editor or however: the new one springs in, the old shrinks away, the name slides over: ui/swap.ts)
  const card = useRef<HTMLElement>(null)
  useSymbolSwap(group.id, group.symbol, card, ':scope > .group-head > .node-sym', ':scope > .group-head > .node-info')
  return (
    <motion.section ref={card} {...item} {...(here ? {} : LEAVING)} layout="position" layoutId={`group:${group.id}`} transition={{ layout: moving ? { duration: 0 } : transitions.move }} data-type="group"
      initial={fresh && !moving ? { opacity: 0, scale: 0.94 } : false} animate={{ opacity: 1, scale: 1, transition: transitions.base }} exit={{ opacity: 0, scale: 0.96, transition: transitions.fast }}
      className={`tc-group${group.collapsed ? ' collapsed' : ''}${empty ? ' empty-group' : ''}${here ? '' : moving ? ' leaving moved-away' : ' leaving'}`}
      data-id={here ? group.id : undefined} data-color={group.color || undefined} style={style}>
      <ActionMenu groups={menuFor(group)}>
        {/* (its own buttons: not a press that picks or drags it) */}
        <header className="group-head" onPointerDown={(e) => {
          // (its own buttons: not a press on the card, unless cards are picked: then they're still, 1.x's select mode)
          if ((e.target as Element).closest('button, textarea, input') && !groups.get().size) e.stopPropagation()
        }}>
          {group.symbol ? <span className="node-sym"><Sym symbol={group.symbol} /></span> : null}
          <div className="node-info">
            <div className="node-line">
              <span className="name" data-tip-cut="" onDoubleClick={() => void edit(group)}>{group.name}</span>
              <span className="count">{links.length}</span>
              {isDefault && <span className="default-mark" title={t('m_setDefault')} data-tip-at="pointer" />}
              {!empty && <button type="button" className="icon-btn collapse-btn" aria-label={group.collapsed ? t('unfold') : t('fold')} aria-expanded={!group.collapsed} onClick={toggle}><ChevronDown className="ico size-4" /></button>}
            </div>
            <div className="node-tools">
              <button type="button" className="icon-btn edits" aria-label={t('addLink')} title={t('addLink')} onClick={() => void add('link', group.id)}><Link2 className="size-[15px]" /></button>
              <button type="button" className="icon-btn edits" aria-label={t('addFolder')} title={t('addFolder')} onClick={() => void add('folder', group.id)}><FolderPlus className="size-[15px]" /></button>
              <span className="tools-split edits" />
              <button type="button" className="icon-btn edits" aria-label={t('editNote')} title={t('editNote')} onClick={() => { if (group.collapsed) toggle(); startNote(group.id) }}><NotebookText className="size-[15px]" /></button>
              <button type="button" className="icon-btn" aria-label={t('openAll')} title={t('openAll')} disabled={!links.length} onClick={() => openLinks(links.map((l) => l.url), { group: groupTabs ? { id: group.id, title, color: group.color } : undefined })}><ExternalLink className="size-[15px]" /></button>
              <ButtonMenu label={t('more')} items={menuFor(group).flat()}>
                <button type="button" className="icon-btn" aria-label={t('more')} title={t('more')}><MoreHorizontal className="size-[15px]" /></button>
              </ButtonMenu>
            </div>
          </div>
        </header>
      </ActionMenu>
      <Folds open={!group.collapsed && !empty}>
        <Body group={group} noting={noting} />
      </Folds>
    </motion.section>
  )
}

/** What's in a card, there only near sight on a board with a lot on it (near.ts). Its rows' own, and their list's box (Items.tsx); not a
 *  press on the card, unless cards are picked */
function Body({ group, noting }: { group: Group; noting: boolean }) {
  const narrow = useNarrow()
  const { ref, near, room } = useNear(group.id, bodyHeight(group, narrow))
  return (
    <div ref={ref} className="group-body" style={near ? undefined : { height: room }} onPointerDown={(e) => { if (!groups.get().size) e.stopPropagation() }}>
      {near && <>
        <Note id={group.id} note={group.note} editing={noting} />
        <Items items={group.items} parent={group.id} />
      </>}
    </div>
  )
}
