// "Allow tabcat on this site?": the dashboard at a server's own site opens this (web accessible: family.allow in @corecat/client, with
// ?site=<its origin>). Any page could open it, so the site is shown as it is and nothing happens until the person clicks Allow here,
// a window of the extension's own; the browser then asks for that site itself (an optional host permission). Allowed: the connection
// script goes in that site's pages, it becomes the extension's dashboard (lib/sites.ts), and its pages open now load again with it.
import { useEffect, useState } from 'react'
import { siteAsked } from '@corecat/extension/sites'
import { Button } from '@corecat/ui/components/button'
import { ChangingWord } from '@corecat/ui/components/select'
import { browserLang, t, type Key, type Lang } from '../../lib/i18n'
import { allowedSites, allowHere } from '../../lib/sites'
import { loadView } from '../../lib/view'

type Said = { key: Key; why?: string; ok?: boolean }

export function Allow() {
  const site = siteAsked()
  const [lang, setLang] = useState<Lang | null>(null)
  const [said, setSaid] = useState<Said | null>(null)
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    void loadView().then(async (view) => {
      const l = view?.settings.language ?? browserLang()
      document.documentElement.lang = l
      const theme = view?.settings.theme
      if (theme && theme !== 'system') document.documentElement.dataset.theme = theme
      setLang(l)
      if (!site) setSaid({ key: 'noSite' })
      else if ((await allowedSites()).includes(site)) setSaid({ key: 'allowedBefore', ok: true })
    })
    const esc = (e: KeyboardEvent) => { if (e.key === 'Escape') window.close() }
    addEventListener('keydown', esc)
    return () => removeEventListener('keydown', esc)
  }, [site])
  if (!lang) return null

  const allow = () => {
    if (!site) return
    setBusy(true)
    // (straight from the click: the browser's prompt needs its moment)
    void allowHere(site).then(async (ok) => {
      setSaid(ok ? { key: 'allowed', ok: true } : { key: 'denied' })
      if (ok) { // (the site's pages open now: loaded again, the connection script in them)
        for (const tab of await chrome.tabs.query({})) {
          try { if (tab.id != null && tab.url && new URL(tab.url).origin === site) await chrome.tabs.reload(tab.id) } catch { /* not an address */ }
        }
      }
    }, (e) => setSaid({ key: 'failed', why: e instanceof Error ? e.message : String(e) })).finally(() => setBusy(false))
  }
  const done = said?.ok
  return (
    <main className="flex w-full max-w-sm flex-col gap-4 p-6 text-sm">
      <header className="flex items-center gap-2 text-base font-semibold text-primary"><img src="/icon/32.png" alt="" className="size-6" />tabcat</header>
      <h1 className="text-lg font-semibold">{t(lang, 'allowTitle')}</h1>
      {site && <p id="allow-site" className="rounded-md border bg-muted px-3 py-2 font-medium">{site}</p>}
      <p className="text-muted-foreground">{t(lang, 'allowText')}</p>
      {!done && site && <p className="text-muted-foreground">{t(lang, 'allowNext')}</p>}
      <p id="allow-result" role="status" data-ok={said ? String(!!said.ok) : undefined} className={said && !said.ok ? 'text-destructive' : ''}>
        <ChangingWord text={said ? t(lang, said.key, { why: said.why ?? '' }) : ''} />
      </p>
      <div className="flex justify-end gap-2">
        {done
          ? <Button id="allow-close" onClick={() => window.close()}>{t(lang, 'close')}</Button>
          : <>
            <Button id="allow-cancel" variant="ghost" onClick={() => window.close()}>{t(lang, 'cancel')}</Button>
            <Button id="allow-go" disabled={!site || busy} onClick={allow} autoFocus>{t(lang, 'allow')}</Button>
          </>}
      </div>
    </main>
  )
}
