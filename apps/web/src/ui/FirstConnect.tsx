// The first connect (04_v2_decisions.md section 2): this browser has data of its own and the account has some too; how to put them
// together. The question is corecat's (@corecat/ui/first-connect: FirstConnectDialog, on its ChoiceDialog), in tabcat's nouns and, where
// tabcat says it otherwise, its words; `FirstConnectHost` asks it when sync.ts wants it. For Settings: `KeptData`, what was kept aside in
// this browser then (corecat's KeptAside over sync.ts's createAside), and `SavedOnServer`, the account's earlier data the server saved
// (before this browser's replaced it, or an earlier copy was put back), each to put back (one undo step) or delete.
import { useEffect, useState, useSyncExternalStore } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { toast } from 'sonner'
import { Button } from '@corecat/ui/components/button'
import { FirstConnectDialog, KeptAside, type Nouns } from '@corecat/ui/first-connect'
import { fade } from '@corecat/ui/motion'
import { dropSaved, firstDone, kept, restoreSaved, savedOnServer, setAsker, sizeOf, useAside, type FirstChoice, type FirstInfo, type Saved } from '../data/sync'
import { useConn } from '../data/hub'
import { currentLang, words } from '../i18n'
import { confirmDialog } from './Confirm'
import { undoToast } from './undo'
import './account.css'

const fading = { variants: fade, initial: 'hidden', animate: 'shown', exit: 'gone' } as const

// ---------- tabcat's ----------
// (corecat's words, with tabcat's nouns; tabcat's own only where it says more: merge names what is merged, the warning offers Undo and
// says the server keeps the account's data too)
const w = words({
  root: 'workspace', roots: 'workspaces',
  size: '{w} workspaces, {l} links', size1: '1 workspace, {l} links',
  mergeText: 'Workspaces, categories, groups and folders with the same name become one; a link already in its group isn’t added again.',
  sureText: 'Everything in your account now, on every device connected to it, is replaced by this browser’s data, and your other devices lose what they have. Your account’s current data is saved on the server and kept in this browser (Settings) to put back, and Undo takes it back at once.',
  doneImport: 'This browser’s data is in your account, as a new workspace', doneMerge: 'This browser’s data is merged into your account’s',
  doneReplace: 'Your account’s data is now this browser’s', doneKeep: 'Your account’s data is shown; this browser’s is kept aside (Settings)',
  asideImported: 'Imported as a new workspace', asidePutBackDone: 'Your account’s earlier data is back',
  // saved on the server
  savedTitle: 'Saved on the server',
  savedreplace: 'Your account’s data before this browser’s replaced it, {date}', savedrestore: 'Your account’s data before an earlier copy was put back, {date}',
  'savedput back': 'Your account’s data before kept data was put back, {date}', savedother: 'Your account’s data, {date}',
  savedPutBack: 'Put back', savedDelete: 'Delete', savedBack: 'Your account’s data from {date} is back', savedNothing: 'That copy has nothing to put back',
  savedDeleteTitle: 'Delete this saved copy?', savedDeleteText: 'The server won’t keep it any more: it can’t be put back.',
  savedFailed: 'The server couldn’t be asked now',
}, {
  root: '워크스페이스', roots: '워크스페이스',
  size: '워크스페이스 {w}개, 링크 {l}개', size1: '워크스페이스 1개, 링크 {l}개',
  mergeText: '이름이 같은 워크스페이스, 카테고리, 그룹, 폴더를 하나로 합쳐요. 그룹에 이미 있는 링크는 다시 넣지 않아요.',
  sureText: '지금 계정에 있는 모든 것이, 연결된 모든 기기에서, 이 브라우저의 데이터로 바뀌고 다른 기기에 있던 것은 사라져요. 계정의 지금 데이터는 서버에 저장하고 이 브라우저에도 보관해 두어(설정) 되돌릴 수 있고, 실행 취소로 바로 되돌릴 수도 있어요.',
  doneImport: '이 브라우저의 데이터를 계정에 새 워크스페이스로 넣었어요', doneMerge: '이 브라우저의 데이터를 계정에 합쳤어요',
  doneReplace: '계정의 데이터를 이 브라우저의 데이터로 바꿨어요', doneKeep: '계정의 데이터를 보여 줘요. 이 브라우저의 데이터는 보관해 두었어요(설정)',
  asideImported: '새 워크스페이스로 가져왔어요', asidePutBackDone: '계정의 예전 데이터를 되돌렸어요',
  savedTitle: '서버에 저장된 이전 데이터',
  savedreplace: '이 브라우저의 데이터로 바꾸기 전 계정의 데이터, {date}', savedrestore: '이전 데이터를 되돌리기 전 계정의 데이터, {date}',
  'savedput back': '보관한 데이터를 되돌리기 전 계정의 데이터, {date}', savedother: '계정의 데이터, {date}',
  savedPutBack: '되돌리기', savedDelete: '삭제', savedBack: '{date}의 계정 데이터를 되돌렸어요', savedNothing: '그 저장본에는 되돌릴 것이 없어요',
  savedDeleteTitle: '이 저장본을 삭제할까요?', savedDeleteText: '서버가 더는 보관하지 않아서 되돌릴 수 없어요.',
  savedFailed: '지금 서버에 물을 수 없어요',
})
const nouns = (): Nouns => ({ root: w('root'), roots: w('roots') })
const own = () => ({ mergeText: w('mergeText'), sureText: w('sureText') })

const sizeText = (d: FirstInfo['mine']) => { const s = sizeOf(d); return s.workspaces === 1 ? w('size1', { l: s.links }) : w('size', { w: s.workspaces, l: s.links }) }

let asking: { info: FirstInfo; done: (c: FirstChoice | null) => void } | null = null
const listeners = new Set<() => void>()
const tell = () => { for (const l of listeners) l() }
// (sync.ts asks; the host, once it's on the page, shows it: asked before that, it waits)
setAsker((info) => new Promise((done) => { asking = { info, done }; tell() }))
firstDone.add((how) => {
  if (how === 'import') undoToast(w('doneImport'))
  else if (how === 'merge') undoToast(w('doneMerge'))
  else if (how === 'replace') undoToast(w('doneReplace'))
  else if (how === 'keep') toast(w('doneKeep'))
})

/** The question, when sync.ts asks it (mounted once, with the account dialog) */
export function FirstConnectHost() {
  const a = useSyncExternalStore((fn) => { listeners.add(fn); return () => { listeners.delete(fn) } }, () => asking)
  const [shown, setShown] = useState<FirstInfo | null>(null)
  useEffect(() => { if (a) setShown(a.info) }, [a])
  const answer = (c: FirstChoice | null) => { const x = asking; asking = null; tell(); x?.done(c) }
  const info = a?.info ?? shown
  if (!info) return null
  return (
    <FirstConnectDialog
      open={!!a} lang={currentLang()} nouns={nouns()} words={own()}
      mine={sizeText(info.mine)} theirs={sizeText(info.theirs)} server={info.server}
      onChoose={(k) => answer(k)} onLater={() => answer(null)}
    />
  )
}

// ---------- for Settings ----------
/** What the first connect kept aside in this browser, each to put in (import, or put back) or delete; nothing kept: nothing shown */
export function KeptData() {
  return (
    <KeptAside
      store={kept} lang={currentLang()} nouns={nouns()} words={own()} size={sizeText} confirm={confirmDialog}
      use={(a) => useAside(a.id).then(() => undoToast(w(a.kind === 'browser' ? 'asideImported' : 'asidePutBackDone')))}
    />
  )
}

/** The account's earlier data the server saved, newest first, each to put back (one undo step) or delete; not connected, or none: nothing */
export function SavedOnServer() {
  const c = useConn()
  const on = !!c.hub.server && !!c.hub.user
  const [list, setList] = useState<Saved[]>([])
  const look = () => savedOnServer().then(setList, () => setList([]))
  useEffect(() => { if (on) void look(); else setList([]) }, [on, c.hub.user?.id])
  if (!on || !list.length) return null
  const lang = currentLang()
  const date = (at: number) => new Date(at * 1000).toLocaleString(lang, { dateStyle: 'medium', timeStyle: 'short' })
  const what = (s: Saved) => w((['replace', 'restore', 'put back'].includes(s.why) ? `saved${s.why}` : 'savedother') as 'savedother', { date: date(s.at) })
  const back = async (s: Saved) => {
    try {
      if (!(await restoreSaved(s.id))) return void toast(w('savedNothing'))
      undoToast(w('savedBack', { date: date(s.at) }))
      await look()
    } catch (e) { console.warn(e); toast(w('savedFailed')) }
  }
  const drop = async (s: Saved) => {
    if (!(await confirmDialog({ title: w('savedDeleteTitle'), text: w('savedDeleteText'), ok: w('savedDelete'), danger: true }))) return
    try { await dropSaved(s.id); await look() } catch (e) { console.warn(e); toast(w('savedFailed')) }
  }
  return (
    <section className="corecat-kept saved-on-server" id="saved-on-server">
      <h4>{w('savedTitle')}</h4>
      <AnimatePresence initial={false}>
        {list.map((s) => (
          <motion.div key={s.id} className="corecat-kept-row saved-row" data-why={s.why} layout {...fading}>
            <span className="corecat-kept-words"><span>{what(s)}</span></span>
            <Button size="sm" variant="outline" className="saved-use" onClick={() => void back(s)}>{w('savedPutBack')}</Button>
            <Button size="sm" variant="ghost" className="saved-drop" onClick={() => void drop(s)}>{w('savedDelete')}</Button>
          </motion.div>
        ))}
      </AnimatePresence>
    </section>
  )
}
