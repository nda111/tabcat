// The open tabs panel (1.x's #tabs-panel), between the sidebar and the board, with the extension: the browser's windows (this one
// first), each folding, with its tabs. A tab clicked: gone to; Ctrl (Command)-clicked: picked, Shift: picked up to it; a box dragged
// over empty space picks what it covers. Dragged (the tabs themselves, see-through): moved among the windows, or onto the board
// (saved there: the board's part). Board things dragged here open here. Right-click: what can be done to the tab, or the picked ones. Shut, it's a narrow rail of icons,
// folding there and back as 1.x's (corecat's lib/fold): its words fade, its buttons, window heads and tabs glide to their places in the rail.
import { Fragment, useEffect, useLayoutEffect, useRef, useState, type CSSProperties, type PointerEvent as ReactPointerEvent } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { AppWindow, ChevronDown, CopyMinus, Moon, Save, Sun, Trash2, X } from 'lucide-react'
import { ActionMenu, type MenuItem } from '@corecat/ui/components/action-menu'
import { transitions } from '@corecat/ui/motion'
import { isTyping } from '@corecat/ui/lib/keys'
import * as ext from '../ext'
import { words } from '../i18n'
import * as T from '../data/tabs'
import { current } from '../data/store'
import { slot } from '@corecat/ui/lib/drag'
import { drawBox } from './selection'
import { meets } from '@corecat/ui/lib/marquee'
import { drag, type Drop } from './boardDrag'
import { confirmDialog } from './Confirm'
import { DeviceTabs } from './DeviceTabs'
import { Favicon, tipIcon } from './Favicon'
import { useLang } from './lang'
import { Thumb, useScrollFeel } from './scrolls'
import { getUi, setUi, useUi } from './state'
import { fold as foldPanel, foldingNow } from '@corecat/ui/lib/fold'
import './tabs.css'

const w = words({
  title: 'Open tabs', expand: 'Expand open tabs', collapse: 'Collapse open tabs',
  saveThis: 'Save this window', save: 'Save window', suspend: 'Suspend other tabs', suspendShort: 'Suspend', dedupe: 'Close duplicate tabs', dedupeShort: 'Dedupe',
  windowsOne: '{n} window', windowsMany: '{n} windows', tabsOne: '{n} tab', tabsMany: '{n} tabs', asleep: '{n} suspended', dupesOne: '{n} duplicate', dupesMany: '{n} duplicates',
  this: 'This window', other: 'The other window', nth: 'Other window {n}', close: 'Close window', fold: 'Collapse', unfold: 'Expand',
  closeThis: 'Close this window?', closeOther: 'Close the other window?', closeNth: 'Close other window {n}?',
  alsoTabsOne: 'This also closes its {n} tab.', alsoTabsMany: 'This also closes its {n} tabs.', alsoDash: 'This also closes this dashboard.',
  alsoBothOne: 'This also closes its {n} tab and this dashboard.', alsoBothMany: 'This also closes its {n} tabs and this dashboard.',
  suspended: 'Suspended', saveTab: 'Save tab', closeTab: 'Close tab', wake: 'Resume',
  saveToOne: 'Save tab to “{name}”', saveToMany: 'Save {n} tabs to “{name}”', suspendOne: 'Suspend tab', suspendMany: 'Suspend {n} tabs',
  wakeOne: 'Resume tab', wakeMany: 'Resume {n} tabs', moveWindow: 'Move to a new window', clearSel: 'Clear selection', closeOne: 'Close tab', closeMany: 'Close {n} tabs',
}, {
  title: '열린 탭', expand: '열린 탭 펼치기', collapse: '열린 탭 접기',
  saveThis: '이 창 저장하기', save: '창 저장하기', suspend: '다른 탭 재우기', suspendShort: '재우기', dedupe: '중복 탭 닫기', dedupeShort: '중복 정리',
  windowsOne: '창 {n}개', windowsMany: '창 {n}개', tabsOne: '탭 {n}개', tabsMany: '탭 {n}개', asleep: '{n}개 잠듦', dupesOne: '중복 {n}개', dupesMany: '중복 {n}개',
  this: '이 창', other: '다른 창', nth: '다른 창 {n}', close: '창 닫기', fold: '접기', unfold: '펼치기',
  closeThis: '이 창을 닫을까요?', closeOther: '다른 창을 닫을까요?', closeNth: '다른 창 {n}을 닫을까요?',
  alsoTabsOne: '창에 있는 탭 {n}개도 함께 닫혀요.', alsoTabsMany: '창에 있는 탭 {n}개도 함께 닫혀요.', alsoDash: '이 대시보드도 함께 닫혀요.',
  alsoBothOne: '창에 있는 탭 {n}개와 이 대시보드도 함께 닫혀요.', alsoBothMany: '창에 있는 탭 {n}개와 이 대시보드도 함께 닫혀요.',
  suspended: '잠듦', saveTab: '탭 저장하기', closeTab: '탭 닫기', wake: '깨우기',
  saveToOne: '탭을 “{name}”에 저장하기', saveToMany: '탭 {n}개를 “{name}”에 저장하기', suspendOne: '탭 재우기', suspendMany: '탭 {n}개 재우기',
  wakeOne: '탭 깨우기', wakeMany: '탭 {n}개 깨우기', moveWindow: '새 창으로 옮기기', clearSel: '선택 해제', closeOne: '탭 닫기', closeMany: '탭 {n}개 닫기',
})
type Word = Parameters<typeof w>[0]
const many = (one: Word, other: Word, n: number, vars: Record<string, string | number> = {}) => w(n === 1 ? one : other, { n, ...vars })

// the same rules as the extension's: what Suspend would unload, what Dedupe would close
const canSuspend = (t: T.OpenTab) => !t.active && !t.discarded && !t.pinned && !t.audible && /^https?:/.test(t.url)
function dupes(tabs: T.OpenTab[]) {
  const seen = new Set<string>()
  let n = 0
  for (const t of tabs) { const k = t.url.replace(/#.*$/, ''); if (k && seen.has(k)) n++; else seen.add(k) }
  return n
}
// 1.x's windows icon (two windows over a third)
const WindowsIcon = () => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
    <path d="M5.5 14H3a2 2 0 0 1-2-2V3a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v2.5" /><path d="M10 18.5H7.5a2 2 0 0 1-2-2v-9a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2V10" /><rect x="10" y="10" width="13" height="13" rx="2" />
  </svg>
)
/** What glides as the panel folds to its rail and opens again (1.x's PANEL_FLIP) */
const TABS_FLIP = '#tabs-toggle, .panel-actions .btn, .win-head, .tab-row'
/** The panel's width, open (tabs.css) */
const WIDE = 290

/**
 * The account's other browsers' part as the panel folds and opens (1.x's devsAcross; the rail hasn't it): shutting, a copy of it fades
 * where it was; opening, it fades in once the panel is wide again, held at its width meanwhile so nothing in it rewraps.
 */
function devsAcross(panel: HTMLElement, shutting: boolean) {
  const devs = panel.querySelector<HTMLElement>('.devs:not(.devs-ghost)')
  if (!devs?.childElementCount) return
  if (shutting) {
    const ghost = devs.cloneNode(true) as HTMLElement
    ghost.classList.add('devs-ghost')
    ghost.removeAttribute('id')
    Object.assign(ghost.style, { position: 'absolute', left: `${devs.offsetLeft}px`, top: `${devs.offsetTop}px`, width: `${devs.offsetWidth}px`, margin: '0', pointerEvents: 'none' })
    devs.parentElement!.append(ghost)
    ghost.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 160, easing: 'ease-in', fill: 'forwards' }).finished.catch(() => {}).then(() => ghost.remove())
  } else {
    devs.style.width = `${WIDE - 1 - 12}px` // (the panel's border, #windows' sides)
    devs.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 260, delay: 200, easing: 'ease-out', fill: 'backwards' }).finished.catch(() => {}).then(() => { devs.style.width = '' })
  }
}

// the windows folded here (this browser's own; those closed since forgotten)
const FOLDED = 'tabcat:tabsFolded'
const readFolded = (): number[] => { try { return JSON.parse(localStorage.getItem(FOLDED) || '[]') } catch { return [] } }

/** A window's name: "This window" for the dashboard's own; the others as many as there are */
function windowName(win: T.Win, others: T.Win[], current: number | null, keys: [Word, Word, Word] = ['this', 'other', 'nth']) {
  if (win.id === current) return w(keys[0])
  if (others.length === 1) return w(keys[1])
  return w(keys[2], { n: others.indexOf(win) + 1 })
}
const tabGroupStyle = (color?: string) => (color ? { '--tg': `var(--group-${color}, var(--muted-foreground))`, '--tg-dark': `var(--group-${color}-dark, var(--muted-foreground))` } as CSSProperties : undefined)

export function TabsPanel() {
  if (!ext.can('tabs')) return null
  return <Panel />
}

function Panel() {
  useLang()
  const ui = useUi()
  const wide = ui.tabsPanel
  const data = T.useOpenTabs()
  const wins = data?.windows ?? []
  const all = wins.flatMap((x) => x.tabs)
  const others = wins.filter((x) => x.id !== data?.currentWindowId)
  const [picked, setPicked] = useState<Set<number>>(new Set())
  const anchor = useRef<number | null>(null)
  const [folded, setFolded] = useState<number[]>(readFolded)
  const list = useRef<HTMLDivElement>(null)
  // (the list scrolls with give and tabcat's slim bar; it stays the element that scrolls, for a drag over it to scroll it)
  const thumb = useRef<HTMLDivElement>(null)
  useScrollFeel(list, thumb)
  const actions = useRef<HTMLDivElement>(null)
  const panel = useRef<HTMLElement>(null)
  const fitTo = useRef<(width?: number) => void>(() => {})
  const latest = useRef({ data, picked })
  latest.current = { data, picked }

  // (picked tabs closed meanwhile: not picked; windows closed: forgotten)
  useEffect(() => {
    if (!data) return
    const live = new Set(all.map((t) => t.id))
    if ([...picked].some((id) => !live.has(id))) setPicked(new Set([...picked].filter((id) => live.has(id))))
    const kept = folded.filter((id) => wins.some((x) => x.id === id))
    if (kept.length !== folded.length) { setFolded(kept); localStorage.setItem(FOLDED, JSON.stringify(kept)) }
  }, [data]) // eslint-disable-line react-hooks/exhaustive-deps
  const fold = (id: number) => {
    const next = folded.includes(id) ? folded.filter((x) => x !== id) : [...folded, id]
    setFolded(next)
    localStorage.setItem(FOLDED, JSON.stringify(next))
  }
  const clear = () => { if (latest.current.picked.size) setPicked(new Set()); anchor.current = null }

  // a press anywhere but on the tabs (or a menu) ends picking them; Escape too; Delete closes them
  useEffect(() => {
    const down = (e: PointerEvent) => { const at = e.target as Element | null; if (!at?.closest?.('#windows .tab-row, [role=menu]')) clear() }
    const key = (e: KeyboardEvent) => {
      const ids = [...latest.current.picked]
      if (!ids.length || isTyping(e.target) || e.target instanceof Element && e.target.closest('[role=dialog], [role=menu]')) return
      if (e.key === 'Escape') clear()
      else if (e.key === 'Delete' || e.key === 'Backspace') { e.preventDefault(); clear(); void T.closeTabs(ids) }
    }
    document.addEventListener('pointerdown', down, true)
    window.addEventListener('keydown', key)
    return () => { document.removeEventListener('pointerdown', down, true); window.removeEventListener('keydown', key) }
  }, [])

  // labelled buttons, or icons only once the labelled row wouldn't fit (measured on a copy unseen). Not while the panel folds or opens
  // (the widths in between would flip it midway): opening, for its width open from the start; settled after
  useLayoutEffect(() => {
    const row = actions.current
    if (!row) return
    const fit = (width?: number) => {
      if (width === undefined && panel.current?.matches('[data-fold]')) return
      const probe = row.cloneNode(true) as HTMLElement
      probe.classList.remove('icons-only')
      Object.assign(probe.style, { position: 'absolute', visibility: 'hidden', left: '0', top: '0', width: 'max-content' })
      for (const l of probe.querySelectorAll<HTMLElement>('.label')) l.style.transition = 'none'
      row.parentElement!.append(probe)
      const fits = probe.getBoundingClientRect().width <= (width ?? row.getBoundingClientRect().width) + 0.5
      probe.remove()
      row.classList.toggle('icons-only', !fits)
    }
    fitTo.current = fit
    fit()
    const watch = new ResizeObserver(() => fit())
    watch.observe(row)
    return () => watch.disconnect()
  })

  // drops over the panel: tabs moved there; the board's links, folders and groups opened there
  useEffect(() => drag.addResolver((p, at, el): Drop | null => {
    const box = list.current
    if (!box || !box.contains(el)) return null
    if (p.kind === 'nodes' && !['link', 'folder', 'group'].includes(p.type)) return null
    const now = latest.current.data
    if (!now?.windows.length) return null
    const winEl = el.closest<HTMLElement>('.win')
    const winId = winEl ? +winEl.dataset.window! : now.windows[0]!.id
    const win = now.windows.find((x) => x.id === winId)
    if (!win) return null
    const dragged = new Set(p.kind === 'tabs' ? p.tabs.map((t) => t.id) : [])
    const body = winEl?.querySelector<HTMLElement>(':scope > .win-tabs')
    let before: T.OpenTab | null = null
    let drop: Omit<Drop, 'run'>
    if (body && !el.closest('.win-head') && body.querySelector('.tab-row')) {
      const rows = [...body.querySelectorAll<HTMLElement>(':scope > .tab-row')]
      const s = slot(body, rows, at.y, (r) => dragged.has(+(r as HTMLElement).dataset.tab!))
      before = s.before ? win.tabs.find((t) => t.id === +(s.before as HTMLElement).dataset.tab!) ?? null : null
      drop = { key: `${winId}:${before?.id ?? 'end'}`, line: { parent: body, left: 6, top: s.top, width: body.clientWidth - 12, height: 2 } }
    } else drop = { key: `${winId}:end`, into: winEl?.querySelector('.win-head') ?? box }
    return {
      ...drop,
      run: () => p.kind === 'tabs' ? T.moveTabs(p.tabs.map((t) => t.id), winId, before) : T.openHere(p.type, p.ids, winId, before),
    }
  }), [])

  // a box dragged over empty space picks the tabs it covers (with Ctrl: changes what's picked)
  const box = (e: ReactPointerEvent) => {
    if (e.button !== 0 || (e.target as Element).closest('.tab-row, .win-head, button, .devs')) return
    const base = e.ctrlKey || e.metaKey ? new Set(picked) : new Set<number>()
    drawBox(e, {
      box: (r) => {
        const next = new Set(base)
        for (const row of list.current?.querySelectorAll<HTMLElement>('.tab-row') ?? []) {
          if (meets(row.getBoundingClientRect(), r)) { const id = +row.dataset.tab!; if (base.has(id)) next.delete(id); else next.add(id) }
        }
        setPicked(next)
      },
      cancelled: () => setPicked(picked), // (Escape: those picked before)
    })
  }

  const order = wins.flatMap((x) => (folded.includes(x.id) ? [] : x.tabs))
  const clickTab = (t: T.OpenTab, mods: { ctrl: boolean; shift: boolean }) => {
    if (mods.ctrl) {
      const next = new Set(picked)
      if (!next.delete(t.id)) next.add(t.id)
      anchor.current = t.id
      return setPicked(next)
    }
    if (mods.shift) {
      const from = order.findIndex((x) => x.id === (anchor.current ?? t.id)), to = order.findIndex((x) => x.id === t.id)
      if (anchor.current == null) anchor.current = t.id
      return setPicked(new Set(order.slice(Math.min(from, to), Math.max(from, to) + 1).map((x) => x.id)))
    }
    clear()
    T.activate(t.id)
  }
  const pressTab = (e: ReactPointerEvent, t: T.OpenTab) => {
    if (e.button !== 0 || (e.target as Element).closest('button')) return
    const mods = { ctrl: e.ctrlKey || e.metaKey, shift: e.shiftKey }
    if (mods.shift) e.preventDefault() // (no text picked)
    const these = picked.has(t.id) ? all.filter((x) => picked.has(x.id)) : [t]
    // (the tabs themselves carried, see-through: the one pressed first)
    const row = e.currentTarget as HTMLElement
    const carry = () => [row, ...these.filter((x) => x.id !== t.id).flatMap((x) => [...(list.current?.querySelectorAll<HTMLElement>(`.tab-row[data-tab="${x.id}"]`) ?? [])])]
    drag.start(e, { kind: 'tabs', tabs: these }, { label: t.title || t.url, count: these.length, scroller: list.current, click: () => clickTab(t, mods), carry })
  }
  const pressWindow = (e: ReactPointerEvent, win: T.Win) => {
    if (e.button !== 0 || (e.target as Element).closest('button') || !win.tabs.length) return
    const head = e.currentTarget as HTMLElement
    drag.start(e, { kind: 'tabs', tabs: win.tabs }, { label: windowName(win, others, data?.currentWindowId ?? null), count: win.tabs.length, scroller: list.current, click: () => fold(win.id), carry: () => [head] })
  }

  const save = (tabs: T.OpenTab[]) => {
    clear()
    const where = T.saveTarget(current(), getUi())
    void T.saveTabs(tabs, where.id ?? '')
  }
  const closeWindow = async (win: T.Win) => {
    const own = win.id === data?.currentWindowId, n = win.tabs.length
    if (n || own) {
      const text = own && n ? many('alsoBothOne', 'alsoBothMany', n) : n ? many('alsoTabsOne', 'alsoTabsMany', n) : w('alsoDash')
      if (!(await confirmDialog({ title: windowName(win, others, data?.currentWindowId ?? null, ['closeThis', 'closeOther', 'closeNth']), text, ok: w('close'), danger: true }))) return
    }
    await T.closeWindow(win.id, own)
  }
  const menuFor = (t: T.OpenTab): MenuItem[][] => {
    const ids = picked.has(t.id) ? all.filter((x) => picked.has(x.id)).map((x) => x.id) : [t.id]
    const tabs = all.filter((x) => ids.includes(x.id)), n = ids.length
    const asleep = tabs.filter((x) => x.discarded), awake = tabs.filter((x) => !x.discarded)
    const where = T.saveTarget(current(), getUi())
    const then = (fn: () => void) => () => { clear(); fn() }
    return [
      // (07's order: saved or changed, then where it goes and what's picked, then closed)
      [
        { label: many('saveToOne', 'saveToMany', n, { name: where.name }), icon: Save, shortcut: 'S', key: { key: 's' }, run: then(() => void T.saveTabs(tabs, where.id ?? '')) },
        ...(awake.length ? [{ label: many('suspendOne', 'suspendMany', awake.length), icon: Moon, shortcut: 'Z', key: { key: 'z' }, run: then(() => void T.suspend({ ids: awake.map((x) => x.id) })) }] : []),
        ...(asleep.length ? [{ label: many('wakeOne', 'wakeMany', asleep.length), icon: Sun, shortcut: 'U', key: { key: 'u' }, run: then(() => void T.wake(asleep.map((x) => x.id))) }] : []),
      ],
      [
        { label: w('moveWindow'), icon: AppWindow, shortcut: 'W', key: { key: 'w' }, run: then(() => T.toNewWindow(ids)) },
        ...(picked.size ? [{ label: w('clearSel'), icon: X, shortcut: 'X', key: { key: 'x' }, run: clear }] : []),
      ],
      [{ label: many('closeOne', 'closeMany', n), icon: Trash2, shortcut: 'D', key: { key: 'd' }, destructive: true, run: then(() => void T.closeTabs(ids)) }],
    ]
  }

  const asleep = all.filter((t) => t.discarded).length, dup = dupes(all)
  const stats = [many('windowsOne', 'windowsMany', wins.length), many('tabsOne', 'tabsMany', all.length), ...(asleep ? [w('asleep', { n: asleep })] : []), ...(dup ? [many('dupesOne', 'dupesMany', dup)] : [])]
  const thisWin = wins.find((x) => x.id === data?.currentWindowId) ?? wins[0]
  const toggle = () => {
    if (panel.current) devsAcross(panel.current, wide)
    foldPanel(panel.current, {
      opening: !wide, flip: TABS_FLIP, apply: () => setUi({ tabsPanel: !wide }),
      // (its action row is as it will be open from the start: the panel's width less its border)
      ready: () => { if (!wide) fitTo.current(WIDE - 1) },
      done: () => fitTo.current(),
    })
  }
  return (
    <aside ref={panel} id="tabs-panel" className={`side-panel still-able${wide ? '' : ' rail'}`} aria-label={w('title')} data-tip-side="">
      <div className="panel-head">
        <button type="button" className="panel-toggle square" id="tabs-toggle" aria-label={wide ? w('collapse') : w('expand')} title={wide ? w('collapse') : w('expand')} aria-expanded={wide} data-tip-at={wide ? undefined : 'side'} onClick={toggle}><WindowsIcon /></button>
        <div className="panel-title">
          <strong>{w('title')}</strong>
          <div id="tab-stats">{stats.map((s, i) => <Fragment key={i}>{i ? ' · ' : ''}<span className="chunk">{s}</span></Fragment>)}</div>
        </div>
      </div>
      <div className="panel-actions" ref={actions}>
        <button type="button" className="btn small" id="btn-save-all" data-tip-at={wide ? undefined : 'side'} title={w('saveThis')} aria-label={w('saveThis')} disabled={!thisWin?.tabs.some((t) => !t.pinned)} onClick={() => thisWin && save(thisWin.tabs.filter((t) => !t.pinned))}><Save className="size-[15px]" /><span className="label">{w('saveThis')}</span></button>
        <button type="button" className="btn small" id="btn-suspend" data-tip-at={wide ? undefined : 'side'} title={w('suspend')} aria-label={w('suspend')} disabled={!all.some(canSuspend)} onClick={() => void T.suspend({})}><Moon className="size-[15px]" /><span className="label">{w('suspendShort')}</span></button>
        <button type="button" className="btn small" id="btn-dedupe" data-tip-at={wide ? undefined : 'side'} title={w('dedupe')} aria-label={w('dedupe')} disabled={!dup} onClick={() => void T.closeDuplicates()}><CopyMinus className="size-[15px]" /><span className="label">{w('dedupeShort')}</span></button>
      </div>
      <div className="windows-box">
      <div id="windows" ref={list} onPointerDown={box}>
        <div className="windows-in">
        {wins.map((win) => {
          const shut = folded.includes(win.id)
          const name = windowName(win, others, data?.currentWindowId ?? null)
          const looks = new Map(win.groups.map((g) => [g.id, g]))
          return (
            <div key={win.id} className={`win${shut ? ' collapsed' : ''}`} data-window={win.id}>
              <div className="win-head" onPointerDown={(e) => pressWindow(e, win)} onClick={(e) => { if (!win.tabs.length && !(e.target as Element).closest('button')) fold(win.id) }}>
                <button type="button" className="icon-btn win-twisty" aria-label={shut ? w('unfold') : w('fold')} aria-expanded={!shut} onClick={() => fold(win.id)}><ChevronDown className="ico size-[14px]" /></button>
                <span className="grow"><span className="chunk">{name}</span> · <span className="chunk">{many('tabsOne', 'tabsMany', win.tabs.length)}</span></span>
                <span className="win-count">{win.tabs.length}</span>
                {win.tabs.some(canSuspend) && <button type="button" className="icon-btn" title={w('suspend')} aria-label={w('suspend')} onClick={() => void T.suspend({ windowId: win.id })}><Moon className="size-[15px]" /></button>}
                {win.tabs.length > 0 && <button type="button" className="icon-btn" title={win.id === data?.currentWindowId ? w('saveThis') : w('save')} aria-label={win.id === data?.currentWindowId ? w('saveThis') : w('save')} onClick={() => save(win.tabs.filter((t) => !t.pinned))}><Save className="size-[15px]" /></button>}
                <button type="button" className="icon-btn" aria-label={w('close')} data-no-tip="" onClick={() => void closeWindow(win)}><X className="size-[15px]" /></button>
              </div>
              <AnimatePresence initial={false}>
                {!shut && (
                  <motion.div key="tabs" className="win-tabs" initial={{ height: 0, opacity: 0 }} animate={{ height: 'auto', opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={transitions.panel} style={{ overflow: 'hidden' }}>
                    <AnimatePresence initial={false}>
                      {win.tabs.map((t) => {
                        const tg = t.groupId > -1 ? looks.get(t.groupId) : undefined
                        return (
                          <ActionMenu key={t.id} groups={menuFor(t)}>
                            <motion.div
                              layout="position" transition={foldingNow() ? { duration: 0 } : transitions.move}
                              initial={{ opacity: 0, scale: 0.94 }} animate={{ opacity: 1, scale: 1, transition: transitions.base }} exit={{ opacity: 0, height: 0, paddingTop: 0, paddingBottom: 0, transition: transitions.fast }}
                              className={`tab-row${t.active ? ' active' : ''}${t.discarded ? ' discarded' : ''}${picked.has(t.id) ? ' picked' : ''}`}
                              data-tab={t.id} data-url={t.url} data-index={t.index} data-tg={tg ? tg.color : undefined} style={tabGroupStyle(tg?.color)}
                              title={[t.title || t.url, t.url, tg?.title ?? '', t.discarded ? w('suspended') : ''].filter(Boolean).join('\n')}
                              data-tip-icon={tipIcon(t.url, /^(https?:|data:)/.test(t.favIconUrl) ? t.favIconUrl : '')} data-tip-at="side"
                              onPointerDown={(e) => pressTab(e, t)}
                            >
                              <Favicon url={t.url} icon={/^(https?:|data:)/.test(t.favIconUrl) ? t.favIconUrl : ''} />
                              <span className="name">{t.title || t.url}</span>
                              {t.discarded && <span className="asleep" aria-label={w('suspended')}><Moon className="size-[13px]" /></span>}
                              {t.discarded && <button type="button" className="icon-btn" aria-label={w('wake')} title={w('wake')} onClick={() => void T.wake([t.id])}><Sun className="size-[15px]" /></button>}
                              <button type="button" className="icon-btn" aria-label={w('saveTab')} title={w('saveTab')} onClick={() => save([t])}><Save className="size-[15px]" /></button>
                              <button type="button" className="icon-btn" aria-label={w('closeTab')} data-no-tip="" onClick={() => void T.closeTabs([t.id])}><X className="size-[15px]" /></button>
                            </motion.div>
                          </ActionMenu>
                        )
                      })}
                    </AnimatePresence>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          )
        })}
        <DeviceTabs />
        </div>
      </div>
      <Thumb ref={thumb} />
      </div>
    </aside>
  )
}
