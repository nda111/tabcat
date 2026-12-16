// The dashboard's other pages (privacy, welcome, 404): the same look (app.css: corecat's styles and tabcat's colour), the theme and
// language set on the dashboard (or ?lang= on the page), a header with tabcat and a language picker, and a footer, as 1.x's doc pages
import { StrictMode, useEffect, type ReactNode } from 'react'
import { createRoot } from 'react-dom/client'
import { motion, MotionConfig } from 'motion/react'
import { setApp } from '@corecat/ui/lib/app'
import { changeSmoothly } from '@corecat/ui/lib/smoothly'
import { setMotion, transitions, useReducedMotion } from '@corecat/ui/motion'
import { ScrollArea } from '@corecat/ui/components/scroll-area'
import { Select } from '@corecat/ui/components/select'
import { Tooltips } from '@corecat/ui/components/tooltips'
import { currentLang, resolveLang, setLang, words, type Lang } from '../i18n'
import { useLang } from '../ui/lang'
import { Logo } from '../ui/Symbol'
import '../app.css'
import './pages.css'

export const w = words(
  { language: 'Language', privacy: 'Privacy', dashboard: 'tabcat' },
  { language: '언어', privacy: '개인정보처리방침', dashboard: 'tabcat' },
)
const LANGS: { value: Lang; label: string }[] = [{ value: 'en', label: 'English' }, { value: 'ko', label: '한국어' }]
const asked = (): Lang | null => { const l = new URLSearchParams(location.search).get('lang'); return l === 'en' || l === 'ko' ? l : null }

/** The dashboard's look as kept in this browser (its doc in IndexedDB), if it has been opened here: never makes the database */
async function savedLook(): Promise<{ theme?: string; language?: string; motion?: 'on' | 'system' }> {
  try {
    if (!(await indexedDB.databases()).some((d) => d.name === 'tabcat')) return {}
    const db = await new Promise<IDBDatabase>((ok, no) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error) })
    try {
      if (!db.objectStoreNames.contains('kv')) return {}
      const doc = await new Promise<{ look?: { theme?: string; language?: string; motion?: 'on' | 'system' } } | undefined>((ok, no) => {
        const q = db.transaction('kv').objectStore('kv').get('doc'); q.onsuccess = () => ok(q.result); q.onerror = () => no(q.error)
      })
      return doc?.look ?? {}
    } finally { db.close() }
  } catch { return {} }
}

/** The language picker: the page's text changes, fading (as the dashboard's settings), and the address says which (?lang=) */
function LangPicker() {
  const lang = useLang()
  const pick = (l: Lang) => {
    const url = new URL(location.href)
    url.searchParams.set('lang', l)
    history.replaceState(history.state, '', url)
    changeSmoothly(() => setLang(l))
  }
  return <Select label={w('language')} value={lang} options={LANGS} onChange={pick} />
}

function Frame({ title, children }: { title: () => string; children: ReactNode }) {
  const lang = useLang()
  useEffect(() => { document.title = title() }, [lang, title])
  return (
    <ScrollArea className="h-full" label={title()}>
      <div className="doc-wrap">
        <header className="doc-head">
          <a className="doc-brand" href="./"><Logo className="size-7" />{w('dashboard')}</a>
          <LangPicker />
        </header>
        {children}
        <footer className="doc-foot">
          © 2026 Yu Geunhyeok · <a href="./privacy.html">{w('privacy')}</a> · <a href="https://github.com/nda111/tabcat" target="_blank" rel="noopener">GitHub</a>
        </footer>
      </div>
    </ScrollArea>
  )
}

/** A card that rises in, as the dashboard's dialogs do */
export function Card({ className, children }: { className?: string; children: ReactNode }) {
  return <motion.article className={`doc-card shadow-sm ${className ?? ''}`} initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={transitions.base}>{children}</motion.article>
}

/** Shows a page: `body` is what's between the header and the footer (`frame` false: the page lays itself out, the 404's card alone) */
export async function startPage({ title, body, frame = true }: { title: () => string; body: () => ReactNode; frame?: boolean }) {
  setApp('tabcat')
  if (matchMedia('(pointer: coarse)').matches) document.documentElement.dataset.touch = ''
  const look = await savedLook()
  if (look.theme === 'light' || look.theme === 'dark') document.documentElement.dataset.theme = look.theme
  setLang(asked() ?? resolveLang(look.language))
  setMotion(look.motion)
  document.title = title()
  const Body = () => { useLang(); return <>{body()}</> }
  createRoot(document.getElementById('root')!).render(
    <StrictMode>
      <Motion>
        {frame ? <Frame title={title}><Body /></Frame> : <Body />}
        <Tooltips />
      </Motion>
    </StrictMode>,
  )
}
function Motion({ children }: { children: ReactNode }) {
  return <MotionConfig reducedMotion={useReducedMotion()} transition={transitions.base}>{children}</MotionConfig>
}
export { currentLang }
