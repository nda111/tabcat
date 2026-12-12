// The account: the sidebar's button (between About and Settings, as in 1.x; shown once the hub is there: the account's name when
// connected, "Account" when not) and its dialog: who, which server, how the sync is going, why the server can't be reached (and how to
// allow it), connecting, and the hub's own page for disconnecting or another account (one connection for every CSW Studio app, so it's
// done there). The first-connect question (FirstConnect.tsx) is shown from here too, as this dialog is always on the page.
import { useEffect, useState } from 'react'
import { AlertTriangle, Check, CloudOff, LogOut, Server, Shield, User, UserRoundCog } from 'lucide-react'
import { hub } from '@corecat/client'
import { Avatar as Circle } from '@corecat/ui/components/avatar'
import { Button } from '@corecat/ui/components/button'
import { CrossFade } from '@corecat/ui/components/cross-fade'
import { Dialog, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@corecat/ui/components/dialog'
import { ScrollingDialogContent } from './scrolls'
import { Spinner } from '@corecat/ui/components/spinner'
import { CONNECTING, connect, hubName, manageUrl, photo, useConn, type Me } from '../data/hub'
import { askAgain } from '../data/sync'
import { confirmDialog } from './Confirm'
import { words } from '../i18n'
import { FirstConnectHost, KeptData } from './FirstConnect'
import { closePanel, openPanel, type PanelProps } from './panels'
import './account.css'

const w = words({
  account: 'Account', close: 'Close', connect: 'Connect to a server',
  intro: 'tabcat keeps your data in this browser. Connect it to your CSW Studio server to have the same data in all your browsers, and to see the tabs they have open.',
  noHub: 'The connection service ({hub}) can’t be reached now: tabcat works in this browser alone until it can.',
  server: 'Server', yourAccount: 'Your account', admin: 'Server admin', switchAccount: 'Switch account', disconnect: 'Disconnect', disconnectTitle: 'Disconnect from {server}?',
  disconnectText: 'Every CSW Studio app in this browser lets go of the server. Your data stays on the server, and here.',
  off: 'Not syncing', synced: 'Synced', sending: 'Syncing…', offline: 'Offline: changes made here wait, and go once the server can be reached',
  waiting: 'This browser’s data isn’t with your account’s yet', choose: 'Choose now',
  localNetwork: 'Chrome needs your permission for this page to reach your server, which is on your local network (or tailnet). Click the icon at the left of the address bar, turn on “Local network access”, then reload the page.',
  unreachable: 'Your server can’t be reached now. Changes made here wait, and go once it’s back.',
  problem: 'Your server can’t be asked now ({why}).',
}, {
  account: '계정', close: '닫기', connect: '서버에 연결',
  intro: 'tabcat은 데이터를 이 브라우저에 보관해요. CSW Studio 서버에 연결하면 모든 브라우저에서 같은 데이터를 쓰고, 다른 브라우저에 열린 탭도 볼 수 있어요.',
  noHub: '연결 서비스({hub})에 지금 닿을 수 없어요. 닿을 때까지 tabcat은 이 브라우저에서만 동작해요.',
  server: '서버', yourAccount: '내 계정', admin: '서버 관리', switchAccount: '계정 바꾸기', disconnect: '연결 끊기', disconnectTitle: '{server}와 연결을 끊을까요?',
  disconnectText: '이 브라우저의 모든 CSW Studio 앱이 서버와 연결을 끊어요. 데이터는 서버에도, 여기에도 남아 있어요.',
  off: '동기화 안 함', synced: '동기화됨', sending: '동기화 중…', offline: '오프라인: 여기서 바꾼 것은 기다렸다가 서버에 닿으면 보내요',
  waiting: '이 브라우저의 데이터를 아직 계정과 맞추지 않았어요', choose: '지금 정하기',
  localNetwork: '이 페이지가 로컬 네트워크(또는 tailnet)에 있는 서버에 닿으려면 크롬의 허락이 필요해요. 주소창 왼쪽의 아이콘을 눌러 “로컬 네트워크 접근”을 켠 뒤 페이지를 새로 고쳐 주세요.',
  unreachable: '지금 서버에 닿을 수 없어요. 여기서 바꾼 것은 기다렸다가 서버가 돌아오면 보내요.',
  problem: '지금 서버에 물을 수 없어요({why}).',
})

const hostOf = (server: string | null) => { try { return new URL(server ?? '').host } catch { return server ?? '' } }
const nameOf = (me: Me | null, user: { name: string; username: string } | null) => me?.name || me?.username || user?.name || user?.username || ''

/** The account's photo, else the first letter of its name in the account's colour, soft (corecat's Avatar) */
function Avatar({ me, name, size, className = '' }: { me: Me | null; name: string; size: number; className?: string }) {
  const [src, setSrc] = useState<string | null>(null)
  useEffect(() => { let on = true; void photo(me).then((s) => on && setSrc(s)); return () => { on = false } }, [me?.avatar])
  return <Circle name={name} color={me?.color} src={src} size={size} className={`account-avatar ${className}`} />
}

// Switching account and disconnecting are the hub's (for every app at once). A hub from before it could do them doesn't answer them:
// then its own page, as before.
async function switchAccount() {
  // (off to the server's page asking which account: the page come back to waits for the data)
  sessionStorage.setItem(CONNECTING, '1')
  try { await hub.switchAccount() } catch { sessionStorage.removeItem(CONNECTING); window.open(manageUrl(), '_blank', 'noopener') }
}
async function disconnect(server: string | null) {
  if (!await confirmDialog({ title: w('disconnectTitle', { server: hostOf(server) }), text: w('disconnectText'), ok: w('disconnect'), danger: true })) return
  try { await hub.disconnect() } catch { window.open(manageUrl(), '_blank', 'noopener') }
}

function SyncLine() {
  const c = useConn()
  const s = c.sync
  const icon = s === 'synced' ? <Check /> : s === 'sending' ? <Spinner className="size-4" /> : s === 'offline' ? <CloudOff /> : s === 'waiting' ? <AlertTriangle /> : <CloudOff />
  return (
    <div className="account-sync" id="sync-status" data-status={s}>
      <span className="account-sync-icon">{icon}</span>
      <CrossFade of={s} className="grow relative">{w(s)}</CrossFade>
      {s === 'waiting' && <Button size="sm" variant="outline" id="sync-choose" onClick={() => { closePanel(); askAgain() }}>{w('choose')}</Button>}
    </div>
  )
}

function Problem() {
  const { hub } = useConn()
  if (!hub.server || !hub.problem) return null
  const text = hub.problem === 'local-network' ? w('localNetwork') : hub.problem === 'unreachable' || hub.problem === 'timeout' ? w('unreachable') : w('problem', { why: hub.problem })
  return <p className="account-problem" role="alert" data-reason={hub.problem}><AlertTriangle className="size-4" />{text}</p>
}

function AccountBody() {
  const c = useConn()
  if (!c.loaded) return <div className="grid place-items-center py-6"><Spinner /></div>
  if (!c.hub.hub) return <p className="account-text" id="account-nohub">{w('noHub', { hub: hubName() })}</p>
  if (!c.hub.server) return (
    <div className="flex flex-col gap-4">
      <p className="account-text">{w('intro')}</p>
      <Button id="account-connect" className="self-start" onClick={connect}><Server />{w('connect')}</Button>
      <KeptData />
    </div>
  )
  const name = nameOf(c.me, c.hub.user)
  const username = c.me?.username ?? c.hub.user?.username ?? ''
  const server = c.hub.server
  return (
    <div className="flex flex-col gap-3">
      <div className="account-card">
        <Avatar me={c.me} name={name} size={44} />
        <span className="account-who">
          <span className="account-name" id="account-name">{name}</span>
          {username !== name && <span className="account-role">{username}</span>}
        </span>
        {/* (the server's pages open in a new tab; this dialog goes behind them, at once: closeAtOnce) */}
        <span className="account-links">
          {c.me?.admin && <a className="icon-btn" href={`${server}/admin`} target="_blank" rel="noopener" onClick={closeAtOnce} title={w('admin')} aria-label={w('admin')}><Shield className="size-[18px]" /></a>}
          <a className="icon-btn" href={`${server}/account`} target="_blank" rel="noopener" onClick={closeAtOnce} title={w('yourAccount')} aria-label={w('yourAccount')}><User className="size-[18px]" /></a>
        </span>
      </div>
      <div className="account-server"><Server className="size-4" /><span className="label">{w('server')}</span><span className="grow" id="account-server">{hostOf(server)}</span></div>
      <SyncLine />
      <Problem />
      <KeptData />
      <div className="account-actions">
        <Button type="button" variant="outline" size="sm" id="account-switch" onClick={(e) => { closeAtOnce(e); void switchAccount() }}><UserRoundCog />{w('switchAccount')}</Button>
        <Button type="button" variant="ghost" size="sm" id="account-disconnect" className="text-destructive" onClick={() => void disconnect(server)}><LogOut />{w('disconnect')}</Button>
      </div>
    </div>
  )
}

/** Off to the server's page (in a new tab, or this one: switching account): this dialog gone at once, not closing as it does (a hidden
 *  tab holds its animation back, and it would play when the person comes back; back from switching (Esc there), the browser shows this
 *  page as it was left, and the dialog, grown as it went, shrank back before their eyes). No animation on it or its overlay: what draws them lets them go straight away */
function closeAtOnce(e: { currentTarget: Element }) {
  const box = e.currentTarget.closest<HTMLElement>('[role=dialog]')
  const shade = box?.previousElementSibling
  for (const el of [box, shade]) if (el instanceof HTMLElement) el.style.animation = 'none'
  closePanel()
}

export function AccountDialog({ open, onClose }: PanelProps) {
  return <>
    <Dialog open={open} onOpenChange={(on) => { if (!on) onClose() }}>
      <ScrollingDialogContent id="account" className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="account-title"><span className="logo" role="img" aria-label="tabcat" />{w('account')}</DialogTitle>
          <DialogDescription className="sr-only">{w('intro')}</DialogDescription>
        </DialogHeader>
        <AccountBody />
        <DialogFooter><Button onClick={onClose}>{w('close')}</Button></DialogFooter>
      </ScrollingDialogContent>
    </Dialog>
    <FirstConnectHost />
  </>
}

/** The sidebar's account button: the account's name and photo when connected ("Account" when not); shown once the hub is there */
export function AccountButton() {
  const c = useConn()
  if (!c.loaded || !c.hub.hub) return null
  const name = c.hub.server ? nameOf(c.me, c.hub.user) : ''
  const trouble = !!c.hub.server && (c.sync === 'offline' || c.sync === 'waiting' || !!c.hub.problem)
  return (
    <button id="btn-account" type="button" className="side-btn" data-tip-at="side" data-connected={c.hub.server ? '' : undefined} data-sync={c.sync}
      title={c.hub.server ? [name, c.me?.username !== name ? c.me?.username : ''].filter(Boolean).join('\n') : w('account')} onClick={() => openPanel('account')}>
      <span className="sym">{c.hub.server ? <Avatar me={c.me} name={name} size={18} className="side-photo" /> : <User />}{trouble && <span className="sync-dot" />}</span>
      <span className="label" data-rail-label="">{name || w('account')}</span>
    </button>
  )
}
