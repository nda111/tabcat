// The Trash (1.x's Recently deleted, #trash; the data is data/trash.ts): what was deleted in the last 30 days, newest first, each with where it was
// how long ago, and how long it's kept still (in dbcat's words and colour). Restore puts it back where it was (or as near as is left) and shows it, as an undo step; it can be deleted for good,
// or all of it at once. The list follows the doc (an undo that puts something back on the board takes it off the list); rows leaving
// fold away.
import { AnimatePresence, motion } from 'motion/react'
import { Trash2 } from 'lucide-react'
import { Button } from '@corecat/ui/components/button'
import { Dialog, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@corecat/ui/components/dialog'
import { ScrollingDialogContent } from './scrolls'
import { transitions } from '@corecat/ui/motion'
import { counts, locate, type TrashEntry } from '../data/model'
import { daysLeft, forget, goes, listed, restore } from '../data/trash'
import * as store from '../data/store'
import { currentLang, words } from '../i18n'
import { confirmDialog } from './Confirm'
import { useDoc } from './doc'
import { Favicon } from './Favicon'
import { useLang } from './lang'
import type { PanelProps } from './panels'
import { getUi, setUi } from './state'
import { Sym } from './Symbol'
import { undoToast } from './undo'
import './dialogs.css'

const w = words({
  title: 'Trash', note: 'Deleted items stay here for 30 days.', none: 'Nothing deleted in the last 30 days.', clear: 'Empty',
  restore: 'Restore', forget: 'Delete permanently', clearTitle: 'Empty the Trash?', clearText: '{n} items will be deleted permanently.',
  clearText1: '1 item will be deleted permanently.', links: '{n} links', links1: '1 link', restored: 'Restored {name}', justNow: 'just now', close: 'Close',
  left: '{n} days left', left1: '1 day left', leftToday: 'Goes today', goes: 'Deleted permanently on {day}',
}, {
  title: '휴지통', note: '삭제한 항목은 30일 동안 여기에 보관됩니다.', none: '최근 30일 동안 삭제한 항목이 없어요.', clear: '비우기',
  restore: '복원', forget: '완전히 삭제', clearTitle: '휴지통을 비울까요?', clearText: '항목 {n}개가 완전히 삭제됩니다.',
  clearText1: '항목 1개가 완전히 삭제됩니다.', links: '링크 {n}개', links1: '링크 1개', restored: '{name}을(를) 복원했습니다.', justNow: '방금 전', close: '닫기',
  left: '{n}일 남음', left1: '1일 남음', leftToday: '오늘 삭제', goes: '{day}에 완전히 삭제',
})

/** "3 minutes ago", "yesterday", in the page's language (1.x's timeAgo) */
export function timeAgo(at: number) {
  const rtf = new Intl.RelativeTimeFormat(currentLang(), { numeric: 'auto' })
  const s = (at - Date.now()) / 1000
  for (const [unit, size] of [['day', 86400], ['hour', 3600], ['minute', 60]] as const) if (Math.abs(s) >= size) return rtf.format(Math.round(s / size), unit)
  return w('justNow') // (not "this minute", as the browser's own words would have it)
}

const symbolOf = (e: TrashEntry) => {
  const n = e.node
  if (n.type === 'link') return <Favicon url={n.url} icon={n.icon} />
  return 'symbol' in n && n.symbol ? <Sym symbol={n.symbol as string} /> : null
}
const nameOf = (e: TrashEntry) => (e.node as { name?: string }).name || (e.node as { url?: string }).url || ''

/** How long it's kept still; three days or fewer, in the colour of a warning. Its tooltip: the day it goes */
function Left({ e }: { e: TrashEntry }) {
  const n = daysLeft(e)
  return (
    <span className={`trash-left${n <= 3 ? ' soon' : ''}`} title={w('goes', { day: new Intl.DateTimeFormat(currentLang(), { dateStyle: 'long' }).format(goes(e)) })}>
      {n === 0 ? w('leftToday') : n === 1 ? w('left1') : w('left', { n })}
    </span>
  )
}

function Row({ e, onRestore }: { e: TrashEntry; onRestore: (e: TrashEntry) => void }) {
  const where = e.trail.map((a) => a.name).join(' › ')
  const links = e.node.type === 'link' ? 0 : counts([e.node]).link
  const about = [where, links ? (links === 1 ? w('links1') : w('links', { n: links })) : ''].filter(Boolean).join(' · ')
  return (
    <motion.li layout="position" className="trash-row" data-id={e.id} data-node={e.node.id}
      initial={false} exit={{ height: 0, opacity: 0, paddingTop: 0, paddingBottom: 0 }} transition={transitions.fast}>
      <span className="trash-sym">{symbolOf(e)}</span>
      <span className="trash-text">
        <span className="trash-name" title={e.node.type === 'link' ? e.node.url : undefined}>{nameOf(e)}</span>
        <span className="trash-second">
          <span className="trash-where">{about}{about ? ' · ' : ''}<span className="trash-when">{timeAgo(e.deletedAt)}</span></span>
          <Left e={e} />
        </span>
      </span>
      <Left e={e} />
      <Button type="button" size="sm" variant="outline" className="trash-restore" onClick={() => onRestore(e)}>{w('restore')}</Button>
      <button type="button" className="icon-btn trash-forget" aria-label={w('forget')} title={w('forget')} onClick={() => void forget(e.id)}><Trash2 className="size-[15px]" /></button>
    </motion.li>
  )
}

export function TrashDialog({ open, onClose }: PanelProps) {
  const doc = useDoc()
  useLang()
  const list = listed(doc)
  const put = async (e: TrashEntry) => {
    const id = await restore(e.id)
    if (!id) return
    // (shown where it is now: its workspace and category open)
    const r = locate(store.current(), id)
    if (r) {
      const path = [...r.ancestors, r.node]
      const ws = path.find((n) => n.type === 'workspace'), cat = path.find((n) => n.type === 'category')
      if (ws) setUi({ workspace: ws.id, ...(cat ? { categories: { ...getUi().categories, [ws.id]: cat.id } } : {}) })
    }
    onClose()
    undoToast(w('restored', { name: nameOf(e) }))
  }
  const empty = async () => {
    const n = list.length
    if (!(await confirmDialog({ title: w('clearTitle'), text: n === 1 ? w('clearText1') : w('clearText', { n }), ok: w('clear'), danger: true }))) return
    await forget()
  }
  return (
    <Dialog open={open} onOpenChange={(v) => { if (!v) onClose() }}>
      <ScrollingDialogContent id="trash" className="tc-dialog sm:max-w-[520px]" showCloseButton={false}>
        <DialogHeader>
          <DialogTitle>{w('title')}</DialogTitle>
          <DialogDescription className="trash-note">{w('note')}</DialogDescription>
        </DialogHeader>
        <ul id="trash-list">
          <AnimatePresence initial={false}>{list.map((e) => <Row key={e.id} e={e} onRestore={(x) => void put(x)} />)}</AnimatePresence>
        </ul>
        <AnimatePresence initial={false}>
          {!list.length && <motion.p key="none" id="trash-none" className="trash-none muted" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>{w('none')}</motion.p>}
        </AnimatePresence>
        <DialogFooter className="trash-foot">
          <Button type="button" variant="outline" id="trash-clear" className={`trash-clear${list.length ? '' : ' gone'}`} disabled={!list.length} aria-hidden={!list.length} onClick={() => void empty()}>{w('clear')}</Button>
          <span className="menu-gap" />
          <Button type="button" id="trash-close" onClick={onClose}>{w('close')}</Button>
        </DialogFooter>
      </ScrollingDialogContent>
    </Dialog>
  )
}
