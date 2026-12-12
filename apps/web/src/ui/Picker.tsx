// Picking what to export or import (1.x's #picker): workspaces, their categories and groups, ticked in a tree. pickNodes() opens it
// and gives back copies of the workspaces ticked (a workspace or category partly ticked keeps only what is), or null.
import { useState, useSyncExternalStore } from 'react'
import { ChevronDown } from 'lucide-react'
import { Button } from '@corecat/ui/components/button'
import { Checkbox } from '@corecat/ui/components/checkbox'
import { Dialog, DialogFooter, DialogHeader, DialogTitle } from '@corecat/ui/components/dialog'
import { Scrolls, ScrollingDialogContent } from './scrolls'
import { counts, type Node, type Workspace } from '../data/model'
import { t, words } from '../i18n'
import { Sym } from './Symbol'
import './dialogs.css'

const w = words({ all: 'Select all', none: 'None', count: '{n} of {total} selected', toggle: 'Expand / collapse' },
  { all: '모두 선택', none: '선택 안 함', count: '{total}개 중 {n}개 선택', toggle: '펼치기 / 접기' })

type Ask = { title: string; ok: string; workspaces: Workspace[]; initial?: (ws: Workspace) => boolean; done: (v: Workspace[] | null) => void; seq?: number }
let seq = 0
let ask: Ask | null = null
const listeners = new Set<() => void>()
const tell = () => { for (const l of listeners) l() }

/** The tree, open on `workspaces`: the ones ticked (pruned copies), or null */
export function pickNodes(o: Omit<Ask, 'done'>): Promise<Workspace[] | null> {
  return new Promise((done) => requestAnimationFrame(() => { ask = { ...o, done, seq: ++seq }; tell() }))
}

const KIDS: Partial<Record<Node['type'], 'categories' | 'groups'>> = { workspace: 'categories', category: 'groups' }
const kidsOf = (n: Node): Node[] => (KIDS[n.type] ? ((n as Record<string, unknown>)[KIDS[n.type]!] as Node[]) ?? [] : [])
/** Each leaf's place in the tree ("0/2/1"), ticked or not */
function leaves(list: Node[], at = ''): string[] {
  return list.flatMap((n, i) => { const key = `${at}${i}`; const k = kidsOf(n); return k.length ? leaves(k, `${key}/`) : [key] })
}

function Tree({ a }: { a: Ask }) {
  const all = leaves(a.workspaces)
  const [on, setOn] = useState(() => new Set(all.filter((k) => !a.initial || a.initial(a.workspaces[Number(k.split('/')[0])]!))))
  const [open, setOpen] = useState(() => new Set(a.workspaces.map((_, i) => String(i))))
  const close = (v: Workspace[] | null) => { ask = null; tell(); a.done(v) }
  const under = (key: string) => all.filter((k) => k === key || k.startsWith(`${key}/`))
  const state = (key: string) => { const ks = under(key); const n = ks.filter((k) => on.has(k)).length; return n === ks.length ? true : n ? 'indeterminate' as const : false }
  const tick = (key: string, v: boolean) => setOn((was) => { const next = new Set(was); for (const k of under(key)) { if (v) next.add(k); else next.delete(k) } return next })
  const prune = (n: Node, key: string): Node | null => {
    const k = kidsOf(n)
    if (!k.length) return on.has(key) ? n : null
    const kept = k.map((c, i) => prune(c, `${key}/${i}`)).filter((c): c is Node => !!c)
    return kept.length ? { ...n, [KIDS[n.type]!]: kept } as Node : null
  }
  const row = (n: Node, key: string, depth: number): React.ReactNode => {
    const k = kidsOf(n)
    const shut = k.length && !open.has(key)
    return (
      <li key={key}>
        <div className="pick-row" style={{ paddingLeft: depth * 20 + 4 }}>
          {k.length ? <button type="button" className="icon-btn twisty" aria-label={w('toggle')} aria-expanded={!shut}
            onClick={() => setOpen((was) => { const next = new Set(was); if (next.has(key)) next.delete(key); else next.add(key); return next })}>
            <ChevronDown className={`size-3.5 twisty-icon${shut ? ' shut' : ''}`} /></button> : <span className="twisty-gap" />}
          <label>
            <Checkbox checked={state(key)} onCheckedChange={(v) => tick(key, v === true)} />
            <span className="pick-sym">{'symbol' in n && n.symbol ? <Sym symbol={n.symbol as string} /> : null}</span>
            <span className="name">{(n as { name: string }).name || t('defLink')}</span>
            <span className="count">{counts([n]).link}</span>
          </label>
        </div>
        {k.length && !shut ? <ul>{k.map((c, i) => row(c, `${key}/${i}`, depth + 1))}</ul> : null}
      </li>
    )
  }
  const n = all.filter((k) => on.has(k)).length
  return (
    <Dialog open onOpenChange={(v) => { if (!v) close(null) }}>
      <ScrollingDialogContent id="picker" className="tc-dialog sm:max-w-[460px]" showCloseButton={false}>
        <DialogHeader><DialogTitle>{a.title}</DialogTitle></DialogHeader>
        <div className="picker-tools">
          <Button type="button" size="xs" variant="outline" id="picker-all" onClick={() => setOn(new Set(all))}>{w('all')}</Button>
          <Button type="button" size="xs" variant="outline" id="picker-none" onClick={() => setOn(new Set())}>{w('none')}</Button>
          <span className="muted small" id="picker-count">{w('count', { n, total: all.length })}</span>
        </div>
        <Scrolls className="picker-scroll"><ul id="picker-tree">{a.workspaces.map((ws, i) => row(ws, String(i), 0))}</ul></Scrolls>
        <DialogFooter>
          <Button type="button" variant="outline" id="picker-cancel" onClick={() => close(null)}>{t('cancel')}</Button>
          <Button type="button" id="picker-ok" disabled={!n} onClick={() => close(a.workspaces.map((ws, i) => prune(ws, String(i))).filter((x): x is Workspace => !!x))}>{a.ok}</Button>
        </DialogFooter>
      </ScrollingDialogContent>
    </Dialog>
  )
}

/** The picker, when asked for (mounted with Settings) */
export function PickerHost() {
  const a = useSyncExternalStore((fn) => { listeners.add(fn); return () => listeners.delete(fn) }, () => ask)
  return a ? <Tree key={a.seq} a={a} /> : null
}
