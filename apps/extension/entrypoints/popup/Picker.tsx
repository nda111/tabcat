// The popup's "Save to" (1.x's group picker): a button showing the group or folder chosen, its symbol, name and where it is, opening
// under it (over what's below) a search field over the board's groups and folders as a tree, under their workspace › category. Arrows move, Enter picks,
// Esc closes; typing on the button searches. The list scrolls inside, sized so the popup stays within Chrome's 600px.
import { cn } from 'cn'
import { Check, ChevronDown, Folder } from 'lucide-react'
import { AnimatePresence, motion } from 'motion/react'
import { useEffect, useLayoutEffect, useMemo, useRef, useState, type KeyboardEvent } from 'react'
import { Input } from '@corecat/ui/components/input'
import { ScrollArea, type ScrollAreaHandle } from '@corecat/ui/components/scroll-area'
import { stillNow, transitions } from '@corecat/ui/motion'
import { t, type Lang } from '../../lib/i18n'
import type { Place } from '../../lib/view'

const POPUP_MAX_HEIGHT = 600 // (Chrome's most for a popup: past it, the popup itself would scroll)
const MIN_LIST = 120        // (the list's least height, however little room)
const MAX_INDENT = 4         // (deeper folders stay put, so their names keep the room)

/** A node's symbol: an emoji as text, a letter or digit as a badge, tabcat's logo, a picture; none, a group's or a folder's own */
export function Sym({ symbol, folder, className }: { symbol?: string; folder?: boolean; className?: string }) {
  const box = cn('sym inline-grid size-5 flex-none place-items-center text-[15px] leading-none', className)
  if (!symbol || (/^:[\w-]+:$/.test(symbol) && symbol !== ':tabcat:')) {
    return folder ? <span className={cn(box, 'text-muted-foreground')}><Folder className="size-4" /></span> : <span className={box} aria-hidden>{symbol ? '🐱' : '🗂️'}</span>
  }
  if (symbol === ':tabcat:') return <span className={box}><img src="/icon/32.png" alt="" className="size-4" /></span>
  if (/^data:image\//.test(symbol)) return <span className={box}><img src={symbol} alt="" className="size-4 rounded-[3px] object-contain" /></span>
  if (/^[A-Z0-9]$/.test(symbol)) return <span className={box}><span className="sym-letter bg-selected text-primary grid size-[18px] place-items-center rounded-[5px] text-[11px] font-semibold">{symbol}</span></span>
  return <span className={box}>{symbol}</span>
}

const named = (n: { symbol?: string; name: string }, withSym = true) => (withSym && n.symbol && !/^(:[\w-]+:|data:.*|[A-Z0-9])$/.test(n.symbol) ? `${n.symbol} ${n.name}` : n.name)
/** "Workspace › Category": a heading in the list */
export const headOf = (p: Place) => `${named(p.ws)} › ${named(p.cat, false)}`
/** Where it is, all the way: "Workspace › Category › Group › Folder" (without itself) */
export const pathOf = (p: Place) => [headOf(p), ...p.trail.map((n) => n.name)].join(' › ')

export function Picker({ lang, places, value, onChange }: { lang: Lang; places: Place[]; value: string; onChange: (id: string) => void }) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const [active, setActive] = useState(0)
  const root = useRef<HTMLDivElement>(null), button = useRef<HTMLButtonElement>(null), search = useRef<HTMLInputElement>(null)
  const panel = useRef<HTMLDivElement>(null), list = useRef<ScrollAreaHandle>(null), byMouse = useRef(false)
  const chosen = places.find((p) => p.node.id === value) ?? null

  // a search: what matches, by name or where it is, with where (not indented); none: the tree
  const q = query.trim().toLowerCase()
  const hits = useMemo(() => places.filter((p) => !q || `${p.node.name} ${pathOf(p)}`.toLowerCase().includes(q)), [places, q])
  useEffect(() => { setActive(Math.max(0, hits.findIndex((p) => p.node.id === value))) }, [hits, value])

  // (it lies over what's below it, down to the popup's most height: the list as tall as there's room for, measured as it opens; the
  // popup made as tall as it reaches, while it's open)
  useLayoutEffect(() => {
    if (!open || !panel.current) return
    const main = root.current!.closest('main')!, inner = panel.current.firstElementChild as HTMLElement
    const top = panel.current.getBoundingClientRect().top - main.getBoundingClientRect().top + parseFloat(getComputedStyle(inner).marginTop) + 8
    const chrome = inner.offsetHeight - list.current!.element.parentElement!.offsetHeight
    const bottom = parseFloat(getComputedStyle(main).paddingBottom)
    panel.current.style.setProperty('--list-max', `${Math.max(MIN_LIST, Math.floor(POPUP_MAX_HEIGHT - top - chrome - bottom) - 1)}px`)
    search.current?.focus()
  }, [open])
  useLayoutEffect(() => {
    if (!open || !panel.current) return
    const main = root.current!.closest('main')!, inner = panel.current.firstElementChild as HTMLElement
    const top = panel.current.getBoundingClientRect().top - main.getBoundingClientRect().top + parseFloat(getComputedStyle(inner).marginTop) + 8
    main.style.minHeight = `${Math.ceil(top + inner.offsetHeight + parseFloat(getComputedStyle(main).paddingBottom))}px`
  }, [open, hits.length])
  const unstretch = () => { const main = root.current?.closest('main'); if (main) main.style.minHeight = '' }
  // the one moved to by keys, kept in sight (not under the mouse: the list would jump)
  useEffect(() => {
    if (!open || byMouse.current) return
    list.current?.element.querySelector(`[data-index="${active}"]`)?.scrollIntoView({ block: 'nearest' })
  }, [active, open])
  // (a click anywhere else shuts it)
  useEffect(() => {
    if (!open) return
    const away = (e: PointerEvent) => { if (!root.current?.contains(e.target as Node)) setOpen(false) }
    document.addEventListener('pointerdown', away)
    return () => document.removeEventListener('pointerdown', away)
  }, [open])

  const show = (start = '') => { setQuery(start); setOpen(true) }
  const shut = (focus = true) => { setOpen(false); if (focus) button.current?.focus() }
  const pick = (p: Place) => { onChange(p.node.id); shut() }
  const move = (to: number) => { byMouse.current = false; setActive(Math.max(0, Math.min(hits.length - 1, to))) }
  const keys = (e: KeyboardEvent) => {
    const k = e.key
    if (k === 'ArrowDown' || k === 'ArrowUp') { e.preventDefault(); move(active + (k === 'ArrowDown' ? 1 : -1)) }
    else if (k === 'PageDown' || k === 'PageUp') { e.preventDefault(); move(active + (k === 'PageDown' ? 8 : -8)) }
    else if (k === 'Enter') { e.preventDefault(); const p = hits[active]; if (p) pick(p) }
    // (Esc shuts the list, not the popup)
    else if (k === 'Escape') { e.preventDefault(); e.stopPropagation(); shut() }
    else if (k === 'Tab') shut(false)
  }
  const onButtonKey = (e: KeyboardEvent) => {
    if (!places.length) return
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); show() }
    // (typing on it: a search for that)
    else if (e.key.length === 1 && e.key !== ' ' && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); show(e.key) }
  }

  let head = ''
  return (
    <div ref={root} className="picker relative flex flex-col">
      <button
        ref={button} type="button" id="target-btn" aria-haspopup="listbox" aria-expanded={open} aria-label={`${t(lang, 'saveTo')}: ${chosen ? chosen.node.name : t(lang, 'inboxNew')}`}
        disabled={!places.length} onClick={() => (open ? shut() : show())} onKeyDown={onButtonKey}
        className="picker-btn border-input bg-card hover:border-primary/45 hover:bg-selected/40 aria-expanded:border-primary aria-expanded:bg-selected/60 focus-visible:ring-ring/50 flex w-full min-w-0 items-center gap-2 rounded-md border px-2 py-1.5 text-left shadow-xs transition-colors duration-200 outline-none focus-visible:ring-3 disabled:cursor-default disabled:opacity-70"
      >
        {chosen ? <Sym symbol={chosen.node.symbol} folder={chosen.node.type === 'folder'} /> : <Sym symbol="📥" />}
        <span className="flex min-w-0 flex-1 flex-col">
          <span id="target-name" className="truncate text-sm font-medium" title={chosen?.node.name}>{chosen ? chosen.node.name : t(lang, 'inboxNew')}</span>
          <span id="target-path" className="text-muted-foreground truncate text-xs" title={chosen ? pathOf(chosen) : undefined}>{chosen ? pathOf(chosen) : t(lang, 'newGroupNote')}</span>
        </span>
        <ChevronDown className={cn('text-muted-foreground ease-out-soft size-4 shrink-0 transition-[rotate,color] duration-200', open && 'text-primary rotate-180')} />
      </button>
      <AnimatePresence initial={false} onExitComplete={unstretch}>
        {open && (
          <motion.div
            ref={panel} key="panel" id="target-panel" className="absolute -inset-x-1 top-full z-20 overflow-hidden px-1 pb-2"
            initial={{ height: 0, opacity: 0 }} animate={{ height: 'auto', opacity: 1 }} exit={{ height: 0, opacity: 0 }}
            transition={stillNow() ? { duration: 0 } : { ...transitions.panel, duration: 0.26 }}
          >
            <div className="bg-popover mt-1 flex flex-col overflow-hidden rounded-md border shadow-lg">
              <Input
                ref={search} id="target-search" type="text" role="searchbox" enterKeyHint="go" autoComplete="off" spellCheck={false} placeholder={t(lang, 'searchTargets')} aria-label={t(lang, 'searchTargets')}
                aria-controls="target-list" aria-activedescendant={hits[active] ? `target-${hits[active].node.id}` : undefined}
                value={query} onChange={(e) => setQuery(e.target.value)} onKeyDown={keys}
                className="h-8 rounded-none border-0 border-b px-2.5 text-sm shadow-none focus-visible:ring-0 dark:bg-transparent"
              />
              <ScrollArea ref={list} className="max-h-(--list-max)" slim settle={q}>
                <div id="target-list" role="listbox" aria-label={t(lang, 'saveTo')} className="flex flex-col p-1" onPointerMove={() => { byMouse.current = true }}>
                  {hits.map((p, i) => {
                    const h = headOf(p), first = h !== head
                    head = h
                    const selected = p.node.id === value, folder = p.node.type === 'folder'
                    return [
                      first && <div key={`h:${p.cat.id}`} className="picker-head text-muted-foreground truncate px-1.5 pt-2 pb-0.5 text-[11px] font-medium first:pt-1" title={h}>{h}</div>,
                      <div
                        key={p.node.id} id={`target-${p.node.id}`} role="option" aria-selected={selected} data-index={i} data-id={p.node.id}
                        title={[...p.trail.map((n) => n.name), p.node.name].join(' › ')}
                        onPointerEnter={() => { byMouse.current = true; setActive(i) }} onClick={() => pick(p)}
                        style={{ paddingLeft: 6 + (q ? 0 : Math.min(p.trail.length, MAX_INDENT) * 14) }}
                        className={cn('picker-item flex min-w-0 cursor-default items-center gap-2 rounded-sm py-1 pr-1.5 text-sm transition-colors duration-150',
                          i === active && 'bg-accent', selected && 'text-primary font-medium', folder && 'text-[13px]')}
                      >
                        <Sym symbol={p.node.symbol} folder={folder} />
                        <span className="name min-w-0 flex-[0_1_auto] truncate">{p.node.name}</span>
                        {q && p.trail.length > 0 && <span className="where text-muted-foreground min-w-[38%] flex-1 truncate text-xs font-normal">{p.trail.map((n) => n.name).join(' › ')}</span>}
                        {selected && <Check className="ml-auto size-4 shrink-0" />}
                      </div>,
                    ]
                  })}
                  {!hits.length && <div className="picker-empty text-muted-foreground p-2 text-center text-sm">{t(lang, 'noTargets')}</div>}
                </div>
              </ScrollArea>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
