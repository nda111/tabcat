// The editor's symbol field, as 1.x's (symbolField in web/js/app.js): a box holding the symbol (typed in it: an emoji, a letter or digit;
// cleared by its ×), a search beside it, and an upload; under them tabs (line pictures in the text's colour: the suggested, the pictures
// in use, letters and digits, each of the emoji's groups) over a grid of what to pick. The suggested: the logo, the pictures in use, the
// emoji picked most here, then some common ones. A search shows its own finds (a single letter or digit first), no tab chosen; a tab
// chosen clears it. Picked, the old symbol shrinks away over the box while the new one springs in; a new list in the grid: those in both
// slide to their new places, new ones pop in, those gone fade out. A picture is made small (kept in the data as a data: address).
import { useEffect, useLayoutEffect, useMemo, useRef, useState, type DragEvent, type KeyboardEvent, type ReactNode } from 'react'
import { Flag, Folder as FolderIcon, Hash, Image as ImageIcon, Leaf, Lightbulb, MapPin, Smile, Star, Type, Upload, User, Utensils, Volleyball, X, type LucideIcon } from 'lucide-react'
import { Button } from '@corecat/ui/components/button'
import { Input } from '@corecat/ui/components/input'
import { ScrollArea, type ScrollAreaHandle } from '@corecat/ui/components/scroll-area'
import { easeOutSoft, stillNow, transitions } from '@corecat/ui/motion'
import { FAMILY, FAMILY_NAMES, isLetterSymbol, isLogoSymbol, logoOf, normalizeSymbol, walk } from '../data/model'
import { current } from '../data/store'
import { words } from '../i18n'
import { emojis, favoriteEmoji, inGroup, recordEmoji, search, type Emoji } from './emoji'
import { Favicon } from './Favicon'
import { Sym } from './Symbol'
import { isPicSymbol } from './text'
import './symbol.css'

const w = words({
  hint: '{label} (emoji, letter, digit or picture, optional)', search: 'Search emoji, or type a letter / digit', remove: 'Remove symbol',
  upload: 'Upload (or drop an image here)', letter: 'Letter {c}', again: 'Used already', none: 'No emoji found.', bad: 'Could not read that image.',
  suggested: 'Suggested', pictures: 'Pictures in use', letters: 'Letters and digits', smileys: 'Smileys', people: 'People', nature: 'Animals and nature',
  food: 'Food and drink', travel: 'Travel and places', activities: 'Activities', objects: 'Objects', symbols: 'Symbols', flags: 'Flags',
}, {
  hint: '{label} (이모지, 글자, 숫자 또는 그림, 선택)', search: '이모지 검색, 또는 글자 / 숫자 입력', remove: '기호 지우기',
  upload: '올리기 (이미지를 여기로 끌어 놓아도 돼요)', letter: '글자 {c}', again: '이미 쓰는 그림', none: '찾은 이모지가 없습니다.', bad: '이미지를 읽을 수 없습니다.',
  suggested: '추천', pictures: '쓰고 있는 그림', letters: '글자와 숫자', smileys: '표정', people: '사람', nature: '동물과 자연',
  food: '음식', travel: '여행과 장소', activities: '활동', objects: '사물', symbols: '기호', flags: '국기',
})

const EMOJIS = ['🐱', '📁', '📂', '📌', '⭐', '🔥', '💡', '📚', '🧪', '💼', '🏠', '🎮', '🎵', '🎬', '🛒', '✈️',
  '💻', '🧠', '📝', '📊', '🔧', '🎨', '📰', '💬', '🔒', '🌱', '❤️', '✅', '🚀', '📥', '🗂️', '🏷️']
const LETTERS = [...'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789']
type GroupTab = 'smileys' | 'people' | 'nature' | 'food' | 'travel' | 'activities' | 'objects' | 'symbols' | 'flags'
const GROUPS: [GroupTab, LucideIcon, number][] = [['smileys', Smile, 0], ['people', User, 1], ['nature', Leaf, 3], ['food', Utensils, 4], ['travel', MapPin, 5],
  ['activities', Volleyball, 6], ['objects', Lightbulb, 7], ['symbols', Hash, 8], ['flags', Flag, 9]]
type Tab = 'suggested' | 'pictures' | 'letters' | GroupTab
type Item = { unicode: string; name?: string }
type Shown = { items: Item[]; note: string }
const SEARCH_LIMIT = 80
const EASE = `cubic-bezier(${easeOutSoft.join(', ')})`
const ms = (t: { duration: number }) => t.duration * 1000

/** A picture made small (64px), for a symbol: SVG as it is if small, else the smaller of WebP and PNG */
async function shrink(file: File): Promise<string> {
  const url = await new Promise<string>((ok) => { const r = new FileReader(); r.onload = () => ok(String(r.result)); r.readAsDataURL(file) })
  if (file.type === 'image/svg+xml' && url.length < 12000) return url
  const img = await new Promise<HTMLImageElement>((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = url })
  const n = 64, c = Object.assign(document.createElement('canvas'), { width: n, height: n })
  const s = Math.min(n / img.width, n / img.height)
  c.getContext('2d')!.drawImage(img, (n - img.width * s) / 2, (n - img.height * s) / 2, img.width * s, img.height * s)
  const webp = c.toDataURL('image/webp', 0.9), png = c.toDataURL('image/png')
  return webp.startsWith('data:image/webp') && webp.length < png.length ? webp : png
}

/** The pictures used as symbols anywhere (to use again) */
function picturesInUse() {
  const out = new Set<string>()
  walk(current().workspaces, (n) => { const s = (n as { symbol?: string }).symbol; if (s && isPicSymbol(s)) out.add(s) })
  return [...out]
}

/** One emoji for each that's found once, in order */
const once = (items: Item[]) => { const seen = new Set<string>(); return items.filter((e) => !seen.has(e.unicode) && !!seen.add(e.unicode)) }

/** The CSW Studio family's logos, tabcat's first: at the head of the suggested and of letters and digits */
const LOGOS = FAMILY.map((n) => ({ unicode: `:${n}:`, name: FAMILY_NAMES[n] }))

/** What the box shows of a symbol, as a copy laid over it (see pop) */
function copyOf(symbol: string) {
  const el = document.createElement('span')
  el.className = 'sym-copy'
  el.setAttribute('aria-hidden', 'true')
  if (isPicSymbol(symbol)) el.append(Object.assign(document.createElement('img'), { src: symbol, alt: '' }))
  else if (isLogoSymbol(symbol)) { const l = Object.assign(document.createElement('span'), { className: 'logo' }); if (logoOf(symbol) !== 'tabcat') l.dataset.logo = logoOf(symbol); el.append(l) }
  else { el.textContent = symbol; if (isLetterSymbol(symbol)) el.classList.add('letter') }
  return el
}

/**
 * The symbol field. `blank`: shown faintly in the empty box (a link's page's icon, a folder's line icon), so an empty symbol reads as it
 * will show. Enter in the search picks its first find; with nothing to search, or that already picked, it saves (the form's submit).
 */
export function SymbolField({ label, value, onChange, url, folder }: { label: string; value: string; onChange: (v: string) => void; url?: string; folder?: boolean }) {
  const box = useRef<HTMLInputElement>(null)
  const wrap = useRef<HTMLDivElement>(null)
  const pops = useRef<HTMLSpanElement>(null)
  const area = useRef<HTMLDivElement>(null)
  const scroller = useRef<ScrollAreaHandle>(null)
  const grid = useRef<HTMLDivElement>(null)
  const file = useRef<HTMLInputElement>(null)
  const [list, setList] = useState<Emoji[] | null>(null)
  const [q, setQ] = useState('')
  const [tab, setTab] = useState<Tab | null>('suggested')
  const [dropOn, setDropOn] = useState(false)
  const pictures = useMemo(picturesInUse, [])
  const suggested = (): Item[] => {
    const first: Item[] = [...LOGOS, ...pictures.map((unicode) => ({ unicode, name: w('again') }))]
    return once([...first, ...favoriteEmoji(16).map((unicode) => ({ unicode })), ...EMOJIS.map((unicode) => ({ unicode }))]).slice(0, 40 + first.length)
  }
  const [shown, setShown] = useState<Shown>(() => ({ items: suggested(), note: '' }))
  useEffect(() => { void emojis().then(setList, () => {}) }, [])

  const latest = useRef({ value, onChange })
  latest.current = { value, onChange }

  // ---- the box: picked or cleared (not typed), the old symbol shrinks away over it while the new one springs in ----
  const popping = useRef<Animation | null>(null)
  function pop(old: string, now: string) {
    const still = stillNow(), host = pops.current, el = wrap.current
    if (!host || !el) return
    if (popping.current) { popping.current.cancel(); popping.current = null }
    host.querySelectorAll('.sym-copy.coming').forEach((c) => c.remove())
    if (still) return
    if (now) {
      const copy = copyOf(now)
      copy.classList.add('coming')
      host.append(copy)
      el.dataset.popping = ''
      const anim = copy.animate([{ opacity: 0, transform: 'scale(.55)' }, { opacity: 1, transform: 'none' }], { duration: ms(transitions.base), easing: EASE })
      popping.current = anim
      void anim.finished.catch(() => {}).then(() => {
        copy.remove()
        if (popping.current !== anim) return
        popping.current = null
        delete el.dataset.popping
      })
    } else delete el.dataset.popping
    if (!old) return
    const gone = copyOf(old)
    host.append(gone)
    void gone.animate([{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'scale(.6)' }], { duration: ms(transitions.fast), easing: 'ease-in', fill: 'forwards' })
      .finished.catch(() => {}).then(() => gone.remove())
  }
  function set(em: string) {
    const { value: old, onChange: change } = latest.current
    change(em)
    if (em !== old) pop(old, em)
    if (em && !isPicSymbol(em) && !isLogoSymbol(em)) recordEmoji(em)
  }

  // ---- the grid: a new list's moves (see show) ----
  const before = useRef<Map<string, DOMRect> | null>(null)
  function show(items: Item[], note = '') {
    const g = grid.current, scroll = scroller.current?.element, a = area.current
    const was = new Map<string, DOMRect>()
    if (g && scroll && a && !stillNow()) {
      const view = scroll.getBoundingClientRect(), at = a.getBoundingClientRect()
      const next = new Set(items.map((e) => e.unicode))
      for (const b of g.children as HTMLCollectionOf<HTMLElement>) {
        const r = b.getBoundingClientRect()
        if (r.bottom <= view.top || r.top >= view.bottom) continue
        const key = b.dataset.emoji!
        was.set(key, r)
        if (next.has(key)) continue
        // (gone: a copy fades out where it was, over the grid)
        const ghost = b.cloneNode(true) as HTMLElement
        ghost.classList.add('emoji-leaving')
        ghost.classList.remove('selected')
        Object.assign(ghost.style, { left: `${r.left - at.left}px`, top: `${r.top - at.top}px`, width: `${r.width}px`, height: `${r.height}px` })
        a.append(ghost)
        void ghost.animate([{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'scale(.6)' }], { duration: ms(transitions.fast), easing: 'ease-in', fill: 'forwards' })
          .finished.catch(() => {}).then(() => ghost.remove())
      }
    }
    before.current = was
    setShown({ items, note })
  }
  useLayoutEffect(() => {
    const g = grid.current, scroll = scroller.current?.element, was = before.current
    if (scroll) scroll.scrollTop = 0
    before.current = null
    if (!g || !scroll || !was || stillNow()) return
    const view = scroll.getBoundingClientRect()
    let fresh = 0
    for (const b of g.children as HTMLCollectionOf<HTMLElement>) {
      const r = b.getBoundingClientRect()
      if (r.top >= view.bottom) break // (out of sight below: nothing to show moving)
      const from = was.get(b.dataset.emoji!)
      if (from) {
        const dx = from.left - r.left, dy = from.top - r.top
        if (dx || dy) b.animate([{ transform: `translate(${dx}px, ${dy}px)` }, { transform: 'none' }], { duration: ms(transitions.base), easing: EASE })
      } else {
        b.animate([{ opacity: 0, transform: 'scale(.6)' }, { opacity: 1, transform: 'none' }],
          { duration: ms(transitions.base), delay: 60 + Math.min(fresh++, 16) * 12, easing: EASE, fill: 'backwards' })
      }
    }
  }, [shown])

  // ---- the search and the tabs ----
  const seq = useRef(0)
  const timer = useRef(0)
  useEffect(() => () => clearTimeout(timer.current), [])
  const finds = (text: string, all: Emoji[]): Item[] => {
    const letter = /^[a-z0-9]$/i.test(text) ? [{ unicode: text.toUpperCase(), name: w('letter', { c: text.toUpperCase() }) }] : []
    return once([...letter, ...search(all, text).slice(0, SEARCH_LIMIT).map((e) => ({ unicode: e.unicode, name: e.label }))])
  }
  function typed(text: string) {
    setQ(text)
    clearTimeout(timer.current)
    const s = text.trim()
    setTab(s ? null : 'suggested')
    if (!s) return show(suggested())
    const mine = ++seq.current
    timer.current = window.setTimeout(() => {
      void emojis().then((all) => {
        if (mine !== seq.current) return
        const found = finds(s, all)
        show(found, found.length ? '' : w('none'))
      }, () => {})
    }, 120)
  }
  function choose(key: Tab) {
    clearTimeout(timer.current)
    const mine = ++seq.current
    setQ('')
    setTab(key)
    if (key === 'suggested') return show(suggested())
    if (key === 'pictures') return show(pictures.map((unicode) => ({ unicode, name: w('again') })))
    if (key === 'letters') return show([...LOGOS, ...LETTERS.map((c) => ({ unicode: c, name: w('letter', { c }) }))])
    const group = GROUPS.find(([k]) => k === key)![2]
    void emojis().then((all) => { if (mine === seq.current) show(inGroup(all, group).map((e) => ({ unicode: e.unicode, name: e.label }))) }, () => {})
  }
  const submit = () => box.current?.form?.requestSubmit()
  function onSearchKey(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'Enter') {
      e.preventDefault()
      const s = q.trim()
      const first = s && list ? finds(s, list)[0] : shown.items[0]
      if (!s || !first || first.unicode === latest.current.value) submit()
      else set(first.unicode)
    }
    // (the dialog leaves this Escape to it: see Editor's onEscapeKeyDown)
    if (e.key === 'Escape' && q) { e.preventDefault(); typed('') }
  }

  async function take(f: File | undefined) {
    if (!f) return
    try { set(await shrink(f)) } catch { setShown((s) => ({ ...s, note: w('bad') })) }
  }
  const hasFiles = (e: DragEvent) => [...e.dataTransfer.types].includes('Files')

  const pic = isPicSymbol(value), logo = isLogoSymbol(value)
  const tabs: [Tab, LucideIcon][] = [['suggested', Star], ...(pictures.length ? [['pictures', ImageIcon] as [Tab, LucideIcon]] : []), ['letters', Type], ...GROUPS.map(([k, icon]) => [k, icon] as [Tab, LucideIcon])]
  const blank: ReactNode = url ? <Favicon url={url} /> : folder ? <FolderIcon className="size-[18px]" /> : null
  return (
    // (a div, not a label: clicks in the grid must not move focus to the symbol box)
    <div className={`sym-field${dropOn ? ' drop-on' : ''}`}
      onDragOver={(e) => { if (hasFiles(e)) { e.preventDefault(); setDropOn(true) } }}
      onDragLeave={(e) => { if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setDropOn(false) }}
      onDrop={(e) => { if (!hasFiles(e)) return; e.preventDefault(); setDropOn(false); void take(e.dataTransfer.files[0]) }}>
      <span className="text-sm font-medium">{w('hint', { label })}</span>
      <div className="sym-row">
        <div ref={wrap} className={`sym-wrap${value ? '' : ' blank'}${logo ? ' is-logo' : ''}${pic ? ' is-pic' : ''}`}>
          <input ref={box} name="symbol" className={`sym-box${isLetterSymbol(value) ? ' letter' : ''}`} maxLength={16} autoComplete="off" aria-label={label}
            value={pic ? '' : value} onChange={(e) => onChange(normalizeSymbol(e.target.value))} />
          {logo && <span className="sym-view" aria-hidden><span className="logo" data-logo={logoOf(value) !== 'tabcat' ? logoOf(value) : undefined} /></span>}
          {pic && <span className="sym-view" aria-hidden><img src={value} alt="" /></span>}
          {!value && blank && <span className="sym-default" aria-hidden>{blank}</span>}
          <span ref={pops} className="sym-pops" />
          <button type="button" className="sym-clear" title={w('remove')} aria-label={w('remove')} onClick={() => set('')}><X className="size-[11px]" /></button>
        </div>
        <Input type="search" className="emoji-search h-10" placeholder={w('search')} autoComplete="off" value={q} onChange={(e) => typed(e.target.value)} onKeyDown={onSearchKey} />
        <Button type="button" variant="outline" size="icon-lg" className="sym-upload" title={w('upload')} aria-label={w('upload')} onClick={() => file.current?.click()}><Upload /></Button>
        <input ref={file} type="file" accept="image/*" hidden onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; void take(f) }} />
      </div>
      <div className="emoji-tabs" role="tablist">
        {tabs.map(([key, Icon]) => (
          <button key={key} type="button" role="tab" data-tab={key} title={w(key)} aria-label={w(key)} aria-selected={tab === key} className={tab === key ? 'on' : undefined}
            onClick={() => choose(key)}><Icon className="size-4" /></button>
        ))}
      </div>
      <div ref={area} className="emoji-area">
        <ScrollArea ref={scroller} className="emoji-scroll">
          <div ref={grid} className="emoji-grid" role="listbox" aria-label={label}>
            {shown.items.map((e) => (
              <button key={e.unicode} type="button" role="option" aria-selected={e.unicode === value} className={e.unicode === value ? 'selected' : undefined}
                data-emoji={e.unicode} title={e.name || e.unicode} onClick={() => set(e.unicode)}
                // (Enter on a symbol (focused by the click that picked it) saves, rather than picking it again)
                onKeyDown={(ev) => { if (ev.key === 'Enter') { ev.preventDefault(); set(e.unicode); submit() } }}>
                {isPicSymbol(e.unicode) ? <img src={e.unicode} alt="" /> : isLetterSymbol(e.unicode) || isLogoSymbol(e.unicode) ? <Sym symbol={e.unicode} /> : e.unicode}
              </button>
            ))}
          </div>
        </ScrollArea>
        {shown.note && <div className="emoji-status">{shown.note}</div>}
      </div>
    </div>
  )
}
