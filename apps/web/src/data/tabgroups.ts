// Tab groups opened from a group or folder keep looking like it: when one's name, symbol or colour changes (a folder's colour: its
// group's), or it's deleted, the extension is told (tabGroupLooks), and it renames and recolours the tab groups it opened for it (its
// lib/tabgroups.ts: it knows which those are). A group or folder put back (an undo, Recently deleted) is told again, to be followed again.
import * as ext from '../ext'
import { walk, type Doc } from './model'
import * as store from './store'
import { tabGroupLook } from './tabs'

type Look = { title: string; color: string }
function looks(d: Doc) {
  const out = new Map<string, Look>()
  walk(d.workspaces, (n) => { if (n.type === 'group' || n.type === 'folder') out.set(n.id, tabGroupLook(d, n.id)!) })
  return out
}

export function watchTabGroups() {
  store.listen((after, steps, how, before) => {
    if (!steps.length || how.peer || !ext.can('tabGroups')) return // (another dashboard here told it already)
    const was = looks(before), now = looks(after)
    const told: Record<string, Look | null> = {}
    for (const [id, look] of was) {
      const next = now.get(id)
      if (!next) told[id] = null
      else if (next.title !== look.title || next.color !== look.color) told[id] = next
    }
    if (how.by === 'undo' || how.by === 'redo' || how.label === 'restore') for (const [id, look] of now) if (!was.has(id)) told[id] = look
    if (Object.keys(told).length) void ext.ask('tabGroupLooks', { looks: told }).catch(() => {})
  })
}
