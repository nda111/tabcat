// The search dock at the bottom centre of the board (1.x's "search" in app.js): a round magnifier that grows into a field; the results
// in a card above it, links first, then workspaces, categories, groups and folders. ↑/↓ move, Enter opens a link (Ctrl+Enter in a
// background tab, Shift+Enter in a new window) or reveals the rest, Esc or a click elsewhere closes. Ctrl+F (⌘F) or '/' opens (and Ctrl+K
// when askcat isn't here).
//
// askcat (ui/Ask.tsx: corecat's command window, the cat at the bottom right): with askcat on the server, the results end with "Ask
// askcat about these", the window opened about the links found (a picked scope). Ctrl+K is the window's: the search keeps Ctrl+F and '/'.
import { useEffect, useLayoutEffect, useMemo, useRef, useState, useSyncExternalStore, type ReactNode } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { Folder as FolderIcon, Search as SearchIcon } from 'lucide-react'
import { pop, stillNow } from '@corecat/ui/motion'
import { AskcatMark, openCommand } from '@corecat/ui/ask'
import { children, locate, type Doc, type Folder, type Group, type Kind, type Link, type Node } from '../data/model'
import { change } from '../data/store'
import { useAskcat, linksScope } from './Ask'
import { words } from '../i18n'
import { useDoc } from './doc'
import { Favicon } from './Favicon'
import { letters, matchIn, findLetters } from './hangul'
import { bringCard } from './near'
import { openLinks } from './open'
import { getUi, setUi, useNarrow } from './state'
import { Scrolls } from './scrolls'
import { Sym } from './Symbol'
import { isPicSymbol } from './text'
import './search.css'

const w = words({
  aria: 'Search (Ctrl+F)', placeholder: 'Search links, groups, folders, notes…',
  links: 'Links · {n}', containers: 'Workspaces, groups & folders · {n}', none: 'No results.',
  foot: '↑↓ move · Enter open · Ctrl+Enter background tab · Esc close',
  workspace: 'Workspace', category: 'Category', group: 'Group', folder: 'Folder', link: 'Link',
  ask: 'Ask askcat about these', askOne: 'Ask askcat about this',
}, {
  aria: '검색 (Ctrl+F)', placeholder: '링크, 그룹, 폴더, 노트 검색…',
  links: '링크 · {n}', containers: '워크스페이스, 그룹, 폴더 · {n}', none: '결과가 없습니다.',
  foot: '↑↓ 이동 · Enter 열기 · Ctrl+Enter 백그라운드 탭 · Esc 닫기',
  workspace: '워크스페이스', category: '카테고리', group: '그룹', folder: '폴더', link: '링크',
  ask: '이 링크들에 대해 askcat에게 묻기', askOne: '이 링크에 대해 askcat에게 묻기',
})

const CAP = 100 // results shown in each section (the count says how many there are)
const ROUND = 48 // the closed dock: a circle this wide (as 1.x's)
// 1.x's dock (app.css .search-dock): it springs open, a little past its width and rise before settling; it glides shut without
// undershooting (that would clip the magnifier), and then squishes once. corecat's motion has no curve that overshoots yet: these
// are 1.x's own, until it has (proposed in .claude/tasks/20_v2_motion_result.md)
const SPRINGS_OPEN = { duration: 0.32, ease: [0.34, 1.45, 0.55, 1] } as const
const GLIDES_SHUT = { duration: 0.24, ease: [0.3, 0.8, 0.4, 1] } as const
const SQUISH: Keyframe[] = [{ scale: '1' }, { scale: '.86 1.08', offset: 0.35 }, { scale: '1.06 .96', offset: 0.65 }, { scale: '1' }]

/* ---------- finding ---------- */

type Letters = ReturnType<typeof letters>
type Entry = { n: Node; anc: Node[]; path: string; name: Letters; rest: { l: Letters; text: string }[] }
type Hit = { e: Entry; score: number }

// Everything searchable, taken apart into letters once per doc (a keystroke then only compares)
function indexOf(doc: Doc): Entry[] {
  const out: Entry[] = []
  const rec = (list: Node[], anc: Node[]) => {
    for (const n of list) {
      // (a name: matched loosely too; long text (addresses, notes, descriptions) only as typed: loosely, it'd match nearly anything)
      const rest = (n.type === 'link' ? [n.url, n.description] : [n.note, n.description]).filter((x): x is string => typeof x === 'string' && !!x)
      out.push({ n, anc, path: anc.map((a) => (a as { name: string }).name).join(' › '), name: letters(n.name), rest: rest.map((text) => ({ l: letters(text), text })) })
      const c = children(n)
      if (c) rec(c, [...anc, n])
    }
  }
  rec(doc.workspaces, [])
  return out
}

function find(index: Entry[], q: string) {
  const b = letters(q).out
  const links: Hit[] = [], containers: Hit[] = []
  for (const e of index) {
    let score = matchIn(e.name, e.n.name, b)?.score ?? Infinity
    for (const r of e.rest) score = Math.min(score, matchIn(r.l, r.text, b, false)?.score ?? Infinity)
    if (score === Infinity) continue
    ;(e.n.type === 'link' ? links : containers).push({ e, score })
  }
  links.sort((x, y) => x.score - y.score)
  containers.sort((x, y) => x.score - y.score)
  return { links, containers }
}

/** `text` with what `q` matched marked (`loose`: letters in order with others between, Korean by initials, as names are matched) */
export function highlight(text: string, q: string, loose = false): ReactNode {
  if (!q) return text
  const out: ReactNode[] = []
  let i = 0
  for (const [j, k] of findLetters(text, q, loose)) {
    out.push(text.slice(i, j), <mark key={j}>{text.slice(j, k)}</mark>)
    i = k
  }
  out.push(text.slice(i))
  return out
}

/* ---------- what a result does ---------- */

function icon(n: Node) {
  const symbol = (n as { symbol?: string }).symbol
  if (symbol) return isPicSymbol(symbol) ? <img className="fav" alt="" src={symbol} /> : <Sym symbol={symbol} />
  if (n.type === 'link') return <Favicon url={n.url} icon={n.icon} />
  if (n.type === 'folder') return <span className="sym sym-icon"><FolderIcon className="size-[15px]" /></span>
  return <Sym symbol={({ workspace: '🗃️', category: '🏷️', group: '🗂️' } as Record<string, string>)[n.type]!} />
}

const reduced = stillNow

/** Shows a workspace, category, group or folder where it is: its workspace and category open, what it's folded inside unfolded, scrolled
 *  to and flashed briefly */
export function reveal(n: Node, anc: Node[]) {
  const ws = n.type === 'workspace' ? n : anc[0]
  const cat = n.type === 'category' ? n : anc[1]
  if (!ws) return
  const ui = getUi()
  setUi({ workspace: ws.id, ...(cat && { categories: { ...ui.categories, [ws.id]: cat.id } }) })
  if (n.type !== 'group' && n.type !== 'folder' && n.type !== 'link') return
  const folded = anc.filter((a): a is Group | Folder => (a.type === 'group' || a.type === 'folder') && a.collapsed).map((a) => a.id)
  if (folded.length) void change((d) => { for (const id of folded) { const r = locate(d, id); if (r) (r.node as Group | Folder).collapsed = false } }, { by: 'view' })
  const sel = n.type === 'group' ? `.tc-group[data-id="${CSS.escape(n.id)}"]` : `.item[data-id="${CSS.escape(n.id)}"]`
  const card = n.type !== 'group' && anc.find((a) => a.type === 'group')?.id
  let tries = 0
  const look = () => {
    if (card) bringCard(card) // (out of sight, its rows may not be in the page)
    const el = document.querySelector<HTMLElement>(sel)
    if (!el) { if (++tries < 60) requestAnimationFrame(look); return }
    el.scrollIntoView({ block: 'center', behavior: reduced() ? 'auto' : 'smooth' })
    el.classList.remove('corecat-flash') // (a card flashed a moment ago: again from the start)
    void el.offsetWidth
    el.classList.add('corecat-flash')
    const done = (e: AnimationEvent) => { if (e.target === el) { el.classList.remove('corecat-flash'); el.removeEventListener('animationend', done) } }
    el.addEventListener('animationend', done)
  }
  requestAnimationFrame(look)
}

function act(n: Node, anc: Node[], keys: { ctrlKey?: boolean; metaKey?: boolean; shiftKey?: boolean }) {
  if (n.type !== 'link') return reveal(n, anc)
  if (keys.shiftKey) openLinks([n.url], { newWindow: true })
  else openLinks([n.url], { active: !(keys.ctrlKey || keys.metaKey) })
}

/* ---------- the dock ---------- */

// Whether it's open, for the phone's Back (App: closes it first) (one dock at a time)
let searching = false, shut: () => void = () => {}, showFor: (text: string) => void = () => {}
const heard = new Set<() => void>()
const tellSearching = (on: boolean) => { if (on !== searching) { searching = on; heard.forEach((f) => f()) } }
export const useSearching = () => useSyncExternalStore((f) => { heard.add(f); return () => void heard.delete(f) }, () => searching)
export const closeSearch = () => shut()
/** The dock opened with these words, its results shown (askcat's page_search: ui/views.ts) */
export const showSearch = (text: string) => showFor(text)
/** How many links and places these words find, as the dock would show them */
export function searchCount(doc: Doc, text: string) {
  const f = find(indexOf(doc), text.trim().toLowerCase())
  return { links: f.links.length, places: f.containers.length }
}

/** On a phone: how much of the page the on-screen keyboard covers (the layout's bottom under it), and how tall what's left to see is.
 *  The dock stands on the keyboard, its results fitting above, so nothing has to scroll to show the field. */
function useKeyboard(on: boolean) {
  const [kb, setKb] = useState({ under: 0, seen: 0 })
  useEffect(() => {
    const vv = window.visualViewport
    if (!on || !vv) { setKb({ under: 0, seen: 0 }); return }
    const look = () => setKb({ under: Math.max(0, Math.round(window.innerHeight - vv.height - vv.offsetTop)), seen: Math.round(vv.height) })
    look()
    vv.addEventListener('resize', look); vv.addEventListener('scroll', look)
    return () => { vv.removeEventListener('resize', look); vv.removeEventListener('scroll', look) }
  }, [on])
  return kb
}

export function SearchDock() {
  const doc = useDoc()
  const narrow = useNarrow()
  const [open, setOpen] = useState(false)
  const [text, setText] = useState('')
  const [hit, setHit] = useState(0)
  const [room, setRoom] = useState(0) // how wide the board is (the field grows to fit it)
  const askable = useAskcat()
  const askHere = useRef(askable)
  askHere.current = askable
  const dock = useRef<HTMLDivElement>(null)
  const field = useRef<HTMLLabelElement>(null)
  const openNow = useRef(false)
  const input = useRef<HTMLInputElement>(null)
  const rows = useRef<(HTMLDivElement | null)[]>([])
  const scrollTo = useRef(false)
  const q = text.trim().toLowerCase()
  openNow.current = open

  useLayoutEffect(() => {
    const host = dock.current?.parentElement
    if (!host) return
    const ro = new ResizeObserver(() => setRoom(host.clientWidth))
    ro.observe(host)
    setRoom(host.clientWidth)
    return () => ro.disconnect()
  }, [])

  const index = useMemo(() => (open ? indexOf(doc) : null), [doc, open])
  const found = useMemo(() => (index && q ? find(index, q) : null), [index, q])
  const shown = useMemo(() => found && [...found.links.slice(0, CAP), ...found.containers.slice(0, CAP)], [found])
  const count = shown?.length ?? 0
  const at = count ? ((hit % count) + count) % count : -1
  useEffect(() => setHit(0), [q])
  useEffect(() => {
    if (!scrollTo.current) return
    scrollTo.current = false
    rows.current[at]?.scrollIntoView({ block: 'nearest' })
  }, [at])

  const close = () => { setOpen(false); setText(''); input.current?.blur() }
  const askAbout = () => {
    const scope = linksScope(text.trim(), (found?.links ?? []).map((h) => h.e.n as Link))
    close()
    openCommand({ scope })
  }
  useEffect(() => { shut = close; showFor = (t) => { setOpen(true); setText(t) }; tellSearching(open) })
  useEffect(() => () => tellSearching(false), [])
  const openIt = () => { setOpen(true); input.current?.focus(); input.current?.select() }

  // Ctrl+F / ⌘F (or K): this search, not the browser's; '/' when not typing
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (document.querySelector('[role=dialog], dialog[open]')) return
      const typing = (e.target as Element | null)?.closest?.('input, textarea, select, [contenteditable=""], [contenteditable=true]')
      const key = e.key.toLowerCase()
      // (Ctrl+K: askcat's window when it's here (ui/Ask.tsx), else the search's, as before askcat)
      if ((e.ctrlKey || e.metaKey) && !e.altKey && (key === 'f' || (key === 'k' && !askHere.current))) { e.preventDefault(); openIt() }
      else if (e.key === '/' && !typing && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); openIt() }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  const choose = (i: number, keys: { ctrlKey?: boolean; metaKey?: boolean; shiftKey?: boolean }) => {
    const h = shown?.[i]
    if (!h) return
    close()
    act(h.e.n, h.e.anc, keys)
  }
  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); if (count) { scrollTo.current = true; setHit(at + (e.key === 'ArrowDown' ? 1 : -1)) } }
    else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close() }
    else if (e.key === 'Enter' && !e.nativeEvent.isComposing) { e.preventDefault(); choose(at, e) }
  }

  const row = (h: Hit, i: number) => {
    const n = h.e.n
    const name = (n as { name?: string }).name || ''
    const sub = n.type === 'link'
      ? <>{h.e.path}{h.e.path && ' · '}{highlight(n.url, q)}</>
      : <>{w(n.type as Exclude<Kind, 'link'>)}{h.e.path && ` · ${h.e.path}`}</>
    return (
      <div key={n.id} ref={(el) => { rows.current[i] = el }} className={`search-hit${i === at ? ' active' : ''}`} data-id={n.id} role="option" aria-selected={i === at}
        onMouseMove={() => { if (i !== at) setHit(i) }} onClick={(e) => choose(i, e)}>
        <span className="search-icon">{icon(n)}</span>
        <span className="search-text">
          <span className="name">{highlight(name || (n as Link).url || '', q, !!name)}</span>
          <span className="path">{sub}</span>
        </span>
      </div>
    )
  }

  const kb = useKeyboard(open && narrow)
  const wide = narrow ? room - 24 : Math.min(600, room - 36)
  const rise = open ? (narrow ? 12 + kb.under : 44) : narrow ? 20 : 28
  // (the results above the field, within what the keyboard leaves: the field, its gap, a little room at the top)
  const roomAbove = narrow && kb.under ? Math.max(120, Math.min(kb.seen * 0.55, kb.seen - 12 - 48 - 8 - 56)) : undefined
  const nLinks = found ? Math.min(found.links.length, CAP) : 0
  return (
    <motion.div ref={dock} className={`search-dock${open ? ' open' : ''}${narrow ? ' narrow' : ''}`} data-search={open ? 'open' : undefined}
      initial={false} animate={{ width: open && room ? Math.max(ROUND, wide) : ROUND, bottom: rise }}
      transition={open ? SPRINGS_OPEN : GLIDES_SHUT}
      onAnimationComplete={() => { if (!openNow.current && !reduced()) field.current?.animate(SQUISH, { duration: 300, easing: 'ease-out' }) }}>
      <AnimatePresence>
        {open && found && (
          <motion.div key="results" className="search-results" role="listbox" style={roomAbove ? { maxHeight: roomAbove } : undefined} variants={pop} initial="hidden" animate="shown" exit="gone"
            onPointerDown={(e) => e.preventDefault() /* (keeps the field focused while a result is clicked) */}>
            <Scrolls className="search-scroll"><div className="search-in">
            {!count && <p className="search-empty">{w('none')}</p>}
            {!!found.links.length && <h4>{w('links', { n: found.links.length })}</h4>}
            {shown!.slice(0, nLinks).map((h, i) => row(h, i))}
            {askable && !!found.links.length && (
              <button type="button" className="search-ask corecat-ask" onClick={askAbout}>
                <AskcatMark className="size-[16px] flex-none" />{w(found.links.length === 1 ? 'askOne' : 'ask')}
              </button>
            )}
            {!!found.containers.length && <h4>{w('containers', { n: found.containers.length })}</h4>}
            {shown!.slice(nLinks).map((h, i) => row(h, nLinks + i))}
            <div className="search-foot">{w('foot')}</div>
            </div></Scrolls>
          </motion.div>
        )}
      </AnimatePresence>
      <label ref={field} className="search-field" aria-label={w('aria')}>
        <SearchIcon className="size-[19px] flex-none" aria-hidden />
        <input ref={input} type="search" className="search-input" placeholder={w('placeholder')} autoComplete="off" spellCheck={false}
          value={text} onChange={(e) => setText(e.target.value)} onKeyDown={onKeyDown}
          onFocus={() => setOpen(true)} onBlur={() => { setOpen(false); setText('') } /* (focus gone: back to the magnifier) */} />
      </label>
    </motion.div>
  )
}
