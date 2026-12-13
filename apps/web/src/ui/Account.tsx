// The account: corecat's (@corecat/ui/account, one for every CSW Studio app), with tabcat's words, logo and what it keeps aside. The
// sidebar's button (between About and Settings, as in 1.x; shown once the hub is there) and its dialog: who, which server, how the sync
// is going, why the server can't be reached, connecting, switching account and disconnecting (the hub's, for every app at once). The
// first-connect question (FirstConnect.tsx) is shown from here too, as this dialog is always on the page.
import { useLayoutEffect, type MouseEvent } from 'react'
import { AccountButton as CorecatButton, AccountDialog as CorecatDialog } from '@corecat/ui/account'
import { CONNECTING, connect, hubName, manageUrl, photo, useConn } from '../data/hub'
import { askAgain } from '../data/sync'
import { confirmDialog } from './Confirm'
import { currentLang, words } from '../i18n'
import { useLang } from './lang'
import { FirstConnectHost, KeptData } from './FirstConnect'
import { openPanel, type PanelProps } from './panels'
import './account.css'

const w = words({
  intro: 'tabcat keeps your data in this browser. Connect it to your CSW Studio server to have the same data in all your browsers, and to see the tabs they have open.',
}, {
  intro: 'tabcat은 데이터를 이 브라우저에 보관해요. CSW Studio 서버에 연결하면 모든 브라우저에서 같은 데이터를 쓰고, 다른 브라우저에 열린 탭도 볼 수 있어요.',
})

// (switching account goes to the server's page and back: the page come back to waits for the data, as after connecting. corecat's
// button takes no hook for it, so the press is caught on its way down to it)
const switching = (e: MouseEvent) => { if ((e.target as Element).closest?.('#account-switch')) sessionStorage.setItem(CONNECTING, '1') }

export function AccountDialog({ open, onClose }: PanelProps) {
  useLang()
  return <>
    <span style={{ display: 'contents' }} onClickCapture={switching}>
      <CorecatDialog open={open} onClose={onClose} conn={useConn()} lang={currentLang()} app="tabcat" intro={w('intro')}
        logo={<span className="logo account-logo" role="img" aria-label="tabcat" />} photo={photo} onConnect={connect}
        hubName={hubName()} manageUrl={manageUrl()} onAskAgain={askAgain} sync
        confirm={(o) => confirmDialog({ title: o.title, text: o.text, ok: o.ok, danger: o.danger })}>
        <KeptData />
      </CorecatDialog>
    </span>
    <FirstConnectHost />
  </>
}

/** The sidebar's account button: the account's name and photo when connected ("Account" when not); shown once the hub is there */
export function AccountButton() {
  useLang()
  const conn = useConn()
  // (its tooltip beside it, as the sidebar's others: corecat's button takes no attributes of its own)
  useLayoutEffect(() => { document.getElementById('btn-account')?.setAttribute('data-tip-at', 'side') }, [conn.loaded, conn.hub.hub])
  return <CorecatButton conn={conn} lang={currentLang()} photo={photo} onOpen={() => openPanel('account')} className="side-btn" labelClassName="label side-label" />
}
