// Export and import (Settings > Data), as 1.x had them (web/js/app.js exportData, readJson): a data file is
//   { app: 'tabcat', kind: 'data', exportedAt, version: 1, workspaces: [Workspace, ...] }   (the workspaces picked, pruned to what was picked)
// and a settings file { app: 'tabcat', kind: 'settings', exportedAt, settings: { language, closeOnSave, groupTabs, theme, columns, fontScale } }.
// 1.x's files read as they are; imported workspaces are added beside what's there, with fresh ids, as one undo step.
import { words } from '../i18n'
import { DEFAULT_LOOK, MAX_COLUMNS, normalizeWorkspaces, reId, uid, type Look, type Workspace } from './model'
import { change } from './store'

const w = words({
  notJson: 'not a JSON file', noWorkspaces: 'no workspaces found', isSettings: 'this is a settings file; use Import settings',
  notSettings: 'not a tabcat settings file', noSettings: 'no valid settings found',
}, {
  notJson: 'JSON 파일이 아닙니다', noWorkspaces: '워크스페이스가 없습니다', isSettings: '설정 파일입니다. 설정 가져오기를 쓰세요',
  notSettings: 'tabcat 설정 파일이 아닙니다', noSettings: '쓸 수 있는 설정이 없습니다',
})

/** The data files' version (1.x's lib/store.js VERSION) */
export const DATA_VERSION = 1
const today = () => new Date().toISOString().slice(0, 10)
const slug = (s: string) => String(s).trim().replace(/[\\/:*?"<>|\s]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 40)

/** A file saved to the user's downloads */
export function download(name: string, payload: unknown) {
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' })
  const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(blob), download: name })
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 1000)
}
export async function readJson(file: Blob): Promise<Record<string, unknown>> {
  try { return JSON.parse(await file.text()) } catch { throw new Error(w('notJson')) }
}

/* ---------- data ---------- */

export const dataFile = (workspaces: Workspace[]) => ({ app: 'tabcat', kind: 'data', exportedAt: new Date().toISOString(), version: DATA_VERSION, workspaces })
export const dataFileName = (workspaces: Workspace[]) =>
  workspaces.length === 1 && slug(workspaces[0]!.name) ? `tabcat-${slug(workspaces[0]!.name)}-${today()}.json` : `tabcat-${today()}.json`

/** The workspaces in a data file (made sound), or why not */
export function workspacesIn(raw: Record<string, unknown>): Workspace[] {
  if (raw?.kind === 'settings') throw new Error(w('isSettings'))
  const list = normalizeWorkspaces(raw)
  if (!list.length) throw new Error(w('noWorkspaces'))
  return list
}

/** These added at the end, with fresh ids (one undo step); their ids */
export function importWorkspaces(list: Workspace[]) {
  const entry = uid()
  return change((d) => {
    const added = list.map((ws) => { const n = reId(ws); delete n.share; return n })
    d.workspaces.push(...added)
    return added.map((n) => n.id)
  }, { by: 'import', label: 'import', entry }).then((ids) => ({ ids, entry }))
}

/* ---------- settings ---------- */

// what a settings file holds, each with what it may be (1.x's SETTINGS_IO, the 2.0 ones: no accent, updates or auto-suspend)
const SETTINGS_IO: Partial<Record<keyof Look, (v: unknown) => boolean>> = {
  language: (v) => v === 'auto' || v === 'en' || v === 'ko',
  closeOnSave: (v) => typeof v === 'boolean',
  groupTabs: (v) => typeof v === 'boolean',
  theme: (v) => v === 'auto' || v === 'light' || v === 'dark',
  columns: (v) => Number.isInteger(v) && (v as number) >= 1 && (v as number) <= MAX_COLUMNS,
  fontScale: (v) => Number.isInteger(v) && (v as number) >= 0 && (v as number) <= 4,
}
export function settingsFile(look: Look) {
  const settings = Object.fromEntries(Object.keys(SETTINGS_IO).map((k) => [k, look[k as keyof Look]]))
  return { app: 'tabcat', kind: 'settings', exportedAt: new Date().toISOString(), settings }
}
export const settingsFileName = () => `tabcat-settings-${today()}.json`

/** The settings in a settings file (1.x's too: what 2.0 hasn't is left out), or why not */
export function settingsIn(raw: Record<string, unknown>): Partial<Look> {
  const s = raw?.settings as Record<string, unknown> | undefined
  if (raw?.kind !== 'settings' || !s || typeof s !== 'object') throw new Error(w('notSettings'))
  const patch = Object.fromEntries(Object.entries(SETTINGS_IO).filter(([k, ok]) => ok!(s[k])).map(([k]) => [k, s[k]]))
  if (!Object.keys(patch).length) throw new Error(w('noSettings'))
  return patch as Partial<Look>
}
/** These settings (one undo step) */
export const applySettings = (patch: Partial<Look>) => change((d) => { Object.assign(d.look, patch) }, { by: 'user', label: 'settings' })
/** Every option back to its default; the default group, and the data, stay */
export const resetSettings = () => applySettings(Object.fromEntries(Object.keys(SETTINGS_IO).map((k) => [k, DEFAULT_LOOK[k as keyof Look]])) as Partial<Look>)
