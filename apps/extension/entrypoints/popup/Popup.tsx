// The toolbar button's popup: save the tab in front (or its window) into a group, chosen from the board's outline the dashboard left here
// (view.ts); and a few things done to the tabs. What's saved goes to the dashboard (outbox.ts): the popup's undo takes back its last save.
import { setMotion } from '@corecat/ui/motion'
import { useEffect, useMemo, useState } from 'react'
import { Button } from '@corecat/ui/components/button'
import { Checkbox } from '@corecat/ui/components/checkbox'
import { ChangingWord, Select } from '@corecat/ui/components/select'
import { browserLang, t, type Key, type Lang } from '../../lib/i18n'
import { dashboardKnown, dashboardOrigin, DEFAULT_ORIGIN } from '../../lib/env'
import { allowedSites, takeBack } from '../../lib/sites'
import type { Outline, View } from '../../lib/view'

// (its window: the browser window it opened over)
let windowId: number | undefined
const ask = <T,>(cmd: string, args: object = {}) => chrome.runtime.sendMessage({ cmd, args: { windowId, ...args } }) as Promise<T>
const PRIVACY = 'https://tabcat.ghyeok.com/privacy'

/** Every group and folder, with where it is ("Workspace › Category › Group › Folder") */
function places(view: View | null) {
  const out: { value: string; label: string }[] = []
  const walk = (n: Outline, trail: string[]) => {
    const name = [n.symbol, n.name].filter(Boolean).join(' ')
    if (n.type === 'group' || n.type === 'folder') out.push({ value: n.id, label: [...trail, name].join(' › ') })
    for (const k of n.kids ?? []) walk(k, [...trail, name])
  }
  for (const w of view?.workspaces ?? []) walk(w, [])
  return out
}

export function Popup() {
  const [view, setView] = useState<View | null | undefined>(undefined)
  const [to, setTo] = useState<string>('')
  const [closeAfter, setCloseAfter] = useState(true)
  const [canUndo, setCanUndo] = useState(false)
  const [status, setStatus] = useState('')
  const [counts, setCounts] = useState({ dupes: 0, sleepy: 0 })
  const [shortcut, setShortcut] = useState('')
  const [sites, setSites] = useState<string[]>([])
  const [dashAt, setDashAt] = useState(DEFAULT_ORIGIN)
  const lang: Lang = view?.settings.language ?? browserLang()
  const say = (key: Key, vars?: Record<string, number>) => setStatus(t(lang, key, vars))

  // the servers' own sites allowed (lib/sites.ts), each to take back
  const lookAtSites = () => void Promise.all([allowedSites(), dashboardKnown]).then(([all]) => { setSites(all); setDashAt(dashboardOrigin()) })
  useEffect(lookAtSites, [])
  useEffect(() => {
    void chrome.windows.getCurrent().then((w) => { windowId = w.id; return ask<{ view: View | null; last: boolean; dupes: number; sleepy: number; shortcut: string }>('popupState') }).then(({ view, last, dupes, sleepy, shortcut }) => {
      setView(view)
      setCanUndo(last)
      setCounts({ dupes, sleepy })
      setShortcut(shortcut)
      if (view) { setCloseAfter(view.settings.closeOnSave); setTo(view.settings.defaultGroupId ?? '') }
      setMotion(view?.settings.motion)
      const theme = view?.settings.theme
      if (theme && theme !== 'system') document.documentElement.dataset.theme = theme
    })
  }, [])
  const options = useMemo(() => [{ value: '', label: t(lang, 'defaultGroup') }, ...places(view ?? null)], [view, lang])

  const save = async (cmd: 'saveTab' | 'saveWindow') => {
    const r = await ask<{ n: number } | null>(cmd, { to: to || null, closeAfter })
    if (!r) return say('nothingToSave')
    setCanUndo(true)
    say(r.n === 1 ? 'savedOne' : 'savedMany', { n: r.n })
  }
  if (view === undefined) return null
  return (
    <main className="flex flex-col gap-3 p-3 text-sm">
      <header className="flex items-center gap-2 text-base font-semibold text-primary"><img src="/icon/32.png" alt="" className="size-6" />tabcat</header>
      {view ? (
        <label className="flex flex-col gap-1 text-muted-foreground">{t(lang, 'saveTo')}
          <Select label={t(lang, 'saveTo')} value={to} options={options} onChange={setTo} className="w-full" />
        </label>
      ) : <p className="text-muted-foreground">{t(lang, 'firstOpen')}</p>}
      <label className="flex items-center gap-2"><Checkbox checked={closeAfter} onCheckedChange={(v) => setCloseAfter(v === true)} />{t(lang, 'closeAfter')}</label>
      <div className="grid grid-cols-2 gap-2">
        <Button id="save-tab" onClick={() => void save('saveTab')}>{t(lang, 'saveTab')}</Button>
        <Button id="save-window" variant="outline" onClick={() => void save('saveWindow')}>{t(lang, 'saveWindow')}</Button>
        <Button id="suspend" variant="ghost" disabled={!counts.sleepy} onClick={async () => { say('suspended', { n: await ask<number>('suspend') }); setCounts((c) => ({ ...c, sleepy: 0 })) }}>
          {t(lang, 'suspend')} <span id="suspend-n" className="text-muted-foreground tabular-nums">{counts.sleepy}</span>
        </Button>
        <Button id="dedupe" variant="ghost" disabled={!counts.dupes} onClick={async () => { say('closedDupes', { n: await ask<number>('dedupe') }); setCounts((c) => ({ ...c, dupes: 0 })) }}>
          {t(lang, 'dedupe')} <span id="dedupe-n" className="text-muted-foreground tabular-nums">{counts.dupes}</span>
        </Button>
      </div>
      <div className="flex items-center gap-2">
        <Button id="open" variant="link" className="px-0" onClick={() => void ask('openDashboard').then(() => window.close())}>
          {t(lang, 'openDashboard')}{shortcut && <kbd id="open-key" className="text-xs text-muted-foreground">{shortcut}</kbd>}
        </Button>
        {canUndo && <Button id="undo" variant="link" className="px-0" onClick={async () => { await ask('undo'); setCanUndo(false); say('undone') }}>{t(lang, 'undo')}</Button>}
        <a className="ml-auto text-xs text-muted-foreground" href={PRIVACY} target="_blank" rel="noopener">{t(lang, 'privacy')}</a>
      </div>
      {sites.length > 0 && (
        <section id="sites" aria-label={t(lang, 'sitesTitle')} className="flex flex-col gap-1 border-t pt-2 text-xs">
          <h2 className="font-medium text-muted-foreground">{t(lang, 'sitesTitle')}</h2>
          {sites.map((site) => (
            <div key={site} className="site flex items-center gap-2" data-site={site}>
              <span className="min-w-0 flex-1 truncate" title={site}>{site.replace(/^https?:\/\//, '')}</span>
              <Button variant="link" size="sm" className="take-back h-auto px-0 text-xs" onClick={async () => { await takeBack(site); say('takenBack'); lookAtSites() }}>{t(lang, 'takeBack')}</Button>
            </div>
          ))}
          {dashAt !== DEFAULT_ORIGIN && <p id="dash-at" className="text-muted-foreground">{t(lang, 'sitesNote', { site: dashAt.replace(/^https?:\/\//, '') })}</p>}
        </section>
      )}
      <p role="status" className="min-h-5 text-xs text-muted-foreground"><ChangingWord text={status} /></p>
    </main>
  )
}
