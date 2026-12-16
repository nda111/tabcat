// The person's files on their CSW Studio server (My files, dbcat's: one drive for every app), for tabcat's exports and imports (Settings >
// Data): beside a download and an upload, a file saved there, or picked there, in corecat's dialogs (@corecat/ui/drive; DriveHost in
// App.tsx). tabcat keeps nothing of them: an export is a file of the person's from then on, an import is read once.
import { useSyncExternalStore } from 'react'
import { createFiles, FilesError } from '@corecat/client/files'
import { pickFile, pickFolder } from '@corecat/ui/drive'
import { onConn, state } from './hub'

export const files = createFiles('tabcat')
/** Where the dialogs start: tabcat's own folder in My files (made as something's first saved in it) */
const START = ['AppData', 'tabcat']
const JSON_TYPE = 'application/json'

// ---- whether it's there: connected, the server has dbcat (not turned off), and tabcat reaches My files. Asked once for each account
let there = false, of = ''
const listeners = new Set<() => void>()
const set = (now: boolean) => { if (there !== now) { there = now; for (const l of listeners) l() } }
/** (asked again at the connection's next change, or as Settings opens, if the server couldn't be asked) */
export async function lookForDrive() {
  const { hub } = state()
  const key = hub.server && hub.apps.dbcat ? `${hub.server} ${hub.user?.id ?? ''}` : ''
  if (key === of) return
  of = key
  set(false)
  if (!key) return
  const got = await files.spaces().then((all) => all.some((s) => s.space === 'files'), (e) => (e instanceof FilesError && e.status >= 400 && e.status < 500 ? false : null))
  if (of !== key) return // (another account's since)
  if (got === null) of = ''
  else set(got)
}
onConn(() => void lookForDrive())
export const useDrive = () => useSyncExternalStore((l) => { listeners.add(l); return () => { listeners.delete(l) } }, () => there)

/** An export saved where the person says (a name there already: a new version of it, or both kept). Its name as saved, or null: called off */
export async function saveToDrive(name: string, payload: unknown, title: string): Promise<string | null> {
  const to = await pickFolder({ name, start: START, title })
  if (!to) return null
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: JSON_TYPE })
  return (await files.upload(blob, { ...to.upload, type: JSON_TYPE })).name
}

/** A JSON file picked there, read (locked: what's in it isn't readable here, `blob` null); null: called off */
export async function readFromDrive(title: string, ok: string): Promise<{ name: string; blob: Blob | null } | null> {
  const node = (await pickFile({ type: JSON_TYPE, start: START, title, ok, upload: false }))?.[0]
  if (!node) return null
  return { name: node.name, blob: node.locked ? null : await files.read(node.id) }
}
