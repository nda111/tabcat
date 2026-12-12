// The dashboard as an app (1.x's app.js "the dashboard as an app"): installed, it opens in a window of its own. Chrome says when it can
// install it (beforeinstallprompt: not when installed, or opened as the app); then the sidebar offers it (until hidden with its ×, which
// Settings can undo: useInstall). Chrome makes its offer a few seconds after the page loads; one it made before is remembered, so the
// button is there from the start (pressed before the offer comes, it waits for it). Installed since in some other way, no offer comes:
// after a while the button goes. It folds open and shut, rather than popping.
import { useSyncExternalStore } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { Download, X } from 'lucide-react'
import { toast } from 'sonner'
import { transitions } from '@corecat/ui/motion'
import { t, words } from '../i18n'
import './install.css'

const w = words(
  { hide: 'Hide (Settings can show it again)', installed: 'Installed tabcat as an app' },
  { hide: '숨기기 (설정에서 다시 표시할 수 있습니다)', installed: 'tabcat을 앱으로 설치했습니다.' },
)

type Offer = Event & { prompt(): Promise<unknown> }
const HIDDEN = 'tabcat:installHidden', INSTALLABLE = 'tabcat:installable'
const kept = {
  get: (k: string) => { try { return localStorage.getItem(k) } catch { return null } },
  set: (k: string, v: string | null) => { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, v) } catch { /* storage unavailable */ } },
}
const standalone = () => typeof matchMedia === 'function' && matchMedia('(display-mode: standalone)').matches

let offer: Offer | null = null
let known = !standalone() && kept.get(INSTALLABLE) === '1'
type State = { offered: boolean; side: boolean }
let state: State = { offered: known, side: kept.get(HIDDEN) !== '1' }
const listeners = new Set<() => void>()
function update() {
  const next = { offered: !!offer || known, side: kept.get(HIDDEN) !== '1' }
  if (next.offered === state.offered && next.side === state.side) return
  state = next
  for (const fn of listeners) fn()
}

if (typeof window !== 'undefined') {
  addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault()
    offer = e as Offer
    kept.set(INSTALLABLE, '1')
    update()
  })
  addEventListener('appinstalled', () => {
    offer = null
    known = false
    kept.set(INSTALLABLE, null)
    update()
    toast(w('installed'))
  })
  setTimeout(() => {
    if (offer || !known) return
    known = false // (no offer: installed meanwhile)
    kept.set(INSTALLABLE, null)
    update()
  }, 6000)
}

/** Installs it: Chrome's own question (an offer to come is waited for a moment) */
export async function install() {
  if (!offer) await new Promise((done) => { addEventListener('beforeinstallprompt', done, { once: true }); setTimeout(done, 4000) })
  const p = offer
  if (!p) return
  offer = null // (each offer prompts once; Chrome offers again if this one is declined)
  await p.prompt()
  update()
}
/** Whether the sidebar shows it (this browser's choice, as the × left it) */
export function showInSidebar(show: boolean) {
  kept.set(HIDDEN, show ? null : '1')
  update()
}

/** For Settings too: whether it can be installed, whether the sidebar shows it, and both ways to change that */
export function useInstall() {
  const s = useSyncExternalStore((fn) => { listeners.add(fn); return () => listeners.delete(fn) }, () => state)
  return { offered: s.offered, inSidebar: s.side, install, showInSidebar }
}

export function InstallButton() {
  const { offered, inSidebar } = useInstall()
  return (
    <AnimatePresence initial={false}>
      {offered && inSidebar && (
        <motion.div
          key="install" className="install-fold"
          initial={{ height: 0, opacity: 0 }} animate={{ height: 'auto', opacity: 1, transition: transitions.base }} exit={{ height: 0, opacity: 0, transition: transitions.fast }}
        >
          <button
            type="button" id="btn-install" className="side-btn"
            onClick={(e) => { if ((e.target as Element).closest('.side-dismiss')) showInSidebar(false); else void install() }}
          >
            <span className="sym"><Download /></span>
            <span className="label" data-rail-label="">{t('installApp')}</span>
            <span className="side-dismiss" role="button" title={w('hide')} aria-label={w('hide')}><X /></span>
          </button>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
