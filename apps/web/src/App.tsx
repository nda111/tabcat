// tabcat 2.0's dashboard (.claude/tasks/07_v2_dashboard_plan.md): the sidebar, the open tabs (with the extension), the board
import { useEffect, useMemo, useState, type ReactNode } from 'react'
import { MotionConfig } from 'motion/react'
import { toast } from 'sonner'
import { setMotion, transitions, useReducedMotion } from '@corecat/ui/motion'
import { Toaster } from '@corecat/ui/components/toaster'
import { Tooltips } from '@corecat/ui/components/tooltips'
import { Loading } from '@corecat/ui/components/loading'
import { Drawer } from '@corecat/ui/components/drawer'
import { useBack } from '@corecat/ui/lib/back'
import { boot } from './boot'
import * as history from './data/history'
import type { Doc } from './data/model'
import { resolveLang, setLang, t } from './i18n'
import { Main } from './ui/Board'
import { closeSearch, useSearching } from './ui/Search'
import { ConfirmHost } from './ui/Confirm'
import { Dialogs } from './ui/Dialogs'
import { useDoc } from './ui/doc'
import { usePreview, withPreview } from './ui/preview'
import { watchNames } from './ui/swap'
import { EditorHost } from './ui/Editor'
import { useLang } from './ui/lang'
import { NoExtension } from './ui/NoExtension'
import { Sidebar, SIDEBAR_FLIP } from './ui/Sidebar'
import { Rail, useRail } from '@corecat/ui/components/rail'
import { setUi, useNarrow, useUi } from './ui/state'
import { TabsPanel } from './ui/TabsPanel'
import { TourHost } from './ui/Tour'
import { DeviceTabs } from './ui/DeviceTabs'
import { Scrolls } from './ui/scrolls'
import { undoText } from './ui/undo'
import { applyLook } from './ui/look'
import { SharingProvider } from './ui/Sharing'
import { readOnly } from './data/shares'
import { useShareLive } from '@corecat/ui/share'
import { live } from './data/shares'

function Dashboard() {
  // (drawn with what the editor has laid over it, as it's typed: ui/preview.ts. Never kept: changes go through the store)
  const real = useDoc(), draft = usePreview()
  const doc = useMemo(() => withPreview(real, draft), [real, draft])
  const ui = useUi()
  const narrow = useNarrow()
  useLang()
  const [drawer, setDrawer] = useState(false)
  useShareLive(live) // (what this account may do in each shared workspace: the board's as it changes)
  const shown = doc.workspaces.filter((w) => !w.stub)
  const ws = shown.find((w) => w.id === ui.workspace) ?? shown[0]
  useEffect(() => {
    const root = document.documentElement
    if (doc.look.theme === 'light' || doc.look.theme === 'dark') root.dataset.theme = doc.look.theme
    else delete root.dataset.theme
  }, [doc.look.theme])
  useEffect(() => setLang(resolveLang(doc.look.language)), [doc.look.language])
  useEffect(() => applyLook(real), [real])
  useEffect(() => setMotion(doc.look.motion), [doc.look.motion])
  useEffect(() => { const stop = watchNames(); return () => { stop() } }, [])
  useEffect(() => history.watchKeys((what, e) => { if (e) toast(undoText(what, e)) }), [])
  const pick = (id: string) => { setUi({ workspace: id }); setDrawer(false) }
  // (on a computer it folds to its rail and opens again as 1.x's: corecat's <Rail>)
  const side = (folded: boolean) => <Sidebar workspaces={shown} active={ws?.id ?? ''} onPick={pick} folded={folded} onOpen={() => setUi({ sidebar: true })} onClose={() => (narrow ? setDrawer(false) : setUi({ sidebar: false }))} />
  // A phone's Back: closes what's over the board first (a dialog or menu, the drawer, the search), not the page. (One for all of
  // them: two of corecat's useBack would each take the step back. 17_v2_drawer_back.md)
  const searching = useSearching()
  useBack(narrow, drawer || searching, () => (drawer ? setDrawer(false) : closeSearch()))
  return (
    <SharingProvider>
    <div id="app" data-ready className={[narrow && 'narrow', ws && readOnly(doc, ws.id) && 'viewing'].filter(Boolean).join(' ') || undefined}>
      {narrow ? (
        // (a phone: the workspaces in a drawer that follows the finger, out and back)
        <Drawer open={drawer} onOpen={() => setDrawer(true)} onClose={() => setDrawer(false)} label={t('workspaces')} most={300} back={false} className="drawer-box">
          {() => <>{side(false)}<Scrolls className="drawer-devices"><DeviceTabs /></Scrolls></>}
        </Drawer>
      ) : (
        // (a computer: shut, a rail of its icons, as 1.x's; its tooltips then beside it)
        <Rail open={ui.sidebar} width={220} flip={SIDEBAR_FLIP} id="ws-panel" className="side-panel still-able" label={t('workspaces')}><Shut>{side}</Shut></Rail>
      )}
      {!narrow && <TabsPanel />}
      {ws ? <Main doc={doc} ws={ws} narrow={narrow} onMenu={() => setDrawer(true)} /> : null}
      <NoExtension />
      <EditorHost />
      <ConfirmHost />
      <Dialogs />
      <TourHost />
      <Toaster />
      <Tooltips />
    </div>
    </SharingProvider>
  )
}

/** (in a Rail: what's in it, drawn shut or open as the Rail lays it out) */
function Shut({ children }: { children: (shut: boolean) => ReactNode }) {
  return children(useRail().shut)
}

export function App() {
  const [ready, setReady] = useState<Doc | null>(null)
  useEffect(() => { void boot().then(setReady) }, [])
  return (
    <MotionConfig reducedMotion={useReducedMotion()} transition={transitions.base}>
      {/* (38_pages_automatic_correction.md: the circle goes at once as the dashboard comes; corecat fades the dashboard in) */}
      {ready ? <Dashboard /> : <Loading label={t('loading')} className="app-loading" />}
    </MotionConfig>
  )
}
