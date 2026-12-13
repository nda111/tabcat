// The toolbar button's popup, laid out as 1.x's: the tab in front (its icon, its name to save it by, its address), where to save it
// ("Save to": the board's outline the dashboard left here, view.ts; first, the default group, else the last used) and Save this tab;
// then Save window (a new group), Suspend and Close duplicates, the dashboard's line, what was done with its Undo. What's saved goes to
// the dashboard (outbox.ts): the popup's undo takes back its last save.
import { setMotion } from '@corecat/ui/motion'
import { Globe, Moon, Save, CopyX } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { Button } from '@corecat/ui/components/button'
import { Checkbox } from '@corecat/ui/components/checkbox'
import { Input } from '@corecat/ui/components/input'
import { ChangingWord } from '@corecat/ui/components/select'
import { Tooltips } from '@corecat/ui/components/tooltips'
import { browserLang, t, type Key, type Lang } from '../../lib/i18n'
import { dashboardKnown, dashboardOrigin, DEFAULT_ORIGIN } from '../../lib/env'
import { allowedSites, takeBack } from '../../lib/sites'
import { places, type View } from '../../lib/view'
import { Picker } from './Picker'

// (its window: the browser window it opened over)
let windowId: number | undefined
const ask = <T,>(cmd: string, args: object = {}) => chrome.runtime.sendMessage({ cmd, args: { windowId, ...args } }) as Promise<T>
const PRIVACY = 'https://tabcat.ghyeok.com/privacy'

type Front = { title: string; url: string; icon: string; saveable: boolean; dashboard: boolean } | null
type State = { view: View | null; to: string | null; tab: Front; last: boolean; dupes: number; sleepy: number; shortcut: string }

export function Popup() {
  const [view, setView] = useState<View | null | undefined>(undefined)
  const [tab, setTab] = useState<Front>(null)
  const [name, setName] = useState('')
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
    void chrome.windows.getCurrent().then((w) => { windowId = w.id; return ask<State>('popupState') }).then((s) => {
      const all = places(s.view)
      setView(s.view)
      setTab(s.tab)
      setName(s.tab?.title ?? '')
      setCanUndo(s.last)
      setCounts({ dupes: s.dupes, sleepy: s.sleepy })
      setShortcut(s.shortcut)
      // (first: the default group, else the last used (1.x); neither still there: the first group)
      setTo(all.find((p) => p.node.id === s.to)?.node.id ?? all[0]?.node.id ?? '')
      if (s.view) setCloseAfter(s.view.settings.closeOnSave)
      setMotion(s.view?.settings.motion)
      const theme = s.view?.settings.theme
      if (theme && theme !== 'system') document.documentElement.dataset.theme = theme
      document.documentElement.lang = s.view?.settings.language ?? browserLang()
    })
  }, [])
  const targets = useMemo(() => places(view ?? null), [view])

  const save = async (cmd: 'saveTab' | 'saveWindow') => {
    const r = await ask<{ n: number } | null>(cmd, { to: to || null, closeAfter, ...(cmd === 'saveTab' && { title: name }) })
    if (!r) return say('nothingToSave')
    setCanUndo(true)
    say(r.n === 1 ? 'savedOne' : 'savedMany', { n: r.n })
  }
  if (view === undefined) return null
  const saveable = !!tab?.saveable
  return (
    <main className="flex flex-col gap-2.5 p-3 text-sm">
      <header className="flex items-center gap-2 text-base font-semibold"><img src="/icon/32.png" alt="" className="size-5" />tabcat</header>

      {/* the tab in front (none on the dashboard itself, as 1.x) */}
      {!tab?.dashboard && (
        <section id="save-card" className="bg-card flex flex-col gap-2 rounded-lg border p-2.5 shadow-xs">
          <div className="current flex min-w-0 items-center gap-2">
            {tab?.icon ? <img id="cur-icon" src={tab.icon} alt="" className="size-[18px] flex-none rounded-[4px]" /> : <Globe id="cur-icon" className="text-muted-foreground size-[18px] flex-none" />}
            <Input
              id="cur-name" aria-label={t(lang, 'name')} placeholder={t(lang, 'name')} disabled={!saveable}
              value={saveable ? name : t(lang, 'cannotSave')} onChange={(e) => setName(e.target.value)}
              onKeyDown={(e) => { if (e.key === 'Enter' && saveable) void save('saveTab') }}
              className="h-8 min-w-0 flex-1 px-2 text-sm"
            />
          </div>
          {saveable && <div id="cur-url" className="text-muted-foreground -mt-1 truncate text-xs" title={tab!.url}>{tab!.url}</div>}
          <div className="flex flex-col gap-1">
            <span className="field-label text-xs font-semibold">{t(lang, 'saveTo')}</span>
            {view ? <Picker lang={lang} places={targets} value={to} onChange={setTo} /> : <p id="first-open" className="text-muted-foreground text-xs">{t(lang, 'firstOpen')}</p>}
          </div>
          <label className="flex items-center gap-2 text-xs"><Checkbox checked={closeAfter} onCheckedChange={(v) => setCloseAfter(v === true)} />{t(lang, 'closeAfter')}</label>
          <Button id="save-tab" disabled={!saveable} onClick={() => void save('saveTab')}><Save />{t(lang, 'saveTab')}</Button>
        </section>
      )}

      <div id="tools" className="grid grid-cols-2 gap-1.5">
        <Button id="save-window" variant="outline" className="col-span-2" title={t(lang, 'saveWindowTip')} onClick={() => void save('saveWindow')}><Save />{t(lang, 'saveWindow')}</Button>
        <Button id="suspend" variant="outline" className="h-auto min-h-9 whitespace-normal" title={t(lang, 'suspendTip')} disabled={!counts.sleepy}
          onClick={async () => { say('suspended', { n: await ask<number>('suspend') }); setCounts((c) => ({ ...c, sleepy: 0 })) }}>
          <Moon />{t(lang, 'suspend')} <span id="suspend-n" className="count bg-secondary text-muted-foreground rounded-full px-1.5 text-[11px] font-semibold tabular-nums">{counts.sleepy}</span>
        </Button>
        <Button id="dedupe" variant="outline" className="h-auto min-h-9 whitespace-normal" disabled={!counts.dupes}
          onClick={async () => { say('closedDupes', { n: await ask<number>('dedupe') }); setCounts((c) => ({ ...c, dupes: 0 })) }}>
          <CopyX />{t(lang, 'dedupe')} <span id="dedupe-n" className="count bg-secondary text-muted-foreground rounded-full px-1.5 text-[11px] font-semibold tabular-nums">{counts.dupes}</span>
        </Button>
      </div>
      <Button id="open" variant="ghost" size="sm" className="text-muted-foreground w-full text-xs" onClick={() => void ask('openDashboard').then(() => window.close())}>
        {t(lang, 'openDashboard')}{shortcut && <kbd id="open-key" className="rounded border px-1.5 font-[inherit] text-[11px]">{shortcut}</kbd>}
      </Button>
      <p role="status" className="text-muted-foreground flex min-h-5 items-center justify-center gap-1.5 text-xs">
        <ChangingWord text={status} />
        {canUndo && <Button id="undo" variant="link" size="sm" className="h-auto px-0 text-xs" onClick={async () => { await ask('undo'); setCanUndo(false); say('undone') }}>{t(lang, 'undo')}</Button>}
      </p>
      {sites.length > 0 && (
        <section id="sites" aria-label={t(lang, 'sitesTitle')} className="flex flex-col gap-1 border-t pt-2 text-xs">
          <h2 className="text-muted-foreground font-medium">{t(lang, 'sitesTitle')}</h2>
          {sites.map((site) => (
            <div key={site} className="site flex items-center gap-2" data-site={site}>
              <span className="min-w-0 flex-1 truncate" title={site}>{site.replace(/^https?:\/\//, '')}</span>
              <Button variant="link" size="sm" className="take-back h-auto px-0 text-xs" onClick={async () => { await takeBack(site); say('takenBack'); lookAtSites() }}>{t(lang, 'takeBack')}</Button>
            </div>
          ))}
          {dashAt !== DEFAULT_ORIGIN && <p id="dash-at" className="text-muted-foreground">{t(lang, 'sitesNote', { site: dashAt.replace(/^https?:\/\//, '') })}</p>}
        </section>
      )}
      <footer className="text-muted-foreground text-center text-[11px]"><a className="hover:text-foreground" href={PRIVACY} target="_blank" rel="noopener">{t(lang, 'privacy')}</a></footer>
      {/* (corecat's tooltips: a name cut short on "Save to" shows whole) */}
      <Tooltips />
    </main>
  )
}
