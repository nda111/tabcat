// The account: corecat's (@corecat/ui/account, one for every CSW Studio app), with tabcat's words, logo and what it keeps aside. The
// sidebar's button (between About and Settings, as in 1.x; shown once the hub is there) and its dialog: who, which server, how the sync
// is going, why the server can't be reached, connecting, switching account and disconnecting (the hub's, for every app at once). The
// first-connect question (FirstConnect.tsx) is shown from here too, as this dialog is always on the page.
import { AccountButton as CorecatButton, AccountDialog as CorecatDialog } from '@corecat/ui/account'
import { SIDE_ROW } from '@corecat/ui/components/app-sidebar'
import { CONNECTING, connect, hubName, manageUrl, photo, useConn } from '../data/hub'
import { askAgain } from '../data/sync'
import { confirmDialog } from './Confirm'
import { currentLang, words } from '../i18n'
import { useLang } from './lang'
import { FirstConnectHost, KeptData } from './FirstConnect'
import { anyMissed, askBeforeLeaving } from './Missed'
import { openPanel, type PanelProps } from './panels'
import './account.css'

const w = words({
  intro: 'tabcat keeps your data in this browser. Connect it to your CSW Studio server to have the same data in all your browsers, and to see the tabs they have open.',
}, {
  intro: 'tabcat은 데이터를 이 브라우저에 보관해요. CSW Studio 서버에 연결하면 모든 브라우저에서 같은 데이터를 쓰고, 다른 브라우저에 열린 탭도 볼 수 있어요.',
})

// (switching account goes to the server's page and back: the page come back to waits for the data, as after connecting; the hub
// couldn't switch, not)
const switching = async () => { if (!(await askBeforeLeaving('switch'))) return false; sessionStorage.setItem(CONNECTING, '1'); return () => sessionStorage.removeItem(CONNECTING) }
// (with something here that never got to the server, that's asked about instead: Missed.tsx)
const sure = (o: { title: string; text?: string; ok: string; danger?: boolean }) => anyMissed() ? askBeforeLeaving('disconnect') : confirmDialog({ title: o.title, text: o.text, ok: o.ok, danger: o.danger })

export function AccountDialog({ open, onClose }: PanelProps) {
  useLang()
  return <>
    <CorecatDialog open={open} onClose={onClose} conn={useConn()} lang={currentLang()} app="tabcat" intro={w('intro')}
      logo={<span className="logo account-logo" role="img" aria-label="tabcat" />} photo={photo} onConnect={connect}
      hubName={hubName()} manageUrl={manageUrl()} onAskAgain={askAgain} onSwitch={switching} sync
      confirm={sure}>
      <KeptData />
    </CorecatDialog>
    <FirstConnectHost />
  </>
}

/** The sidebar's account button: the account's name and photo when connected ("Account" when not); shown once the hub is there */
export function AccountButton() {
  useLang()
  // (a row of every app's sidebar foot (corecat's SIDE_ROW), its tooltip beside it, as the others)
  return <CorecatButton conn={useConn()} lang={currentLang()} photo={photo} onOpen={() => openPanel('account')} className={SIDE_ROW} data-tip-at="side" />
}
