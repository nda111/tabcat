// What was saved from the extension's popup, menu or a shortcut while it waited for the dashboard (06_v2_popup.md): put on the board,
// then the extension told it's taken. An undo of one taken already: what it added, out again.
import * as ext from '../ext'
import { t } from '../i18n'
import * as idb from './idb'
import { ensureGroup, insertNode, locate, makeGroup, makeLink, removeNode } from './model'
import { change } from './store'

type SavedTab = { url: string; title: string; icon: string }
type Sent = { id: string; at: number; kind: 'save'; to: string | null; newGroup?: boolean; tabs: SavedTab[] } | { id: string; at: number; kind: 'undo'; of: string }
const ADDED = 'outbox:added' // outbox id -> the ids it added (for an undo of it)

const stamp = (at: number) => {
  const d = new Date(at), p = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

let busy: Promise<unknown> = Promise.resolve()
export function takeOutbox() {
  busy = busy.then(async () => {
    if (!ext.can('outbox')) return
    const items = await ext.ask<Sent[]>('outbox').catch(() => [] as Sent[])
    if (!items.length) return
    const added = (await idb.get<Record<string, string[]>>(ADDED)) ?? {}
    await change((d) => {
      for (const it of items) {
        if (it.kind === 'undo') {
          for (const id of added[it.of] ?? []) removeNode(d, id)
          delete added[it.of]
          continue
        }
        const links = it.tabs.filter((x) => x.url).map((x) => makeLink({ url: x.url, name: x.title || x.url, icon: x.icon }))
        if (!links.length) continue
        // (to: the group or folder the extension chose: the one picked in its popup, else the default group, else the last used. Gone
        // since, or none: the default group here)
        const to = it.to ? locate(d, it.to) : null
        let parent = to && (to.node.type === 'group' || to.node.type === 'folder') ? it.to : null
        const ids = links.map((l) => l.id)
        if (it.newGroup || !parent) {
          const into = parent ?? ensureGroup(d, d.look.defaultGroupId, { allowFolder: true })
          if (it.newGroup) {
            // (a window's tabs: a new group of their own, in that one's category)
            const cat = locate(d, into)!.ancestors.find((a) => a.type === 'category') ?? locate(d, into)!.parent
            const g = makeGroup({ name: t('savedAt', { date: stamp(it.at) }) })
            insertNode(d, cat!.id, g)
            parent = g.id
            ids.unshift(g.id)
          } else parent = into
        }
        for (const l of links) insertNode(d, parent, l)
        added[it.id] = it.newGroup ? [ids[0]!] : ids
      }
    }, { by: 'outbox' })
    await idb.set(ADDED, added)
    await ext.ask('taken', { ids: items.map((x) => x.id) })
  }).catch(() => {})
  return busy
}
