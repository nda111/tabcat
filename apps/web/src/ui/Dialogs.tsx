// The dashboard's dialogs, one open at a time (panels.ts)
import { AboutDialog } from './About'
import { AccountDialog } from './Account'
import { HelpDialog } from './Help'
import { closePanel, usePanel } from './panels'
import { SettingsDialog } from './Settings'
import { TrashDialog } from './Trash'
import { LeavingHost, MissedAsker, MissedDialog } from './Missed'
import { MailDialog, ShareDialogHost } from './SharingDialogs'

export function Dialogs() {
  const p = usePanel()
  const props = (name: string) => ({ open: p?.panel === name, onClose: closePanel, arg: p?.panel === name ? p.arg : undefined })
  return <>
    <SettingsDialog {...props('settings')} />
    <AboutDialog {...props('about')} />
    <HelpDialog {...props('help')} />
    <TrashDialog {...props('trash')} />
    <AccountDialog {...props('account')} />
    <MailDialog {...props('mail')} />
    <ShareDialogHost {...props('share')} />
    <MissedDialog {...props('missed')} />
    <MissedAsker />
    <LeavingHost />
  </>
}
