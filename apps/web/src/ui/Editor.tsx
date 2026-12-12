// The editor: a workspace's, category's, group's, folder's or link's fields, new or as they are. openEditor() opens it and gives back
// what was saved (or null). A link's name follows its address as it's typed (the site's name), until typed in by hand.
// Open on one already there, what's typed shows on the board at once (ui/preview.ts: a draft over the doc, not a change of it), its
// address aside (each key would fetch another icon); Cancel, Esc or a click outside lets go of it, and it's back as it was. Saved
// meanwhile elsewhere, each field not edited here takes what was saved (1.x's followEditor); one edited here keeps the edit.
import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { Button } from '@corecat/ui/components/button'
import { stillNow, transitions } from '@corecat/ui/motion'
import { Dialog, DialogFooter, DialogHeader, DialogTitle } from '@corecat/ui/components/dialog'
import { Input } from '@corecat/ui/components/input'
import { allGroups, GROUP_COLORS, locate, normalizeSymbol, type Kind } from '../data/model'
import { current, listen } from '../data/store'
import { t, type Key } from '../i18n'
import { clearPreview, setPreview } from './preview'
import { SymbolField } from './SymbolField'
import { ScrollingDialogContent } from './scrolls'
import { isValidSymbol, normalizeUrl, siteName } from './text'

const FIELDS: Record<Kind, [string, 'text' | 'symbol' | 'textarea' | 'color' | 'url', boolean?][]> = {
  workspace: [['name', 'text', true], ['symbol', 'symbol'], ['description', 'textarea']],
  category: [['name', 'text', true]],
  group: [['name', 'text', true], ['symbol', 'symbol'], ['color', 'color'], ['note', 'textarea']],
  folder: [['name', 'text', true], ['symbol', 'symbol']],
  link: [['url', 'url', true], ['name', 'text', true], ['symbol', 'symbol'], ['description', 'textarea']],
}
export type Values = Record<string, string>
type Open = { type: Kind; data: Values & { id?: string }; title: string; done: (v: Values | null) => void }
let open: Open | null = null
const listeners = new Set<() => void>()
const tell = () => { for (const l of listeners) l() }

/** The editor, open on `data` (an id: one already there; none: a new one); what was saved, or null */
export function openEditor(type: Kind, data: Values & { id?: string } = {}, title?: string): Promise<Values | null> {
  return new Promise((done) => { open = { type, data, title: title ?? t(`${data.id ? 'edit' : 'new'}_${type}` as Key), done }; tell() })
}

function groupClash(name: string, symbol: string, except?: string) {
  const key = `${name.trim().toLowerCase()}|${symbol}`
  return allGroups(current()).some(({ group: g }) => g.id !== except && `${g.name.trim().toLowerCase()}|${g.symbol}` === key)
}

function Form({ o, shown }: { o: Open; shown: boolean }) {
  const [v, setV] = useState<Values>(() => Object.fromEntries(FIELDS[o.type].map(([k]) => [k, o.data[k] ?? ''])))
  const [err, setErr] = useState('')
  // (what's wrong: fades in; asked again with it still wrong, it shakes a little, as a field does)
  const errEl = useRef<HTMLParagraphElement>(null)
  const fail = (msg: string) => {
    if (msg === err && errEl.current && !stillNow()) errEl.current.animate([{ transform: 'translateX(0)' }, { transform: 'translateX(-5px)' }, { transform: 'translateX(4px)' }, { transform: 'translateX(-2px)' }, { transform: 'translateX(0)' }], { duration: transitions.base.duration * 1000, easing: 'ease-out' })
    setErr(msg)
  }
  const auto = useRef<string | null>(v.name && v.name === siteName(v.url ?? '') ? v.name : null)
  const set = (k: string, x: string) => setV((was) => {
    const next = { ...was, [k]: x }
    if (k === 'url' && (!was.name?.trim() || was.name === auto.current)) { auto.current = siteName(x); next.name = auto.current }
    if (k === 'name' && !x) auto.current = ''
    return next
  })
  // (the fields as they were when it opened, or as saved elsewhere since, for those not edited here)
  const base = useRef<Values>(Object.fromEntries(FIELDS[o.type].map(([k]) => [k, o.data[k] ?? ''])))
  const id = o.data.id
  useEffect(() => {
    if (!id || !shown) return
    const f: Values = {}
    for (const [k, kind] of FIELDS[o.type]) {
      if (kind === 'url') continue
      let x = kind === 'textarea' ? v[k] ?? '' : (v[k] ?? '').trim()
      if (k === 'name' && !x) x = base.current.name ?? '' // (a cleared name shows the one it would keep)
      if (k === 'symbol') { x = normalizeSymbol(x); if (!isValidSymbol(x)) x = base.current.symbol ?? '' }
      if (x !== base.current[k]) f[k] = x
    }
    setPreview(id, f)
  }, [v, id, o.type, shown])
  const latest = useRef(v)
  latest.current = v
  useEffect(() => {
    if (!id || !shown) return
    const stop = listen((d) => {
      const n = locate(d, id)?.node as Record<string, unknown> | undefined
      if (!n) return
      let next = latest.current
      for (const [k] of FIELDS[o.type]) {
        const now = typeof n[k] === 'string' ? n[k] as string : ''
        if (now === base.current[k] || next[k] !== base.current[k]) continue
        base.current = { ...base.current, [k]: now }
        next = { ...next, [k]: now }
      }
      if (next !== latest.current) { latest.current = next; setV(next) }
    })
    return () => { stop() }
  }, [id, o.type, shown])
  // (saved: the draft stays shown until what was saved is in: see menus.tsx's edit)
  const close = (out: Values | null) => { if (!shown) return; if (!out) clearPreview(); open = null; tell(); o.done(out) }
  const submit = () => {
    const out: Values = {}
    for (const [k, kind] of FIELDS[o.type]) out[k] = kind === 'textarea' ? v[k] ?? '' : (v[k] ?? '').trim()
    if ('url' in out) {
      out.url = normalizeUrl(out.url!)
      if (!out.url) return fail(t('err_url'))
      try { new URL(out.url) } catch { return fail(t('err_urlBad')) }
      if (!out.name) out.name = out.url
    }
    if (!out.name) return fail(t('err_name'))
    if ('symbol' in out) { out.symbol = normalizeSymbol(out.symbol); if (!isValidSymbol(out.symbol)) return fail(t('err_symbol')) }
    if (o.type === 'group' && groupClash(out.name, out.symbol ?? '', o.data.id)) return fail(t('err_clash'))
    close(out)
  }
  return (
    <Dialog open={shown} onOpenChange={(on) => { if (!on) close(null) }}>
      <ScrollingDialogContent id="editor" className="sm:max-w-md"
        // (Escape in the symbol's search, with something in it, clears the search: see SymbolField)
        onEscapeKeyDown={(e) => { const at = document.activeElement; if (at instanceof HTMLInputElement && at.classList.contains('emoji-search') && at.value) e.preventDefault() }}>
        <DialogHeader><DialogTitle>{o.title}</DialogTitle></DialogHeader>
        <form id="editor-form" className="flex flex-col gap-3" onSubmit={(e) => { e.preventDefault(); submit() }}>
          {FIELDS[o.type].map(([k, kind, required]) => kind === 'symbol' ? (
            <SymbolField key={k} label={t(`f_${k}` as Key)} value={v[k] ?? ''} onChange={(x) => set(k, x)} url={o.type === 'link' ? normalizeUrl(v.url ?? '') : ''} folder={o.type === 'folder'} />
          ) : (
            <label key={k} className="flex flex-col gap-1 text-sm font-medium">
              <span>{t(`f_${k}` as Key)}{required ? ' *' : ''}</span>
              {kind === 'color' ? <Swatches value={v[k] ?? ''} onChange={(x) => set(k, x)} />
                : kind === 'textarea' ? <textarea name={k} value={v[k]} placeholder={t('ctrlEnter')} rows={k === 'note' ? 4 : 2} onChange={(e) => set(k, e.target.value)}
                    onKeyDown={(e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); submit() } }}
                    className="rounded-md border border-input bg-transparent px-3 py-2 text-sm font-normal outline-none focus-visible:border-ring editor-text"
                    // (as tall as its lines, from so many: the dialog scrolls, not the field, which would show the browser's bar)
                    style={{ minHeight: `calc(${k === 'note' ? 4 : 2}lh + 1rem + 2px)` }} />
                : <Input name={k} value={v[k]} autoComplete="off" autoFocus={k === (o.type === 'link' && !o.data.url ? 'url' : 'name')} placeholder={kind === 'url' ? 'https://…' : undefined} onChange={(e) => set(k, e.target.value)} />}
            </label>
          ))}
          <p id="editor-error" ref={errEl} role="alert" className="min-h-5 text-sm text-destructive">
            <AnimatePresence initial={false} mode="wait">
              {err && <motion.span key={err} className="inline-block" initial={{ opacity: 0, y: -4 }} animate={{ opacity: 1, y: 0, transition: transitions.base }} exit={{ opacity: 0, transition: transitions.fast }}>{err}</motion.span>}
            </AnimatePresence>
          </p>
          <DialogFooter>
            <Button type="button" variant="outline" id="editor-cancel" onClick={() => close(null)}>{t('cancel')}</Button>
            <Button type="submit">{t('save')}</Button>
          </DialogFooter>
        </form>
      </ScrollingDialogContent>
    </Dialog>
  )
}

function Swatches({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  return (
    <div className="swatches" role="radiogroup">
      {['', ...GROUP_COLORS].map((c) => (
        <button key={c || 'none'} type="button" role="radio" aria-checked={value === c} aria-label={t(`c_${c || 'none'}` as Key)} data-color={c || 'none'}
          className={`swatch${c ? '' : ' plain'}`} style={c ? { background: `var(--group-${c}-dark)` } : undefined} onClick={() => onChange(c)} />
      ))}
    </div>
  )
}

// (closed, it's kept as it was until opened again: it goes as 1.x's dialogs went, shrinking a little as it fades (dialogs.css), with
// what's behind it lightening back; neither the draft nor saves from elsewhere are followed meanwhile)
export function EditorHost() {
  const o = useSyncExternalStore((fn) => { listeners.add(fn); return () => listeners.delete(fn) }, () => open)
  const [last, setLast] = useState<{ o: Open; key: number } | null>(null)
  if (o && last?.o !== o) setLast({ o, key: (last?.key ?? 0) + 1 })
  return last ? <Form key={last.key} o={last.o} shown={o === last.o} /> : null
}
