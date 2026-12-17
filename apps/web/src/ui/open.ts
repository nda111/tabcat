// Opening links: through the extension (beside the dashboard, in tab groups), or, without it, as the browser does (a new tab each)
import { toast } from 'sonner'
import * as ext from '../ext'
import { t } from '../i18n'
import { confirmDialog } from './Confirm'

const SCRIPTS = new Set(['javascript:', 'data:', 'vbscript:', 'blob:', 'filesystem:'])
/** Whether an address may be opened: not one that's a script or a page in itself. A link may be someone else's (a shared workspace's, a
 *  file's), and opened from here a script would run as the dashboard, with all it can reach. (Read as the browser reads it: spaces and
 *  line breaks in it, capitals) */
export function mayOpen(url: string) { try { return !SCRIPTS.has(new URL(url, location.href).protocol) } catch { return false } }

export async function openLinks(urls: string[], { active = false, newWindow = false, group }: { active?: boolean; newWindow?: boolean; group?: { id: string; title: string; color?: string } } = {}) {
  const all = urls.length
  urls = urls.filter(mayOpen)
  const not = all - urls.length
  if (not) toast(not === 1 ? t('notOpened1') : t('notOpened', { n: not }), { duration: 8000 })
  if (!urls.length) return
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
