// The account's other browsers and the tabs each has open (data/devices.ts), at the end of the open tabs panel, as 1.x had them: a
// heading with the list button, then a part each, shut until opened (remembered here). A tab there, clicked, opens here (never taken
// from the other browser). A browser can be named (in place), hidden, or forgotten (its menu); the list (the heading's button) shows
// them all, each to show or hide and to put in order. Shown when connected; on a phone too (no extension: a tab opens as a new tab).
// `ThisDevice`: this browser's own name, as the others see it (named here too), for the panel's top.
import { useState } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { toast } from 'sonner'
import { AppWindow, ChevronDown, Copy, ExternalLink, EyeOff, List, Pencil, Trash2 } from 'lucide-react'
import { ActionMenu } from '@corecat/ui/components/action-menu'
import { Button } from '@corecat/ui/components/button'
import { Checkbox } from '@corecat/ui/components/checkbox'
import { Dialog, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@corecat/ui/components/dialog'
import { ScrollingDialogContent } from './scrolls'
import { EditableText } from '@corecat/ui/components/editable-text'
import { Grows } from '@corecat/ui/components/grows'
import { SortableList } from '@corecat/ui/components/sortable-list'
import { useBack } from '@corecat/ui/lib/back'
import { transitions } from '@corecat/ui/motion'
import { forget, ownName, rename, setHidden, setOrder, useDevices, type Device, type RemoteTab } from '../data/devices'
import { useConn } from '../data/hub'
import { currentLang, words } from '../i18n'
import { confirmDialog } from './Confirm'
import { Favicon, tipIcon } from './Favicon'
import { openLinks } from './open'
import { useNarrow } from './state'
import './devices.css'

const w = words({
  title: 'Other devices', list: 'Devices', device: 'Device', tabs: '{n} tabs', tab1: '1 tab', window: 'Window {n}', lastSeen: 'last seen {when}',
  rename: 'Rename', hide: 'Hide', forget: 'Remove from the list', open: 'Open', openWindow: 'Open in a new window', copy: 'Copy address', copied: 'Address copied',
  forgetTitle: 'Remove “{name}” from the list?', forgetText: 'It comes back, as a new device, if it’s connected again.', forgetOk: 'Remove', forgotten: '“{name}” removed',
  forgetFailed: 'Couldn’t remove it: the server can’t be reached', listTitle: 'Your devices', listText: 'Tick the ones to show in the open tabs panel; drag to put them in order.',
  close: 'Close', handle: 'Move {name}', shown: 'Show {name}', thisDevice: 'This device', none: 'No other devices yet',
}, {
  title: '다른 기기', list: '기기 목록', device: '기기', tabs: '탭 {n}개', tab1: '탭 1개', window: '창 {n}', lastSeen: '마지막 접속 {when}',
  rename: '이름 바꾸기', hide: '숨기기', forget: '목록에서 지우기', open: '열기', openWindow: '새 창에서 열기', copy: '주소 복사', copied: '주소를 복사했어요',
  forgetTitle: '“{name}”을(를) 목록에서 지울까요?', forgetText: '다시 연결하면 새 기기로 다시 나타나요.', forgetOk: '지우기', forgotten: '“{name}”을(를) 지웠어요',
  forgetFailed: '지우지 못했어요: 서버에 닿을 수 없어요', listTitle: '내 기기', listText: '열린 탭 패널에 보일 기기를 고르고, 끌어서 순서를 바꾸세요.',
  close: '닫기', handle: '{name} 옮기기', shown: '{name} 보이기', thisDevice: '이 기기', none: '아직 다른 기기가 없어요',
})

const QUIET = 86400_000 // (unheard from for a day: dimmed, "last seen")
const quiet = (d: Device) => Date.now() - d.at * 1000 > QUIET
function ago(at: number) {
  const s = Math.round((at * 1000 - Date.now()) / 1000), f = new Intl.RelativeTimeFormat(currentLang(), { numeric: 'auto' })
  const a = Math.abs(s)
  return a < 60 ? f.format(0, 'second') : a < 3600 ? f.format(Math.round(s / 60), 'minute') : a < 86400 ? f.format(Math.round(s / 3600), 'hour') : f.format(Math.round(s / 86400), 'day')
}
const nameOf = (d: Device) => d.name || w('device')
const tabCount = (d: Device) => { const n = d.windows.reduce((a, x) => a + x.tabs.length, 0); return n === 1 ? w('tab1') : w('tabs', { n }) }
const seen = (d: Device) => (quiet(d) ? w('lastSeen', { when: ago(d.at) }) : ago(d.at))

const OPEN = 'tabcat:devOpen' // (which parts are open, on this device)
const readOpen = (): string[] => { try { return JSON.parse(localStorage.getItem(OPEN) || '[]') } catch { return [] } }

async function forgetOne(d: Device) {
  const name = nameOf(d)
  if (!(await confirmDialog({ title: w('forgetTitle', { name }), text: w('forgetText'), ok: w('forgetOk'), danger: true }))) return
  toast((await forget(d)) ? w('forgotten', { name }) : w('forgetFailed'))
}

function TabRow({ tab }: { tab: RemoteTab }) {
  const open = (newWindow = false) => openLinks([tab.url], { active: true, newWindow })
  return (
    <ActionMenu groups={[[
      { label: w('open'), icon: ExternalLink, shortcut: 'O', key: { key: 'o' }, run: () => open() },
      { label: w('openWindow'), icon: AppWindow, shortcut: 'W', key: { key: 'w' }, run: () => open(true) },
    ], [{ label: w('copy'), icon: Copy, shortcut: 'C', key: { key: 'c' }, run: () => void navigator.clipboard.writeText(tab.url).then(() => toast(w('copied'))) }]]}>
      <motion.div className="rtab" data-url={tab.url} title={[tab.title || tab.url, tab.url].join('\n')} data-tip-icon={tipIcon(tab.url, tab.icon)} data-tip-at="side" onClick={() => open()} layout="position" transition={transitions.move}>
        <Favicon url={tab.url} icon={tab.icon} />
        <span className="name">{tab.title || tab.url}</span>
      </motion.div>
    </ActionMenu>
  )
}

function DevicePart({ d, open, onToggle }: { d: Device; open: boolean; onToggle: () => void }) {
  const [naming, setNaming] = useState(false)
  useBack(useNarrow(), naming, () => setNaming(false))
  return (
    <motion.div className={`dev${open ? '' : ' collapsed'}${quiet(d) ? ' quiet' : ''}`} data-device={d.device}
      initial={{ height: 0, opacity: 0 }} animate={{ height: 'auto', opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={transitions.panel} layout="position">
      <ActionMenu groups={[[
        { label: w('rename'), icon: Pencil, shortcut: 'R', key: { key: 'r' }, focuses: true, run: () => setNaming(true) },
        { label: w('hide'), icon: EyeOff, shortcut: 'H', key: { key: 'h' }, run: () => void setHidden(d, true) },
      ], [{ label: w('forget'), icon: Trash2, destructive: true, shortcut: 'D', key: { key: 'd' }, focuses: true, run: () => void forgetOne(d) }]]}>
        <div className="dev-head" role="button" tabIndex={0} aria-expanded={open}
          onClick={(e) => { if (!(e.target as HTMLElement).closest('input')) onToggle() }}
          onKeyDown={(e) => { if ((e.key === 'Enter' || e.key === ' ') && !(e.target as HTMLElement).closest('input')) { e.preventDefault(); onToggle() } }}>
          <span className="win-twisty" aria-hidden><ChevronDown className="size-3.5" /></span>
          <span className="grow">
            {naming
              ? <EditableText className="dev-rename" value={d.name} label={w('rename')} autoFocus onDone={() => setNaming(false)} onCommit={(v) => void rename(d.device, v)} />
              : <span className="dev-name" onDoubleClick={(e) => { e.stopPropagation(); setNaming(true) }}>{nameOf(d)}</span>}
            <span className="dev-meta">{tabCount(d)} · {seen(d)}</span>
          </span>
        </div>
      </ActionMenu>
      <Grows when={open}>
        <div className="dev-wins">
          {d.windows.map((win, i) => (
            <div className="rwin" key={i}>
              {d.windows.length > 1 && <div className="rwin-head">{w('window', { n: i + 1 })}</div>}
              {win.tabs.map((t, j) => <TabRow key={`${t.url}|${j}`} tab={t} />)}
            </div>
          ))}
        </div>
      </Grows>
    </motion.div>
  )
}

/** The list of the account's browsers, in a dialog: each shown or hidden, put in order, or removed */
function DeviceList({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { devices } = useDevices()
  return (
    <Dialog open={open} onOpenChange={(on) => { if (!on) onClose() }}>
      <ScrollingDialogContent id="devices" className="sm:max-w-md">
        <DialogHeader><DialogTitle>{w('listTitle')}</DialogTitle><DialogDescription>{w('listText')}</DialogDescription></DialogHeader>
        {devices.length ? (
          <SortableList items={devices.map((d) => ({ ...d, id: d.device }))} handleLabel={(d) => w('handle', { name: nameOf(d) })} className="dev-list max-h-[50vh]"
            onChange={(items) => void setOrder(items.map((d) => d.device))}>
            {(d) => (
              <div className={`dev-row${d.hidden ? ' off' : ''}${quiet(d) ? ' quiet' : ''}`} data-device={d.device}>
                <span className="grow"><span className="dev-name">{nameOf(d)}</span><span className="dev-meta">{seen(d)}</span></span>
                <button type="button" className="icon-btn dev-remove" title={w('forget')} aria-label={w('forget')} onClick={() => void forgetOne(d)}><Trash2 className="size-3.5" /></button>
                <Checkbox checked={!d.hidden} aria-label={w('shown', { name: nameOf(d) })} onCheckedChange={(on) => void setHidden(d, on !== true)} />
              </div>
            )}
          </SortableList>
        ) : <p className="text-sm text-muted-foreground">{w('none')}</p>}
        <DialogFooter><Button onClick={onClose}>{w('close')}</Button></DialogFooter>
      </ScrollingDialogContent>
    </Dialog>
  )
}

/** The account's other browsers' tabs (nothing while not connected, or there are none) */
export function DeviceTabs() {
  const c = useConn()
  const { devices } = useDevices()
  const [open, setOpenList] = useState<string[]>(readOpen)
  const [listing, setListing] = useState(false)
  const shown = c.hub.server ? devices.filter((d) => !d.hidden) : []
  const toggle = (id: string) => {
    const next = open.includes(id) ? open.filter((x) => x !== id) : [...open, id]
    setOpenList(next)
    localStorage.setItem(OPEN, JSON.stringify(next))
  }
  return (
    <div className="devs" id="devices-part">
      <AnimatePresence initial={false}>
        {c.hub.server && devices.length > 0 && (
          <motion.div key="title" className="devs-title" initial={{ height: 0, opacity: 0 }} animate={{ height: 'auto', opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={transitions.panel}>
            <span className="grow">{w('title')}</span>
            <button type="button" className="icon-btn devs-list-btn" title={w('list')} aria-label={w('list')} onClick={() => setListing(true)}><List className="size-[15px]" /></button>
          </motion.div>
        )}
        {shown.map((d) => <DevicePart key={d.device} d={d} open={open.includes(d.device)} onToggle={() => toggle(d.device)} />)}
      </AnimatePresence>
      <DeviceList open={listing} onClose={() => setListing(false)} />
    </div>
  )
}

/** This browser's own name, as the account's other browsers see it; named here (shown when connected) */
export function ThisDevice() {
  const c = useConn()
  const { self, me } = useDevices()
  const [naming, setNaming] = useState(false)
  useBack(useNarrow(), naming, () => setNaming(false))
  if (!c.hub.server) return null
  const name = self?.name || ownName()
  return (
    <div className="devs-title self-title" title={w('thisDevice')}>
      {naming
        ? <EditableText className="dev-rename" value={self?.name ?? ''} label={w('rename')} autoFocus onDone={() => setNaming(false)} onCommit={(v) => void rename(me, v)} />
        : <span className="self-name grow" onDoubleClick={() => self && setNaming(true)}>{name}</span>}
      {self && !naming && <button type="button" className="icon-btn self-edit" title={w('rename')} aria-label={w('rename')} onClick={() => setNaming(true)}><Pencil className="size-3.5" /></button>}
    </div>
  )
}
