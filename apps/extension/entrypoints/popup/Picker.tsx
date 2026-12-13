// The popup's "Save to" (1.x's group picker), on corecat's TreePicker: a button showing the group or folder chosen, its symbol, name and
// where it is, opening under it (over what's below) a search field over the board's groups and folders as a tree, under their
// workspace › category. The list scrolls inside, sized so the popup stays within Chrome's 600px; the popup grows to hold it while open.
import { cn } from 'cn'
import { Folder } from 'lucide-react'
import { useMemo } from 'react'
import { TreePicker, type TreeItem } from '@corecat/ui/components/tree-picker'
import { t, type Lang } from '../../lib/i18n'
import type { Place } from '../../lib/view'

const POPUP_MAX_HEIGHT = 600 // (Chrome's most for a popup: past it, the popup itself would scroll)
const MIN_LIST = 120        // (the list's least height, however little room)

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

/** From the popup's top to the list's panel's, and the room under it (the panel's own pb-2) */
const topOf = (main: HTMLElement, panel: HTMLElement, inner: HTMLElement) =>
  panel.getBoundingClientRect().top - main.getBoundingClientRect().top + parseFloat(getComputedStyle(inner).marginTop) + 8
const mainOf = (panel: HTMLElement) => panel.closest('main')!

/** The list as tall as there's room for under it, down to the popup's most height (measured as it opens) */
function listMax(panel: HTMLElement) {
  const main = mainOf(panel), inner = panel.firstElementChild as HTMLElement
  const chrome = inner.offsetHeight - inner.querySelector('[data-scroller]')!.parentElement!.offsetHeight
  const bottom = parseFloat(getComputedStyle(main).paddingBottom)
  return `${Math.max(MIN_LIST, Math.floor(POPUP_MAX_HEIGHT - topOf(main, panel, inner) - chrome - bottom) - 1)}px`
}

export function Picker({ lang, places, value, onChange }: { lang: Lang; places: Place[]; value: string; onChange: (id: string) => void }) {
  const items = useMemo(() => places.map((p): TreeItem => ({
    value: p.node.id, label: p.node.name, icon: <Sym symbol={p.node.symbol} folder={p.node.type === 'folder'} />,
    heading: headOf(p), trail: p.trail.map((n) => n.name), small: p.node.type === 'folder',
  })), [places])

  // (the popup made as tall as the panel reaches while it's open, so it isn't cut: TreePicker tells of each list it draws, before the
  // frame, as it opens and on each search; null when it's shut for good)
  const laidOut = (panel: HTMLElement | null) => {
    const main = panel ? mainOf(panel) : document.querySelector('main')
    if (!main) return
    if (!panel) { main.style.minHeight = ''; return }
    const inner = panel.firstElementChild as HTMLElement
    main.style.minHeight = `${Math.ceil(topOf(main, panel, inner) + inner.offsetHeight + parseFloat(getComputedStyle(main).paddingBottom))}px`
  }

  return (
    <TreePicker
      id="target-btn" className="picker" label={t(lang, 'saveTo')} items={items} value={value || null} onChange={onChange}
      text={{ search: t(lang, 'searchTargets'), empty: t(lang, 'noTargets'), none: t(lang, 'inboxNew'), noneHint: t(lang, 'newGroupNote'), noneIcon: <Sym symbol="📥" /> }}
      listMax={listMax} onLaidOut={laidOut}
    />
  )
}
