// Shared workspaces and the mailbox on tabcat's screen, where 1.x had them: the sidebar's Mailbox button (between Install and Recently
// deleted, once connected) and the workspaces shared with this account apart, below a line; the board's heading: who's in the workspace
// (the people button, its count) and what this account may do in it (a chip); a workspace's menu: Share…, and Leave for one shared with
// this account. The dialogs and the rest are corecat's (@corecat/ui/share), given tabcat's words, symbols and scrolling dialog here.
import type { ReactNode } from 'react'
import { Mail } from 'lucide-react'
import { toast } from 'sonner'
import { MailBadge, ShareUiProvider, useMailCount, useShareLive, type ShareUiConfig } from '@corecat/ui/share'
import { deleteShared, leave, live, onShareNotice, roleOf, shareWorkspace } from '../data/shares'
import { counts, type Workspace } from '../data/model'
import { currentLang, words } from '../i18n'
import { useConn } from '../data/hub'
import { current } from '../data/store'
import { confirmDialog } from './Confirm'
import { useLang } from './lang'
import { openPanel } from './panels'
import { Sym } from './Symbol'
import { findLetters } from './hangul'
import { ScrollingDialogContent } from './scrolls'

export const sw = words({
  mailbox: 'Mailbox', shared: 'Shared', sharedWithYou: 'Shared with you', share: 'Share…', leave: 'Leave',
  readOnly: 'Viewers can’t edit the workspace.', sharedDelete: 'A shared workspace is left, or deleted for everyone by its owner, from its menu.',
  refused: 'You can only view this workspace now: your changes to it were undone.',
  deleteTitle: 'Delete “{ws}” for everyone?', deleteText: 'It’s also gone for everyone you shared it with, and they’re told by mail. Your workspace moves to Recently deleted.',
  delOne: 'Delete “{name}”?', delLinks: 'Its {n} links go to Recently deleted.', delete: 'Delete',
  leaveTitle: 'Leave “{ws}”?', leaveText: 'You can’t open this workspace again until you’re invited again.', leaveOk: 'Leave',
  deleted: 'Deleted “{name}”', left: 'Left “{name}”', failed: 'Couldn’t reach the server. Please try again.',
}, {
  mailbox: '우편함', shared: '공유됨', sharedWithYou: '공유받은 워크스페이스', share: '공유…', leave: '나가기',
  readOnly: '열람자는 워크스페이스를 수정할 수 없어요.', sharedDelete: '공유한 워크스페이스는 메뉴에서 나가거나, 소유자가 모두에게서 삭제해요.',
  refused: '이제 이 워크스페이스는 보기만 할 수 있어요. 바꾼 것은 되돌렸어요.',
  deleteTitle: '“{ws}”을(를) 모두에게서 삭제할까요?', deleteText: '공유한 사람들에게서도 사라지고, 우편으로 알려요. 내 워크스페이스는 최근 삭제로 옮겨져요.',
  delOne: '“{name}”을(를) 삭제할까요?', delLinks: '링크 {n}개는 최근 삭제로 가요.', delete: '삭제',
  leaveTitle: '“{ws}” 공유에서 나갈까요?', leaveText: '다시 초대받기 전까지 이 워크스페이스에 접근할 수 없어요.', leaveOk: '나가기',
  deleted: '“{name}” 삭제함', left: '“{name}” 공유에서 나왔어요', failed: '서버와 연결하지 못했어요. 다시 시도해 주세요.',
})

onShareNotice((n) => { toast(n === 'read-only' ? sw('readOnly') : n === 'shared-delete' ? sw('sharedDelete') : sw('refused')) })

/** Connected to a server, as an account: the shares and the mailbox are there */
export function useSharing() {
  const c = useConn()
  return !!(c.hub.server && c.hub.user)
}

const config = (lang: 'en' | 'ko'): ShareUiConfig => ({
  live, lang,
  symbol: (s: string) => <Sym symbol={s} />,
  confirm: (o) => confirmDialog(o),
  find: (text, q) => findLetters(text, q),
  Content: ScrollingDialogContent, // (the dialogs scroll as tabcat's others do: give, no bar)
})
/** corecat's sharing dialogs and pieces, given tabcat's ways (its language, symbols, confirm dialog) */
export function SharingProvider({ children }: { children: ReactNode }) {
  useLang()
  return <ShareUiProvider config={config(currentLang())}>{children}</ShareUiProvider>
}

/** The sidebar's Mailbox button, with its badge (invites to answer, mail not read) */
export function MailButton() {
  const on = useSharing()
  const n = useMailCount()
  if (!on) return null
  return (
    <button id="btn-mail" type="button" className="side-btn" onClick={() => openPanel('mail')} title={sw('mailbox')}>
      <span className="sym mail-sym"><Mail /><MailBadge /></span>
      <span className="label" data-rail-label="">{sw('mailbox')}</span>
    </button>
  )
}

/** A workspace shared with this account by someone else (not its owner): listed apart */
export function received(w: Workspace) {
  return !!w.share && !!roleOf(w.share) && roleOf(w.share) !== 'owner'
}
/** Whose it is, for a workspace shared with this account (the sidebar's tooltip) */
export function useOwnerOf() {
  const s = useShareLive(live)
  return (w: Workspace) => {
    const o = w.share ? s.rows.find((r) => r.id === w.share)?.owner : null
    return o ? (o.name ? `${o.name}\t${o.username}` : o.username) : undefined // (the username beside the name, smaller: corecat Tooltips)
  }
}

/** The Share dialog for workspace `ws` */
export const openShare = (ws: Workspace) => openPanel('share', ws.id)
export { shareWorkspace }

/**
 * A shared workspace's way out (1.x endShare): its owner deletes it for everyone (asked; theirs to Recently deleted), anyone else leaves
 * it (asked). Not shared with anyone: false (deleted as any workspace is)
 */
export async function endShare(ws: Workspace): Promise<boolean> {
  if (!ws.share) return false
  const id = ws.share
  const role = roleOf(id)
  if (role === 'owner' || !role) {
    const row = live.rowOf(ws.id, id)
    const others = !!row && (row.members > 1 || row.invited > 0)
    const n = counts([ws]).link
    const yes = others
      ? await confirmDialog({ title: sw('deleteTitle', { ws: ws.name }), text: sw('deleteText'), ok: sw('delete'), danger: true })
      : await confirmDialog({ title: sw('delOne', { name: ws.name }), text: n ? sw('delLinks', { n }) : '', ok: sw('delete'), danger: true })
    if (!yes) return true
    try { await deleteShared(id); toast(sw('deleted', { name: ws.name })) } catch { toast(sw('failed')) }
    return true
  }
  if (!(await confirmDialog({ title: sw('leaveTitle', { ws: ws.name }), text: sw('leaveText'), ok: sw('leaveOk'), danger: true }))) return true
  try { await leave(id); toast(sw('left', { name: ws.name })) } catch { toast(sw('failed')) }
  return true
}
/** Leaving, from the Share dialog (asked first) */
export async function leaveFromDialog(id: string) {
  const w = current().workspaces.find((x) => x.share === id)
  if (w) await endShare(w)
}
export { live }
