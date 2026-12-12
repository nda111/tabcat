// tabcat's own scrolling everywhere (1.x's scroll-feel, now corecat's lib/scroll-feel and ScrollArea): give at the ends, and a slim
// bar of its own over what scrolls, never the browser's. Dialogs scroll with give and no bar at all, as 1.x's did; lists and panels
// have the slim bar.
import { useEffect, useRef, type ComponentProps, type KeyboardEvent, type ReactNode, type RefObject } from 'react'
import { DialogContent } from '@corecat/ui/components/dialog'
import { ScrollArea, type ScrollAreaHandle } from '@corecat/ui/components/scroll-area'
import { scrollFeel } from '@corecat/ui/lib/scroll-feel'
import { stillNow } from '@corecat/ui/motion'
import './scrolls.css'

/**
 * corecat's DialogContent, scrolling inside when taller than the window (with give, no bar): what's in it is in a ScrollArea, the
 * dialog's box (its padding and gap moved in, `.dlg-body`) only clipping it. The browser's own bar never shows on it, closing included.
 * The arrow keys, PageUp/PageDown, Home and End scroll it (not in a field, nor where something in it takes them, as a menu does),
 * focus anywhere in the dialog, as a page would (as corecat's scroll-feel does them for a list it's given keys for).
 */
export function ScrollingDialogContent({ className, children, onKeyDown, ...props }: ComponentProps<typeof DialogContent>) {
  const area = useRef<ScrollAreaHandle>(null)
  const keys = (e: KeyboardEvent<HTMLDivElement>) => {
    onKeyDown?.(e)
    const { element: el, feel } = area.current ?? {}
    if (e.defaultPrevented || !el || !feel || e.ctrlKey || e.metaKey || e.altKey) return
    if ((e.target as Element).closest('input, textarea, select, [contenteditable=""], [contenteditable=true], [role=menu], [role=listbox], [role=radiogroup], [role=slider], [role=tablist]')) return
    const seen = el.clientHeight, room = el.scrollHeight - seen, at = el.scrollTop
    const by = ({ ArrowUp: -60, ArrowDown: 60, PageUp: -seen * 0.9, PageDown: seen * 0.9, Home: -Infinity, End: Infinity } as Record<string, number>)[e.key]
    if (!by || room <= 1) return
    e.preventDefault()
    const end = by < 0 ? -1 : 1
    if (by < 0 ? at <= 0 : at >= room - 1) feel.bounce(end)
    else if (by < 0 ? at + by <= 0 : at + by >= room) feel.toEnd(end)
    else el.scrollBy({ top: by, behavior: e.repeat || stillNow() ? 'instant' : 'smooth' })
  }
  return (
    <DialogContent className={`dlg-scrolls${className ? ` ${className}` : ''}`} onKeyDown={keys} {...props}>
      <ScrollArea ref={area} bar={false} className="dlg-scroll"><div className="dlg-body">{children}</div></ScrollArea>
    </DialogContent>
  )
}

/** A list that scrolls (as tall as what's in it, up to its CSS max-height), with give and the slim bar */
export function Scrolls({ className, children }: { className?: string; children: ReactNode }) {
  return <ScrollArea slim className={className}>{children}</ScrollArea>
}

/** The slim bar for useScrollFeel, put in the parent of what scrolls (the parent clips it: position relative, overflow hidden) */
export function Thumb({ ref }: { ref: RefObject<HTMLDivElement | null> }) {
  return <div ref={ref} className="corecat-thumb" hidden><div /></div>
}

/**
 * Give and the slim bar on an element that must stay the one that scrolls (what's dragged over it scrolls it, say). Its content in one
 * box (its only child), whose size tells the bar when the content changes.
 */
export function useScrollFeel(el: RefObject<HTMLElement | null>, thumb: RefObject<HTMLElement | null>) {
  useEffect(() => {
    if (!el.current || !thumb.current) return
    const feel = scrollFeel(el.current, thumb.current, { keys: false })
    return () => feel.destroy()
  }, [])
}
