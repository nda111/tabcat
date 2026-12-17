// What's in this browser and never reached the server (data/missed.ts): the list it's offered in, the person picking what to send; asked
// by itself once the account's data is in step, if there's something not said no to yet (closed without an answer: at a later opening);
// always in Settings > Data while there is any. And the question before disconnecting or switching account with such things here.
import { useEffect, useMemo, useState, useSyncExternalStore } from 'react'
import { toast } from 'sonner'
import { CloudOff, Download } from 'lucide-react'
import { Button } from '@corecat/ui/components/button'
import { Checkbox } from '@corecat/ui/components/checkbox'
import { Dialog, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@corecat/ui/components/dialog'
import { useShareLive } from '@corecat/ui/share'
import * as store from '../data/store'
import { useConn } from '../data/hub'
import { dataFile, dataFileName, download } from '../data/io'
import { ask, asWorkspaces, letGo, listed, notNow, onMissed, placeOf, record, rows, sendThese, type Missed, type Server } from '../data/missed'
import { live } from '../data/shares'
import { isLeader } from '../data/sync'
import { words } from '../i18n'
import { useDoc } from './doc'
import { Favicon } from './Favicon'
import { useLang } from './lang'
import { openPanel, usePanel, type PanelProps } from './panels'
import { ScrollingDialogContent } from './scrolls'
import { Sym } from './Symbol'
import { useTour } from './Tour'
import './missed.css'

const w = words({
  title: '{n} links in this browser aren’t on your server', title1: '1 link in this browser isn’t on your server',
  titleMany: '{n} things in this browser aren’t on your server', titleMany1: '1 thing in this browser isn’t on your server',
  why: 'Other browsers don’t have them.', why1: 'Other browsers don’t have it.', unsure: 'Some of these may be links you deleted in another browser. Pick the ones you want to keep.',
  all: 'All of them', picked: '{n} picked', goes: 'Its place is gone; it goes to {place}', nowhere: 'Its place is gone, and there’s no other for it',
  shared: 'In the shared workspace “{name}”', seen: 'Everyone in it will see what you send ({n} people).', seenAll: 'Everyone in it will see what you send.',
  send: 'Send', notNow: 'Not now', away: 'The server can’t be reached now: they can be sent once it can.',
  sent: 'Sent {n} links', sent1: 'Sent 1 link', sentMany: 'Sent {n}', inSettings: 'They’re in Settings > Data if you want to send them later.', rest: 'The rest are in Settings > Data.', untitled: 'Untitled',
  row: 'Not on your server ({n})',
  beforeDisconnect: 'Disconnect without these?', beforeSwitch: 'Switch account without these?',
  losing1: '1 thing in this browser isn’t on your server. Once disconnected, it’s gone.', losing: '{n} things in this browser aren’t on your server. Once disconnected, they’re gone.',
  leaving1: '1 thing in this browser isn’t on your server. The other account won’t have it; it stays here for this one.', leaving: '{n} things in this browser aren’t on your server. The other account won’t have them; they stay here for this one.',
  every: 'Every CSW Studio app in this browser lets go of the server.', exportFile: 'Export to a file', goOn: 'Go on without them', goOn1: 'Go on without it', cancel: 'Cancel', exported: 'Exported: import it in Settings > Data',
}, {
  title: '이 브라우저에 서버로 가지 않은 링크가 {n}개 있습니다', title1: '이 브라우저에 서버로 가지 않은 링크가 1개 있습니다',
  titleMany: '이 브라우저에 서버로 가지 않은 항목이 {n}개 있습니다', titleMany1: '이 브라우저에 서버로 가지 않은 항목이 1개 있습니다',
  why: '다른 브라우저에서는 보이지 않습니다.', why1: '다른 브라우저에서는 보이지 않습니다.', unsure: '다른 브라우저에서 지운 링크가 섞여 있을 수 있습니다. 남길 것만 골라 주세요.',
  all: '모두', picked: '{n}개 고름', goes: '있던 자리가 없어져 {place}(으)로 갑니다', nowhere: '있던 자리가 없어졌고, 넣을 곳이 없습니다',
  shared: '공유 워크스페이스 “{name}”', seen: '보내면 이 워크스페이스를 함께 쓰는 모두({n}명)에게 보입니다.', seenAll: '보내면 이 워크스페이스를 함께 쓰는 모두에게 보입니다.',
  send: '보내기', notNow: '나중에', away: '지금은 서버에 연결할 수 없습니다. 연결되면 보낼 수 있습니다.',
  sent: '링크 {n}개를 보냈습니다', sent1: '링크 1개를 보냈습니다', sentMany: '{n}개를 보냈습니다', inSettings: '나중에 보내려면 설정 > 데이터에서 찾을 수 있습니다.', rest: '나머지는 설정 > 데이터에서 찾을 수 있습니다.', untitled: '제목 없음',
  row: '서버로 가지 않은 항목 ({n})',
  beforeDisconnect: '이대로 연결을 끊을까요?', beforeSwitch: '이대로 계정을 바꿀까요?',
  losing1: '이 브라우저에 서버로 가지 않은 항목이 1개 있습니다. 연결을 끊으면 사라집니다.', losing: '이 브라우저에 서버로 가지 않은 항목이 {n}개 있습니다. 연결을 끊으면 사라집니다.',
  leaving1: '이 브라우저에 서버로 가지 않은 항목이 1개 있습니다. 다른 계정에서는 보이지 않고, 이 계정의 것으로 여기에 남습니다.', leaving: '이 브라우저에 서버로 가지 않은 항목이 {n}개 있습니다. 다른 계정에서는 보이지 않고, 이 계정의 것으로 여기에 남습니다.',
  every: '이 브라우저의 모든 CSW Studio 앱이 서버와 연결을 끊습니다.', exportFile: '파일로 내보내기', goOn: '그대로 진행', goOn1: '그대로 진행', cancel: '취소', exported: '내보냈습니다. 설정 > 데이터에서 가져올 수 있습니다',
})

/** What there is now, as the board changes */
function useMissed(): Missed[] {
  const r = useSyncExternalStore(onMissed, record), d = useDoc()
  return useMemo(() => listed(r, d), [r, d])
}
const onlyLinks = (l: Missed[]) => l.every((x) => x.node.type === 'link')
const nameOf = (x: Missed): string => x.node.name || (x.node.type === 'link' ? x.node.url : '') || w('untitled')
const pathOf = (p: { name: string }[]) => p.map((t) => t.name || w('untitled')).join(' › ')

function Row({ x, on, set, server, all }: { x: Missed; on: boolean; set: (on: boolean) => void; server: Server | null; all: Missed[] }) {
  const to = placeOf(x, store.current(), server, all)
  const sym = x.node.type === 'link' ? <Favicon url={x.node.url} icon={x.node.icon} /> : 'symbol' in x.node && x.node.symbol ? <Sym symbol={x.node.symbol as string} /> : null
  return (
    <li className="missed-row" data-id={x.id}>
      <label>
        <Checkbox checked={on && !!to} disabled={!to} onCheckedChange={(v) => set(v === true)} />
        <span className="trash-sym">{sym}</span>
        <span className="trash-text">
          <span className="trash-name" title={x.node.type === 'link' ? x.node.url : undefined}>{nameOf(x)}</span>
          <span className="trash-where">{pathOf(x.trail)}</span>
          {(!to || to.moved) && <span className="trash-where missed-goes">{to ? w('goes', { place: pathOf(to.path) }) : w('nowhere')}</span>}
        </span>
      </label>
    </li>
  )
}

export function MissedDialog({ open, onClose, arg }: PanelProps) {
  useLang()
  const now = useMissed(), conn = useConn()
  // (the list as it was opened, while it closes: sent, they go from it)
  const [items, setItems] = useState<Missed[]>([]), [picked, setPicked] = useState<ReadonlySet<string>>(new Set())
  const [server, setServer] = useState<Server | null>(null), [busy, setBusy] = useState(false)
  useShareLive(live)
  useEffect(() => {
    if (!open) return
    const shown = arg === 'asked' ? now.filter((x) => !x.later || now.some((y) => !y.later && y.trail.some((t) => t.id === x.id))) : now
    setItems(shown)
    setPicked(new Set(rows(shown).filter((x) => x.sure && !x.scope && !x.later).map((x) => x.id)))
    setServer(null)
    let on = true
    void ask().then((s) => { if (on) setServer(s) }, () => {})
    return () => { on = false }
  }, [open])
  // (one the server has after all, or deleted here meanwhile: off the list)
  const still = new Set(now.map((x) => x.id))
  const list = busy ? items : items.filter((x) => still.has(x.id)), shown = rows(list)
  useEffect(() => { if (open && items.length && !shown.length && !busy) onClose() }, [open, shown.length])
  const links = onlyLinks(shown), n = shown.length
  const scopes = [...new Set(shown.map((x) => x.scope))].sort((a, b) => (a ? 1 : 0) - (b ? 1 : 0))
  const on = shown.filter((x) => picked.has(x.id) && placeOf(x, store.current(), server, list))
  const set = (ids: string[], yes: boolean) => setPicked((was) => { const s = new Set(was); for (const i of ids) if (yes) s.add(i); else s.delete(i); return s })
  const send = async () => {
    if (!server) return
    setBusy(true)
    try {
      const k = await sendThese(new Set(on.map((x) => x.id)), list, server)
      onClose()
      toast(onlyLinks(on) ? (k === 1 ? w('sent1') : w('sent', { n: k })) : w('sentMany', { n: k }), shown.length > k ? { description: w('rest') } : undefined)
    } finally { setBusy(false) }
  }
  const later = () => { void notNow(list); onClose(); toast(w('inSettings')) }
  const away = !server && (conn.sync === 'offline' || conn.sync === 'off' || !!conn.hub.problem)
  return (
    <Dialog open={open} onOpenChange={(v) => { if (!v) onClose() }}>
      <ScrollingDialogContent id="missed" className="tc-dialog sm:max-w-[520px]" showCloseButton={false}>
        <DialogHeader>
          <DialogTitle className="missed-title">{n === 1 ? w(links ? 'title1' : 'titleMany1') : w(links ? 'title' : 'titleMany', { n })}</DialogTitle>
          <DialogDescription className="missed-why">{n === 1 ? w('why1') : w('why')}</DialogDescription>
        </DialogHeader>
        {shown.some((x) => !x.sure) && <p className="missed-unsure">{w('unsure')}</p>}
        {scopes.map((scope) => {
          const mine = shown.filter((x) => x.scope === scope), got = mine.filter((x) => picked.has(x.id)).length
          const row = scope ? live.get().rows.find((r) => r.id === scope) : null
          const name = scope ? store.current().workspaces.find((x) => x.share === scope)?.name ?? row?.name ?? '' : ''
          return (
            <section key={scope ?? ''} className="missed-part" data-share={scope ?? undefined}>
              {scope && <h3>{w('shared', { name })}</h3>}
              {scope && <p className="missed-why">{row?.members ? w('seen', { n: row.members }) : w('seenAll')}</p>}
              {mine.length > 1 && <label className="missed-all">
                <Checkbox checked={got === mine.length ? true : got ? 'indeterminate' : false} onCheckedChange={() => set(mine.map((x) => x.id), got < mine.length)} />
                <span>{w('all')}</span><span className="missed-n">{w('picked', { n: got })}</span>
              </label>}
              <ul className="missed-list">{mine.map((x) => <Row key={x.id} x={x} on={picked.has(x.id)} set={(v) => set([x.id], v)} server={server} all={list} />)}</ul>
            </section>
          )
        })}
        {away && <p className="missed-why" role="status">{w('away')}</p>}
        <DialogFooter>
          <Button type="button" variant="outline" id="missed-later" onClick={later}>{w('notNow')}</Button>
          <Button type="button" id="missed-send" disabled={!server || !on.length || busy} onClick={() => void send()}>{w('send')}</Button>
        </DialogFooter>
      </ScrollingDialogContent>
    </Dialog>
  )
}

/** Asked by itself, once in this page: the account's data in step, nothing else open or asked, something not said no to */
export function MissedAsker() {
  const now = useMissed(), conn = useConn(), panel = usePanel(), tour = useTour()
  const [asked, setAsked] = useState(false)
  const some = now.some((x) => !x.later)
  useEffect(() => {
    if (asked || !some || panel || tour || conn.sync !== 'synced' || !isLeader()) return
    const t = setTimeout(() => {
      if (document.querySelector('[data-slot=dialog-content], [role=alertdialog], [role=menu]')) return
      setAsked(true)
      openPanel('missed', 'asked')
    }, 1200)
    return () => clearTimeout(t)
  }, [asked, some, panel, tour, conn.sync])
  return null
}

/** Settings > Data: the list, while there's anything in it */
export function MissedRow() {
  useLang()
  const n = rows(useMissed()).length
  if (!n) return null
  return <div className="data-row one"><Button type="button" variant="outline" id="btn-missed" onClick={() => openPanel('missed')}><CloudOff />{w('row', { n })}</Button></div>
}

// ---------- before the account goes ----------
type Ask = { how: 'disconnect' | 'switch'; items: Missed[]; done: (yes: boolean) => void }
let asking: Ask | null = null
const listeners = new Set<() => void>()
const tell = () => { for (const l of listeners) l() }
/** Whether there's something here that would be let go of */
export const anyMissed = () => listed(record(), store.current()).length > 0
/** Asked, if there is: false, the account stays. (Disconnecting without them: they're let go of with the rest) */
export function askBeforeLeaving(how: Ask['how']): Promise<boolean> {
  const items = listed(record(), store.current())
  if (!items.length) return Promise.resolve(true)
  return new Promise<boolean>((done) => requestAnimationFrame(() => { asking?.done(false); asking = { how, items, done }; tell() }))
    .then(async (yes) => { if (yes && how === 'disconnect') await letGo(true); return yes })
}
export function LeavingHost() {
  useLang()
  const a = useSyncExternalStore((fn) => { listeners.add(fn); return () => { listeners.delete(fn) } }, () => asking)
  const [was, setWas] = useState<Ask | null>(null)
  useEffect(() => { if (a) setWas(a) }, [a])
  const q = a ?? was
  if (!q) return null
  const n = rows(q.items).length, one = n === 1
  const close = (yes: boolean) => { if (!a) return; asking = null; tell(); a.done(yes) }
  const exportThem = () => { const list = asWorkspaces(q.items, store.current()); download(dataFileName(list), dataFile(list)); toast(w('exported')) }
  return (
    <Dialog open={!!a} onOpenChange={(v) => { if (!v) close(false) }}>
      <ScrollingDialogContent id="leaving" className="sm:max-w-md" showCloseButton={false} onOpenAutoFocus={(e) => { e.preventDefault(); document.getElementById('leaving-cancel')?.focus() }}>
        <DialogHeader>
          <DialogTitle>{w(q.how === 'switch' ? 'beforeSwitch' : 'beforeDisconnect')}</DialogTitle>
          <DialogDescription className="missed-why">{w(q.how === 'switch' ? (one ? 'leaving1' : 'leaving') : (one ? 'losing1' : 'losing'), { n })}{q.how === 'disconnect' ? ` ${w('every')}` : ''}</DialogDescription>
        </DialogHeader>
        <Button type="button" variant="outline" id="leaving-export" className="self-start" onClick={exportThem}><Download />{w('exportFile')}</Button>
        <DialogFooter>
          <Button type="button" variant="outline" id="leaving-cancel" onClick={() => close(false)}>{w('cancel')}</Button>
          <Button type="button" variant={q.how === 'disconnect' ? 'destructive' : 'default'} id="leaving-go" onClick={() => close(true)}>{w(one ? 'goOn1' : 'goOn')}</Button>
        </DialogFooter>
      </ScrollingDialogContent>
    </Dialog>
  )
}
