// The board's outline and the settings the extension acts on, left with it (06_v2_popup.md): its popup shows them with no dashboard
// open. Sent when it changes. No links.
import * as ext from '../ext'
import { resolveLang } from '../i18n'
import type { Doc, Node } from './model'
import { local } from './store'

type Outline = { id: string; type: string; name: string; symbol?: string; color?: string; kids?: Outline[] }
function outline(n: Node): Outline | null {
  if (n.type === 'link') return null
  const kids = (n.type === 'workspace' ? n.categories : n.type === 'category' ? n.groups : n.items).map(outline).filter((x): x is Outline => !!x)
  return { id: n.id, type: n.type, name: n.name, ...('symbol' in n && n.symbol ? { symbol: n.symbol as string } : {}), ...(n.type === 'group' && n.color ? { color: n.color } : {}), ...(kids.length ? { kids } : {}) }
}
let last = ''
export async function sendView(doc: Doc) {
  if (!ext.can('view')) return
  const view = {
    workspaces: doc.workspaces.filter((w) => !w.stub).map(outline),
    settings: { closeOnSave: doc.look.closeOnSave, pinnedDashboard: local().pinnedDashboard, language: resolveLang(doc.look.language), theme: doc.look.theme === 'auto' ? 'system' : doc.look.theme, defaultGroupId: doc.look.defaultGroupId, motion: doc.look.motion === 'system' ? 'system' : 'on' },
  }
  const text = JSON.stringify(view)
  if (text === last) return
  last = text
  await ext.ask('setView', view).catch(() => { last = '' })
}
