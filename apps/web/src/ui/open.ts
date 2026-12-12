// Opening links: through the extension (beside the dashboard, in tab groups), or, without it, as the browser does (a new tab each)
import { toast } from 'sonner'
import * as ext from '../ext'
import { t } from '../i18n'
import { confirmDialog } from './Confirm'

export async function openLinks(urls: string[], { active = false, newWindow = false, group }: { active?: boolean; newWindow?: boolean; group?: { id: string; title: string; color?: string } } = {}) {
  // (many at once: asked first, as 1.x)
  if (urls.length > MANY && !(await confirmDialog({ title: t('openMany', { n: urls.length }), ok: t('openAll') }))) return
  if (ext.can('openUrls')) return void ext.ask('openUrls', { sets: [{ urls, ...(group && { id: group.id, title: group.title, color: group.color }) }], active, newWindow })
  // Without the extension, a tab each: a browser lets a click open one, the rest its pop-up blocker stops unless this site may open
  // pop-ups. Those stopped are counted, and told.
  let stopped = 0
  for (const u of urls) {
    const tab = window.open(u, '_blank')
    if (tab) tab.opener = null
    else stopped++
  }
  if (stopped) toast(t('popupsBlocked', { n: stopped }), { duration: 8000 })
}
const MANY = 20
