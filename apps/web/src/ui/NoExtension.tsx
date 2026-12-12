// Without the extension (05_v2_bridge.md section 6): the board works on its own, and what needs the extension hides itself (ext.can).
// On a computer's Chrome (or another browser of Chrome's kind) a small card offers the extension, at the corner, over nothing of 1.x's
// layout, until it's added or put away (remembered in this browser). On a phone, or a browser that can't take it: nothing.
// At a server's own site with the extension installed but this site not allowed (ext.reach: 'needs-allow'), the same card, in the same
// place, offers allowing it here: the extension's own window asks (its allow page), then this page loads again with it.
import { useEffect, useState } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { X } from 'lucide-react'
import { APPS } from '@corecat/client/apps'
import { Button } from '@corecat/ui/components/button'
import { transitions } from '@corecat/ui/motion'
import * as ext from '../ext'
import { words } from '../i18n'
import { useLang } from './lang'
import { useNarrow } from './state'
import { Logo } from './Symbol'
import './no-extension.css'

const w = words({
  title: 'Get the tabcat extension',
  text: 'With it, tabcat shows your open tabs, saves them in a click, and keeps your tab groups on the board.',
  get: 'Add from the Chrome Web Store', later: 'Not now', close: 'Close',
  allowTitle: 'Allow tabcat on this site',
  allowText: 'The tabcat extension is installed. Allow it on this site, and tabcat shows your open tabs here, saves them in a click, and keeps your tab groups on the board.',
  allow: 'Allow on this site', asking: 'Answer in the tabcat window that opened.',
}, {
  title: 'tabcat 확장 프로그램을 설치하세요',
  text: '확장 프로그램이 있으면 열린 탭을 보여 주고, 한 번에 저장하고, 탭 그룹을 판에 둘 수 있어요.',
  get: 'Chrome 웹 스토어에서 추가', later: '나중에', close: '닫기',
  allowTitle: '이 사이트에서 tabcat 허락하기',
  allowText: 'tabcat 확장 프로그램이 설치되어 있어요. 이 사이트에서 허락하면 열린 탭을 보여 주고, 한 번에 저장하고, 탭 그룹을 판에 둘 수 있어요.',
  allow: '이 사이트에서 허락', asking: '열린 tabcat 창에서 답해 주세요.',
})

const STORE = `https://chromewebstore.google.com/detail/tabcat/${APPS.tabcat.extensions[0]}`
const DISMISSED = 'tabcat:noExtension'
const ALLOW_LATER = 'tabcat:allowLater' // (the allowing card put away, in this browser at this site)
const WAIT = 1200 // (ms after the board shows: it isn't the first thing seen)

type UaData = { mobile?: boolean; brands?: { brand: string }[] }
/** A computer's browser of Chrome's kind (Chrome, Edge, Chromium and the like), which the Chrome Web Store installs into */
export function canTakeExtension() {
  const ua = (navigator as Navigator & { userAgentData?: UaData }).userAgentData
  if (ua) return !ua.mobile && !!ua.brands?.some((b) => /Chrom|Edge/.test(b.brand))
  return /Chrome\//.test(navigator.userAgent) && !/Mobile|Android|SamsungBrowser/.test(navigator.userAgent)
}
const dismissed = (key: string) => { try { return localStorage.getItem(key) === '1' } catch { return false } }

export function NoExtension() {
  useLang()
  const narrow = useNarrow()
  // (what the card offers: the extension ('none'), or allowing it here ('needs-allow'); null: nothing)
  const [offer, setOffer] = useState<'none' | 'needs-allow' | null>(null)
  useEffect(() => {
    if (ext.extension() || !canTakeExtension()) return
    let on = true
    void ext.reach().then((state) => { if (on) setOffer(state === 'ready' ? null : state) })
    return () => { on = false }
  }, [])
  const key = offer === 'needs-allow' ? ALLOW_LATER : DISMISSED
  const wanted = !!offer && !ext.extension() && !narrow
  const [shown, setShown] = useState(false)
  const [asking, setAsking] = useState(false)
  useEffect(() => {
    if (!wanted || dismissed(key)) return setShown(false)
    const timer = setTimeout(() => setShown(true), WAIT)
    return () => clearTimeout(timer)
  }, [wanted, key])
  const away = () => {
    try { localStorage.setItem(key, '1') } catch { /* storage unavailable */ }
    setShown(false)
  }
  const allow = () => void ext.allowHere().then((opened) => setAsking(opened))
  const allowing = offer === 'needs-allow'
  return (
    <AnimatePresence>
      {shown && (
        <motion.aside
          key="no-ext" id="no-ext" role="complementary" aria-label={w(allowing ? 'allowTitle' : 'title')} data-offer={offer ?? undefined}
          initial={{ opacity: 0, y: 16, scale: 0.98 }} animate={{ opacity: 1, y: 0, scale: 1, transition: transitions.base }} exit={{ opacity: 0, y: 8, transition: transitions.fast }}
          className="shadow-lg"
        >
          <span className="no-ext-logo"><Logo className="size-7" /></span>
          <div className="no-ext-body">
            <strong>{w(allowing ? 'allowTitle' : 'title')}</strong>
            <p>{w(allowing ? (asking ? 'asking' : 'allowText') : 'text')}</p>
            <div className="no-ext-actions">
              {allowing
                ? <Button size="sm" id="no-ext-allow" onClick={allow}>{w('allow')}</Button>
                : <Button asChild size="sm"><a href={STORE} target="_blank" rel="noopener" onClick={() => setShown(false)}>{w('get')}</a></Button>}
              <Button size="sm" variant="ghost" onClick={away}>{w('later')}</Button>
            </div>
          </div>
          <button type="button" className="no-ext-close icon-btn" aria-label={w('close')} onClick={away}><X className="size-4" /></button>
        </motion.aside>
      )}
    </AnimatePresence>
  )
}
