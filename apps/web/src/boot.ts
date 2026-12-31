// Starting: the extension looked for (a moment), the doc here read; the first time, 1.x's taken from the extension (or the starter one).
// Then what the extension kept for it (the outbox) taken, the popup's outline sent, and both again as things change.
import * as ext from './ext'
import { toast } from 'sonner'
import { resolveLang, setLang, words } from './i18n'
import { alone, answeredSoon, heard1x, oldExtension, readLegacy, setLate, taken } from './data/legacy'
import { takeOutbox } from './data/outbox'
import * as store from './data/store'
import { sendView } from './data/view'
import { counts, defaultDoc, DEFAULT_LOOK, type Doc, type Look } from './data/model'
import * as idb from './data/idb'
import { tidyTrash } from './data/trash'
import { accountHere, accountReady, keepOld, startSync } from './data/sync'
import { watchTabGroups } from './data/tabgroups'
import { startPageTools } from './data/pageTools'
import { startViews } from './ui/views'
import './data/history'

const PRISTINE = 'pristine' // the starter doc, untouched: 1.x's may still take its place
// 1.x's extension asked, not answered yet, the board shown meanwhile. Still there the next time (the page closed before it was known):
// asked again, even if the board was changed since
const ASKING = 'legacy:asking'
const OWN = new Set(['user', 'import', 'outbox']) // (what makes the starter doc the person's)
let touched = false

const w = words(
  { kept: 'What tabcat 1.x had in this browser is kept aside', keptWhere: 'Settings > Data', notYet: 'Your account’s data isn’t here yet', notYetWhy: 'The server didn’t answer. It comes in by itself once it does.' },
  { kept: '이 브라우저에 있던 tabcat 1.x 데이터를 따로 보관했어요', keptWhere: '설정 > 데이터', notYet: '계정 데이터를 아직 받지 못했어요', notYetWhy: '서버가 답하지 않았어요. 서버가 답하면 자동으로 들어와요.' },
)

const first = (fn: () => Promise<void>): Promise<void> => navigator.locks?.request ? navigator.locks.request('tabcat:first', fn) as Promise<void> : fn()

export async function boot() {
  await ext.findExtension()
  let doc: Doc | null = null, ask = false
  // (one dashboard at a time: two opened at once in a browser never used start from one doc)
  await first(async () => {
    doc = await store.load()
    const untouched = !doc || !!(await idb.get<boolean>(PRISTINE))
    ask = untouched || !!(await idb.get<boolean>(ASKING))
    if (ask && await taken()) { ask = false; await idb.del(ASKING) }
    if (untouched) {
      if (ask) await idb.set(ASKING, true)
      if (ask && (ext.can('legacy') || await answeredSoon())) {
        const { old, slow } = await readLegacy()
        if (old) { doc = await store.start(old.doc); await idb.del(PRISTINE); await old.keep() }
        if (!slow) await idb.del(ASKING)
        ask = false
      }
      if (!doc) {
        setLang(resolveLang())
        doc = await store.start(defaultDoc())
        await idb.set(PRISTINE, true)
      }
    }
  })
  setLang(resolveLang(doc!.look.language))
  store.listen((d, steps, how) => {
    if (OWN.has(how.by) && steps.length) { touched = true; void idb.del(PRISTINE) }
    void sendView(d)
  })
  void sendView(doc!)
  void tidyTrash()
  const bare = !!(await idb.get<boolean>(PRISTINE))
  if (ask) setLate(takeLate())
  startSync()
  watchTabGroups()
  startPageTools()
  startViews()
  void takeOutbox()
  ext.on('outbox', () => void takeOutbox())
  // (another account connected since this data was in step with the server: its data first, never the account before's shown; nor the
  // starter board before an account's own)
  unreached = !(await accountReady(bare))
  return store.current()
}
let unreached = false
/** The dashboard is up (App.tsx): told if the account's data couldn't be had yet, so the board shown isn't it */
export function sayUnreached() {
  if (!unreached) return
  unreached = false
  toast(w('notYet'), { description: w('notYetWhy'), duration: 12000 })
}

/** 1.x's data, its extension answering after the board was shown (or asked again: see ASKING). In place of the starter board still
 *  untouched; changed meanwhile, beside it; an account's data here meanwhile, kept aside, for the person to put in */
async function takeLate() {
  if (!ext.can('legacy')) {
    void oldExtension().then((on) => { if (!on) void idb.del(ASKING) }) // (none here. Should it answer even later, it's heard all the same)
    await heard1x
  }
  const { old, slow } = await readLegacy()
  if (old) await alone(async () => {
    if (await taken()) return // (another dashboard here took it)
    if (await accountHere()) {
      await keepOld(old.doc)
      toast(w('kept'), { description: w('keptWhere'), duration: 12000 })
    } else {
      const starter = !!(await idb.get<boolean>(PRISTINE))
      await store.change((d) => { Object.assign(d, starter && !touched ? structuredClone(old.doc) : beside(old.doc, d)) }, { by: 'remote' })
      await idb.del(PRISTINE)
    }
    await old.keep()
  })
  if (!slow) await idb.del(ASKING)
}
/** 1.x's workspaces, then what's here that isn't 1.x's; 1.x's settings, but for those changed here */
function beside(old: Doc, here: Doc): Doc {
  const ids = new Set(old.workspaces.map((x) => x.id)), gone = new Set(old.trash.map((x) => x.id))
  const changed = Object.entries(here.look).filter(([k, v]) => JSON.stringify(v) !== JSON.stringify(DEFAULT_LOOK[k as keyof Look]))
  return {
    workspaces: [...structuredClone(old.workspaces), ...here.workspaces.filter((x) => !ids.has(x.id))],
    trash: [...here.trash.filter((x) => !gone.has(x.id)), ...structuredClone(old.trash)],
    look: { ...old.look, ...Object.fromEntries(changed) },
  }
}
export { counts }
