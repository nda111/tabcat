// The mailbox and the Share dialog as two of the dashboard's dialogs (panels.ts): corecat's (@corecat/ui/share), given the workspace
import { MailboxDialog, ShareDialog } from '@corecat/ui/share'
import { useRef } from 'react'
import { useDoc } from './doc'
import type { PanelProps } from './panels'
import { leaveFromDialog, shareWorkspace } from './Sharing'

export function MailDialog({ open, onClose }: PanelProps) {
  return <MailboxDialog open={open} onClose={onClose} />
}

export function ShareDialogHost({ open, onClose, arg }: PanelProps) {
  const doc = useDoc()
  const now = typeof arg === 'string' ? doc.workspaces.find((w) => w.id === arg) : undefined
  // (closing, it's given no workspace: the one it showed stays in it as it goes, not an empty one)
  const last = useRef(now)
  if (now) last.current = now
  const ws = open ? now : last.current
  return (
    <ShareDialog open={open && !!now} onClose={onClose}
      root={ws ? { id: ws.id, name: ws.name, symbol: ws.symbol, share: ws.share } : { id: '', name: '', symbol: '' }}
      onShare={shareWorkspace}
      onLeave={async (id) => { onClose(); await leaveFromDialog(id) }} />
  )
}
