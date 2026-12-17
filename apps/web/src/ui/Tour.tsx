// The tour (1.x's): a walk round the page a step at a time, the part a step is about lit and the rest dimmed, a card beside it. Back,
// Next (Space, →), Skip (Esc). A step whose part isn't on the page (no open tabs without the extension, no Install app) is left out.
// Offered once, the first time the dashboard opens on the starter board (a toast that waits for no one); then from Help.
import { useEffect, useLayoutEffect, useRef, useState, useSyncExternalStore, type ReactNode } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { Copy, HelpCircle, Moon, Save, Settings } from 'lucide-react'
import { toast } from 'sonner'
import { Button } from '@corecat/ui/components/button'
import { useBack } from '@corecat/ui/lib/back'
import { transitions } from '@corecat/ui/motion'
import * as ext from '../ext'
import * as idb from '../data/idb'
import { words } from '../i18n'
import { useLang } from './lang'
import { useNarrow } from './state'
import { Logo } from './Symbol'
import './dialogs.css'

const w = words({
  skip: 'Skip', prev: 'Back', next: 'Next', done: 'Done', count: '{i} of {n}',
  offerTitle: 'Take a quick tour of tabcat?', offerText: 'A minute, step by step, through the main parts. You can also start it later from Help.', offerOk: 'Take the tour', offerLater: 'Later',
  welcome_t: 'Hello {logo}', welcome: 'Save tabs as links in groups, and open them again whenever you need them.',
  workspaces_t: 'Workspaces', workspaces: 'The biggest boxes. Split your work up, say work and study. Drag to reorder.',
  tabs_t: 'Open tabs', tabs: 'Your open windows and tabs. {icon:save} Save a window, {icon:suspend} put tabs to sleep or {icon:dedupe} tidy up duplicates.',
  categories_t: 'Categories', categories: 'Topics inside a workspace. Each category holds its own groups.',
  groups_t: 'Groups', groups: 'Cards holding links and folders. Make them your own and drag them where you like.',
  search_t: 'Search', search: 'Search links, folders, groups and more, from anywhere. Ctrl+F opens it.',
  install_t: 'Install app', install: 'Try tabcat as an app.',
  more_t: 'Settings and help', more: 'Language, theme and text size in {icon:settings} Settings; every shortcut in {icon:help} Help.',
  tour_t: 'Tour', tour: 'You can start this tour again from {icon:help} Help at any time.',
  shortcut_t: 'Always at hand', shortcut: 'Press Ctrl+Shift+X to see the dashboard any time. Press it again to go back to your tab.',
  bye_t: 'Let’s get along. 😸', bye: 'Keep as many tabs open as you like. tabcat will help you keep them tidy.',
}, {
  skip: '건너뛰기', prev: '이전', next: '다음', done: '완료', count: '{i} / {n}',
  offerTitle: 'tabcat을 둘러보시겠어요?', offerText: '주요 기능을 1분 안에 차례로 보여 드릴게요. 나중에 도움말에서도 시작할 수 있어요.', offerOk: '둘러보기', offerLater: '나중에',
  welcome_t: '안녕하세요 {logo}', welcome: '탭을 그룹 속 링크로 저장해 두고, 필요할 때 다시 열어볼 수 있어요.',
  workspaces_t: '워크스페이스', workspaces: '가장 큰 묶음입니다. 업무, 공부처럼 작업을 나눠보세요. 끌어서 순서를 바꿀 수 있어요.',
  tabs_t: '열린 탭', tabs: '열린 브라우저 창과 탭을 보여줘요. {icon:save} 창을 저장하고, {icon:suspend} 탭을 재우고, {icon:dedupe} 중복되는 탭을 정리할 수도 있어요.',
  categories_t: '카테고리', categories: '워크스페이스 안의 주제입니다. 카테고리마다 다른 그룹을 만들 수 있어요.',
  groups_t: '그룹', groups: '링크와 폴더를 담는 카드예요. 마음대로 카드를 꾸미고, 끌어서 배치할 수 있어요.',
  search_t: '검색', search: '링크, 폴더, 그룹 등 어디서든 검색해보세요. Ctrl+F 단축키로 열 수 있어요.',
  install_t: '앱으로 설치', install: 'tabcat을 앱으로 사용해보세요.',
  more_t: '설정과 도움말', more: '{icon:settings} 설정에서 언어, 테마, 글자 크기를, {icon:help} 도움말에서 모든 단축키를 볼 수 있어요.',
  tour_t: '둘러보기', tour: '이 투어는 {icon:help} 도움말에서 언제든 다시 시작할 수 있습니다.',
  shortcut_t: '언제든 가까이', shortcut: 'Ctrl+Shift+X를 누르면 언제든 대시보드를 볼 수 있어요. 다시 누르면 보던 탭으로 돌아갑니다.',
  bye_t: '잘 지내봐요. 😸', bye: '이제 탭은 마음 편히 열어 두세요. 정리는 tabcat이 도와드릴게요.',
})

type Key = 'welcome' | 'workspaces' | 'tabs' | 'categories' | 'groups' | 'search' | 'install' | 'more' | 'tour' | 'shortcut' | 'bye'
/** `at`: what it lights (`all`: the box round every match, else the first); `when`: whether it's in this time */
type Step = { key: Key; at?: string; all?: boolean; when?: () => boolean }
const STEPS: Step[] = [
  { key: 'welcome' },
  { key: 'workspaces', at: '#sidebar' },
  { key: 'tabs', at: '#tabs-panel' },
  { key: 'categories', at: '#cat-bar' },
  { key: 'groups', at: '#board .tc-group' },
  { key: 'search', at: '#search-box, .search-btn' },
  { key: 'install', at: '#side-install' },
  { key: 'more', at: '#btn-help, #side-settings', all: true },
  { key: 'tour', at: '#btn-help' },
  { key: 'shortcut', when: () => ext.can('shortcuts') },
  { key: 'bye' },
]
const ICONS: Record<string, ReactNode> = {
  save: <Save />, suspend: <Moon />, dedupe: <Copy />, settings: <Settings />, help: <HelpCircle />,
}
export const TOUR_OFFERED = 'tabcat:tourOffered'

let running = false
const listeners = new Set<() => void>()
const tell = () => { for (const l of listeners) l() }
/** The tour is a computer's: never on a phone's width nor a touch screen (the user, 2026-12-17), neither offered nor started */
export const tourHere = () => typeof matchMedia === 'function' && !matchMedia('(max-width: 767px)').matches && !matchMedia('(pointer: coarse)').matches
export function startTour() { if (!tourHere()) return; running = true; tell() }
export function endTour() { running = false; tell() }
export const useTour = () => useSyncExternalStore((fn) => { listeners.add(fn); return () => { listeners.delete(fn) } }, () => running)

type Box = { left: number; top: number; width: number; height: number }
/** The box round what a step lights (shown ones only), or null */
function boxOf(s: Step): Box | null {
  if (!s.at) return null
  const els = s.all ? [...document.querySelectorAll(s.at)] : [document.querySelector(s.at)].filter((e): e is Element => !!e)
  const bs = els.map((e) => e.getBoundingClientRect()).filter((b) => b.width > 0 && b.height > 0)
  if (!bs.length) return null
  const left = Math.min(...bs.map((b) => b.left)), top = Math.min(...bs.map((b) => b.top))
  return { left, top, width: Math.max(...bs.map((b) => b.right)) - left, height: Math.max(...bs.map((b) => b.bottom)) - top }
}
// ("{logo}" in a title: the logo; "{icon:x}" in a text: that control's own icon)
const title = (s: string) => s.split('{logo}').flatMap((part, j) => (j ? [<Logo key={j} className="tour-logo" />, part] : [part]))
const text = (s: string) => s.split(/\{icon:(\w+)\}/).map((part, j) => (j % 2 ? <span key={j} className="tour-icon">{ICONS[part]}</span> : part))

const PAD = 6, GAP = 14, M = 16
function Tour() {
  useLang()
  // (this time's steps: what isn't on the page left out)
  const [steps] = useState(() => STEPS.filter((s) => (!s.when || s.when()) && (!s.at || boxOf(s))))
  const [i, setI] = useState(0)
  const [spot, setSpot] = useState<Box | null>(null)
  const [at, setAt] = useState<{ left: number; top: number } | null>(null)
  const [bodyHeight, setBodyHeight] = useState<number | 'auto'>('auto')
  const card = useRef<HTMLDivElement>(null), frame = useRef<HTMLDivElement>(null), side = useRef(0), next = useRef<HTMLButtonElement>(null)
  const step = steps[i]!
  const last = i === steps.length - 1
  // the lit part, and the card beside it: right of it, left, below or above, whichever fits first (the side it was on while it fits there)
  const place = () => {
    const c = card.current!, f = frame.current!, body = f.querySelector<HTMLElement>(`[data-step="${i}"]`)
    const h = body ? body.offsetHeight : f.offsetHeight
    if (body) setBodyHeight(h)
    const cw = c.offsetWidth, ch = c.offsetHeight - f.offsetHeight + h
    const r = boxOf(step)
    setSpot(r)
    let pos = { left: (innerWidth - cw) / 2, top: (innerHeight - ch) / 2 }
    if (r) {
      const right = r.left + r.width, bottom = r.top + r.height
      const y = (v: number) => Math.min(Math.max(v, M), innerHeight - ch - M), x = (v: number) => Math.min(Math.max(v, M), innerWidth - cw - M)
      const sides: [number, number, boolean][] = [
        [right + PAD + GAP, y(r.top), right + PAD + GAP + cw <= innerWidth - M],
        [r.left - PAD - GAP - cw, y(r.top), r.left - PAD - GAP - cw >= M],
        [x(r.left), bottom + PAD + GAP, bottom + PAD + GAP + ch <= innerHeight - M],
        [x(r.left), r.top - PAD - GAP - ch, r.top - PAD - GAP - ch >= M],
      ]
      const s = sides[side.current]![2] ? side.current : sides.findIndex((v) => v[2])
      if (s >= 0) { side.current = s; pos = { left: sides[s]![0], top: sides[s]![1] } }
    }
    setAt(pos)
  }
  useLayoutEffect(place, [i]) // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { addEventListener('resize', place); return () => removeEventListener('resize', place) })
  useEffect(() => { next.current?.focus() }, [])
  useBack(useNarrow(), true, endTour)
  const go = (to: number) => { if (to >= steps.length) endTour(); else setI(Math.max(0, to)) }
  // while it is up: Space or → steps on, ← back, Esc ends; no other key reaches the page beneath (the card's buttons still take Tab and Enter)
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const act = ({ ' ': () => go(i + 1), ArrowRight: () => go(i + 1), ArrowLeft: () => i > 0 && go(i - 1), Escape: endTour } as Record<string, () => void>)[e.key]
      if (act) { e.preventDefault(); act() }
      if (!['Tab', 'Enter'].includes(e.key)) e.stopPropagation()
    }
    document.addEventListener('keydown', onKey, true)
    return () => document.removeEventListener('keydown', onKey, true)
  })
  const spotBox = spot ? { left: spot.left - PAD, top: spot.top - PAD, width: spot.width + 2 * PAD, height: spot.height + 2 * PAD } : { left: innerWidth / 2, top: innerHeight / 2, width: 0, height: 0 }
  return (
    <motion.div id="tour" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={transitions.fast}>
      <motion.div className="tour-spot" initial={false} animate={spotBox} transition={transitions.base} />
      <motion.div ref={card} className="tour-card" role="dialog" aria-modal="true" aria-labelledby="tour-title" initial={false}
        animate={at ?? { left: (innerWidth - 340) / 2, top: innerHeight / 3 }} transition={transitions.base}>
        <motion.div ref={frame} className="tour-frame" initial={false} animate={{ height: bodyHeight }} transition={transitions.base}>
          <AnimatePresence initial={false} mode="popLayout">
            <motion.div key={i} data-step={i} className="tour-body" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={transitions.fast}>
              <h4 id={`tour-title`}>{title(w(`${step.key}_t`))}</h4>
              <p id="tour-text">{text(w(step.key))} <kbd className="tour-key">Space</kbd></p>
            </motion.div>
          </AnimatePresence>
        </motion.div>
        <div className="tour-actions">
          {!last && <Button type="button" size="sm" variant="outline" id="tour-skip" onClick={endTour}>{w('skip')}</Button>}
          <span className="grow" />
          {i > 0 && <Button type="button" size="sm" variant="outline" id="tour-prev" onClick={() => go(i - 1)}>{w('prev')}</Button>}
          <Button ref={next} type="button" size="sm" id="tour-next" onClick={() => go(i + 1)}>{last ? w('done') : w('next')}</Button>
        </div>
        <div className="tour-progress" role="progressbar" aria-valuemin={0} aria-valuenow={i + 1} aria-valuemax={steps.length} aria-label={w('count', { i: i + 1, n: steps.length })}>
          <span style={{ width: `${((i + 1) / steps.length) * 100}%` }} />
        </div>
      </motion.div>
    </motion.div>
  )
}

/** The tour while it's up, and the offer of it the first time */
export function TourHost() {
  const on = useTour()
  useEffect(() => {
    // (once the board is up; only on the starter board (a first visit) and a wide screen; once in this browser)
    const timer = setTimeout(() => void (async () => {
      if (localStorage.getItem(TOUR_OFFERED) || !tourHere() || !(await idb.get<boolean>('pristine'))) return
      localStorage.setItem(TOUR_OFFERED, '1')
      toast(w('offerTitle'), {
        id: 'tour-offer', className: 'tour-offer', description: w('offerText'), duration: 12000,
        action: { label: w('offerOk'), onClick: startTour }, cancel: { label: w('offerLater'), onClick: () => {} },
      })
    })(), 800)
    return () => clearTimeout(timer)
  }, [])
  return <AnimatePresence>{on && <Tour key="tour" />}</AnimatePresence>
}
