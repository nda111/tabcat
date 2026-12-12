// Starting: the extension looked for (a moment), the doc here read; the first time, 1.x's taken from the extension (or the starter one).
// Then what the extension kept for it (the outbox) taken, the popup's outline sent, and both again as things change.
import * as ext from './ext'
import { resolveLang, setLang } from './i18n'
import { takeLegacy } from './data/legacy'
import { takeOutbox } from './data/outbox'
import * as store from './data/store'
import { sendView } from './data/view'
import { counts, defaultDoc } from './data/model'
import * as idb from './data/idb'
import { tidyTrash } from './data/trash'
import { accountReady, startSync } from './data/sync'
import { watchTabGroups } from './data/tabgroups'
import './data/history'

const PRISTINE = 'pristine' // the starter doc, untouched: 1.x's may still take its place
export async function boot() {
  await ext.findExtension()
  let doc = await store.load()
  const untouched = doc && await idb.get<boolean>(PRISTINE)
  if (!doc || untouched) {
    const old = await takeLegacy()
    if (old) { doc = await store.start(old); await idb.del(PRISTINE) }
    else if (!doc) {
      setLang(resolveLang())
      doc = await store.start(defaultDoc())
      await idb.set(PRISTINE, true)
    }
  }
  setLang(resolveLang(doc!.look.language))
  store.listen((d, steps, how) => {
    if (how.by === 'user' && steps.length) void idb.del(PRISTINE)
    void sendView(d)
  })
  void sendView(doc!)
  void tidyTrash()
  startSync()
  watchTabGroups()
  void takeOutbox()
  ext.on('outbox', () => void takeOutbox())
  // (another account connected since this data was in step with the server: its data first, never the account before's shown)
  await accountReady()
  return store.current()
}
export { counts }
