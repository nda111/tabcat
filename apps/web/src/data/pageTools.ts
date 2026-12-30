// The tools this dashboard answers for tabcat's plugin (corecat 1.13's page tools; the plugin's page_tools.py): opening and closing tabs
// in this browser, going to one, moving, suspending and resuming them, closing a window: through the extension, as the open tabs panel
// does. The server asks the account's newest open dashboard. Each is one
// step: what was opened or closed is given back (`undo.changes`), and an undo, handed here again, closes the tabs opened or opens again
// those closed, where they were. A tab is found again by its id, else by its address (its window's first): an undo and a redo give tabs
// new ids. Nothing goes into the dashboard's own undo history: the step is askcat's.
import { PageToolError, servePageTools } from '@corecat/client'
import * as ext from '../ext'
import { allLinks } from '../ui/links'
import { mayOpen } from '../ui/open'
import { locate } from './model'
import * as store from './store'
import type { TabInfo } from './store'
import { forget, refresh, tabGroupLook, type Open } from './tabs'

type Lang = 'en' | 'ko'
const say = (lang: Lang, en: string, ko: string) => (lang === 'ko' ? ko : en)
const MOST = 100
type Change = { part: 'tabs'; did: 'open' | 'close' | 'move' | 'suspend' | 'wake'; tabs: TabInfo[]; to?: { newWindow?: boolean; before?: string } }
type OpenSet = { urls: string[]; id?: string; title?: string; color?: string }

const strings = (v: unknown) => (Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string' && !!x.trim()).map((x) => x.trim()) : [])
const quote = (s: string) => `“${s}”`
const tabsEn = (n: number) => (n === 1 ? 'a tab' : `${n} tabs`)

function need(cap: string, lang: Lang) {
  if (!ext.can(cap)) throw new PageToolError('no-page', say(lang, "The newest tabcat page is open in a browser without tabcat's extension (or one that can't do this): open tabcat in a browser with it, then ask again.",
    '가장 최근에 연 tabcat 페이지가 tabcat 확장이 없는 브라우저에 있어요. 확장이 있는 브라우저에서 tabcat을 연 다음 다시 물어봐 주세요.'))
}
async function opened(): Promise<Open> {
  const o = await ext.ask<Open>('getTabs').catch(() => null)
  if (!o) throw new PageToolError('failed', 'The extension did not answer.')
  return o
}
const everyTab = (o: Open) => o.windows.flatMap((w) => w.tabs.map((t) => ({ ...t, group: w.groups.find((g) => g.id === t.groupId) })))
const info = (t: ReturnType<typeof everyTab>[number]): TabInfo => ({ id: t.id, url: t.url, windowId: t.windowId, index: t.index, pinned: t.pinned, groupId: t.groupId,
  ...(t.group ? { group: { title: t.group.title, color: t.group.color } } : {}) } as TabInfo)

/* ---------- open ---------- */

function openPlan(args: Record<string, unknown>, lang: Lang) {
  const d = store.current()
  const sets: OpenSet[] = []
  const loose = strings(args.urls).filter(mayOpen)
  const names: string[] = [...loose]
  const marks: string[] = []
  for (const id of strings(args.ids)) {
    const n = locate(d, id)?.node
    if (!n) throw new PageToolError('not-found', `No saved tab, group or folder has the id ${id}. Use tabcat_search first.`)
    if (n.type === 'link') { if (mayOpen(n.url)) { loose.push(n.url); names.push(n.name || n.url); marks.push(n.id) } }
    else if (n.type === 'group' || n.type === 'folder') {
      const urls = allLinks(n.items).map((l) => l.url).filter(mayOpen)
      if (!urls.length) continue
      const look = d.look.groupTabs ? tabGroupLook(d, id) : null
      sets.push(look ? { urls, id, ...look } : { urls })
      names.push(say(lang, `${quote(n.name)} (${urls.length} tabs)`, `${quote(n.name)} (탭 ${urls.length}개)`))
      marks.push(n.id)
    } else throw new PageToolError('bad-args', 'A workspace or a category is not opened at once: give its groups.')
  }
  if (loose.length) sets.unshift({ urls: loose })
  const n = sets.reduce((k, s) => k + s.urls.length, 0)
  if (!n) throw new PageToolError('bad-args', 'Nothing to open: give addresses (urls) or saved tabs, groups or folders (ids).')
  if (n > MOST) throw new PageToolError('too-big', `That is ${n} tabs: at most ${MOST} are opened at once.`)
  return { sets, n, names, marks, newWindow: args.new_window === true }
}

async function openTabs(args: Record<string, unknown>, lang: Lang) {
  need('openUrls', lang)
  need('tabs', lang)
  const p = openPlan(args, lang)
  const before = new Set(everyTab(await opened()).map((t) => t.id))
  await ext.ask('openUrls', { sets: p.sets, newWindow: p.newWindow, active: false })
  const tabs = everyTab(await opened()).filter((t) => !before.has(t.id)).map(info)
  void refresh()
  return {
    text: say(lang, `Opened ${tabsEn(tabs.length)}.`, `탭 ${tabs.length}개를 열었어요.`),
    data: { opened: tabs.length },
    undo: { label: { en: `Open ${tabsEn(tabs.length)}`, ko: `탭 ${tabs.length}개 열기` }, changes: tabs.length ? [{ part: 'tabs', did: 'open', tabs } satisfies Change] : [] },
  }
}

/* ---------- close ---------- */

async function closePlan(args: Record<string, unknown>, lang: Lang) {
  need('tabs', lang)
  const all = everyTab(await opened())
  if (args.duplicates === true) {
    const seen = new Map<string, number>()
    const key = (u: string) => u.replace(/#.*$/, '')
    for (const t of all) seen.set(key(t.url), (seen.get(key(t.url)) ?? 0) + 1)
    const dupes = [...seen.values()].reduce((k, v) => k + v - 1, 0)
    return { dupes, tabs: [] as typeof all }
  }
  const want = new Set(strings(args.urls))
  if (!want.size) throw new PageToolError('bad-args', 'Say which: their addresses (urls), or duplicates: true.')
  const tabs = all.filter((t) => want.has(t.url))
  if (!tabs.length) throw new PageToolError('not-found', 'No tab is open at those addresses here. Use tabcat_list_tabs to see what is open.')
  return { dupes: 0, tabs }
}

async function closeCard(args: Record<string, unknown>, lang: Lang) {
  const p = await closePlan(args, lang)
  if (args.duplicates === true) return { text: say(lang, `Close ${p.dupes === 1 ? 'a duplicate tab' : `${p.dupes} duplicate tabs`} in this browser (each address's active tab kept).`, `이 브라우저의 중복 탭 ${p.dupes}개 닫기 (주소마다 활성 탭은 남겨요).`) }
  const lines = p.tabs.slice(0, 30).map((t) => `- ${t.title || t.url}`).join('\n') + (p.tabs.length > 30 ? `\n… (+${p.tabs.length - 30})` : '')
  return { text: say(lang, `Close ${tabsEn(p.tabs.length)} in this browser:\n`, `이 브라우저의 탭 ${p.tabs.length}개 닫기:\n`) + lines }
}

async function closeTabs(args: Record<string, unknown>, lang: Lang) {
  const p = await closePlan(args, lang)
  let closed: TabInfo[] | null
  if (args.duplicates === true) { need('dedupe', lang); closed = await ext.ask<TabInfo[]>('closeDuplicates').catch(() => null) }
  else {
    need('closeTabs', lang)
    const ids = p.tabs.map((t) => t.id)
    forget(ids)
    closed = await ext.ask<TabInfo[]>('closeTabs', { tabIds: ids }).catch(() => null)
  }
  void refresh()
  const tabs = closed ?? []
  return {
    text: say(lang, `Closed ${tabsEn(tabs.length)}.`, `탭 ${tabs.length}개를 닫았어요.`),
    data: { closed: tabs.length },
    undo: { label: { en: `Close ${tabsEn(tabs.length)}`, ko: `탭 ${tabs.length}개 닫기` }, changes: tabs.length ? [{ part: 'tabs', did: 'close', tabs } satisfies Change] : [] },
  }
}

/* ---------- undo, redo ---------- */

/** These tabs found again now, each by its id (with its address), else by its address in its window, else anywhere */
function findAgain(tabs: TabInfo[], all: ReturnType<typeof everyTab>) {
  const taken = new Set<number>()
  const pick = (f: (t: (typeof all)[number]) => boolean) => all.find((t) => !taken.has(t.id) && f(t))
  const found: { was: TabInfo; now: (typeof all)[number] }[] = []
  const skipped: { id: string; why: string }[] = []
  for (const x of tabs) {
    const t = pick((t) => t.id === x.id && t.url === x.url) ?? pick((t) => t.url === x.url && t.windowId === x.windowId) ?? pick((t) => t.url === x.url)
    if (t) { taken.add(t.id); found.push({ was: x, now: t }) } else skipped.push({ id: x.url, why: 'not open now' })
  }
  return { found, skipped }
}
/** These tabs closed again */
async function closeAgain(tabs: TabInfo[]) {
  const { found, skipped } = findAgain(tabs, everyTab(await opened()))
  const ids = found.map((f) => f.now.id)
  if (ids.length) { need('closeTabs', 'en'); forget(ids); await ext.ask('closeTabs', { tabIds: ids }).catch(() => {}) }
  return { done: ids.length, skipped }
}
/** These tabs suspended (discard) or loaded again (wake) */
async function sleepAgain(tabs: TabInfo[], how: 'discardTabs' | 'wakeTabs') {
  const { found, skipped } = findAgain(tabs, everyTab(await opened()))
  const ids = found.map((f) => f.now.id)
  const n = ids.length ? await ext.ask<number>(how, { tabIds: ids }).catch(() => 0) : 0
  return { done: n ?? 0, skipped }
}
/** Moved tabs put back where they were (their window, their place), the leftmost first */
async function moveBack(tabs: TabInfo[]) {
  const { found, skipped } = findAgain(tabs, everyTab(await opened()))
  for (const f of [...found].sort((a, b) => a.was.windowId - b.was.windowId || a.was.index - b.was.index)) {
    await ext.ask('moveTabs', { tabIds: [f.now.id], windowId: f.was.windowId, index: f.was.index }).catch(() => {})
  }
  return { done: found.length, skipped }
}
/** Tabs moved as asked again */
async function moveAgain(tabs: TabInfo[], to: NonNullable<Change['to']>) {
  const all = everyTab(await opened())
  const { found, skipped } = findAgain(tabs, all)
  const ids = found.map((f) => f.now.id)
  if (!ids.length) return { done: 0, skipped }
  if (to.newWindow) { await ext.ask('moveToNewWindow', { tabIds: ids }).catch(() => {}); return { done: ids.length, skipped } }
  const before = all.find((t) => t.url === to.before && !ids.includes(t.id))
  if (!before) return { done: 0, skipped: [...skipped, { id: to.before ?? '', why: 'the tab they went before is not open now' }] }
  await ext.ask('moveTabs', { tabIds: ids, windowId: before.windowId, index: before.index }).catch(() => {})
  return { done: ids.length, skipped }
}

/* ---------- go to, move, suspend, resume, close a window ---------- */

function atUrls(all: ReturnType<typeof everyTab>, urls: string[], lang: Lang) {
  const want = new Set(urls)
  if (!want.size) throw new PageToolError('bad-args', 'Say which tabs: their addresses (urls).')
  const tabs = all.filter((t) => want.has(t.url))
  if (!tabs.length) throw new PageToolError('not-found', say(lang, 'No tab is open at those addresses here. Use tabcat_list_tabs to see what is open.', '이 브라우저에는 그 주소로 열린 탭이 없어요.'))
  return tabs
}
const listed = (tabs: { title: string; url: string }[]) => tabs.slice(0, 30).map((t) => `- ${t.title || t.url}`).join('\n') + (tabs.length > 30 ? `\n… (+${tabs.length - 30})` : '')
const step = (did: Change['did'], tabs: TabInfo[], en: string, ko: string, to?: Change['to']) =>
  ({ label: { en, ko }, changes: tabs.length ? [{ part: 'tabs', did, tabs, ...(to ? { to } : {}) } satisfies Change] : [] })

async function focusPlan(args: Record<string, unknown>, lang: Lang) {
  need('tabs', lang)
  return atUrls(everyTab(await opened()), strings([args.url]), lang)[0]!
}

async function movePlan(args: Record<string, unknown>, lang: Lang) {
  need('moveTabs', lang)
  const all = everyTab(await opened())
  const tabs = atUrls(all, strings(args.urls), lang)
  const newWindow = args.new_window === true
  const before = !newWindow && typeof args.before === 'string' ? all.find((t) => t.url === args.before && !tabs.includes(t)) : undefined
  if (!newWindow && !before) throw new PageToolError(typeof args.before === 'string' ? 'not-found' : 'bad-args', 'Say where: before (the address of an open tab that isn\'t moved), or new_window: true.')
  return { tabs, newWindow, before }
}

async function sleepPlan(args: Record<string, unknown>, lang: Lang, wake: boolean) {
  need(wake ? 'tabs' : 'suspend', lang)
  const all = everyTab(await opened())
  if (!wake && args.all === true) return { tabs: all.filter((t) => !t.discarded && !t.active && !t.audible), all: true }
  const tabs = atUrls(all, strings(args.urls), lang).filter((t) => (wake ? t.discarded : !t.discarded && !t.active))
  if (!tabs.length) throw new PageToolError('bad-args', wake ? 'None of them is suspended.' : 'None of them can be suspended (each is suspended already, or the one shown).')
  return { tabs, all: false }
}

async function windowPlan(args: Record<string, unknown>, lang: Lang) {
  need('closeTabs', lang)
  const o = await opened()
  const t = atUrls(everyTab(o), strings([args.url]), lang)[0]!
  if (t.windowId === o.currentWindowId) throw new PageToolError('bad-args', say(lang, "That is the window tabcat's dashboard is open in: close its tabs instead.", 'tabcat 대시보드가 열린 창이에요. 대신 그 탭들을 닫아 주세요.'))
  return o.windows.find((w) => w.id === t.windowId)!
}

const tools = {
  focus_tab: {
    card: async (args: Record<string, unknown>, lang: Lang) => { const t = await focusPlan(args, lang); return { text: say(lang, `Go to the tab ${quote(t.title || t.url)}.`, `${quote(t.title || t.url)} 탭으로 가기.`) } },
    run: async (args: Record<string, unknown>, { lang }: { lang: Lang }) => {
      const t = await focusPlan(args, lang)
      await ext.ask('activateTab', { tabId: t.id })
      return { text: say(lang, `Went to ${quote(t.title || t.url)}.`, `${quote(t.title || t.url)} 탭으로 갔어요.`) }
    },
  },
  move_open_tabs: {
    card: async (args: Record<string, unknown>, lang: Lang) => {
      const p = await movePlan(args, lang)
      const where = p.newWindow ? say(lang, 'into a new window', '새 창으로') : say(lang, `before ${quote(p.before!.title || p.before!.url)}`, `${quote(p.before!.title || p.before!.url)} 앞으로`)
      return { text: say(lang, `Move ${tabsEn(p.tabs.length)} ${where}:\n`, `탭 ${p.tabs.length}개를 ${where} 옮기기:\n`) + listed(p.tabs) }
    },
    run: async (args: Record<string, unknown>, { lang }: { lang: Lang }) => {
      const p = await movePlan(args, lang)
      const was = p.tabs.map(info)
      const ids = p.tabs.map((t) => t.id)
      if (p.newWindow) await ext.ask('moveToNewWindow', { tabIds: ids })
      else await ext.ask('moveTabs', { tabIds: ids, windowId: p.before!.windowId, index: p.before!.index })
      void refresh()
      return { text: say(lang, `Moved ${tabsEn(ids.length)}.`, `탭 ${ids.length}개를 옮겼어요.`), data: { moved: ids.length },
        undo: step('move', was, `Move ${tabsEn(ids.length)}`, `탭 ${ids.length}개 옮기기`, p.newWindow ? { newWindow: true } : { before: p.before!.url }) }
    },
  },
  suspend_tabs: {
    card: async (args: Record<string, unknown>, lang: Lang) => {
      const p = await sleepPlan(args, lang, false)
      return { text: say(lang, `Suspend ${tabsEn(p.tabs.length)} (they stay where they are, and load again when you go to them):\n`, `탭 ${p.tabs.length}개 재우기 (그 자리에 있고, 가면 다시 불러와요):\n`) + listed(p.tabs) }
    },
    run: async (args: Record<string, unknown>, { lang }: { lang: Lang }) => {
      const p = await sleepPlan(args, lang, false)
      const ids = p.tabs.map((t) => t.id)
      if (p.all) await ext.ask('suspendTabs', {})
      else await ext.ask('discardTabs', { tabIds: ids })
      const now = new Set(everyTab(await opened()).filter((t) => t.discarded).map((t) => t.url))
      const done = p.tabs.filter((t) => now.has(t.url)).map(info)
      void refresh()
      return { text: say(lang, `Suspended ${tabsEn(done.length)}.`, `탭 ${done.length}개를 재웠어요.`), data: { suspended: done.length },
        undo: step('suspend', done, `Suspend ${tabsEn(done.length)}`, `탭 ${done.length}개 재우기`) }
    },
  },
  resume_tabs: {
    card: async (args: Record<string, unknown>, lang: Lang) => {
      const p = await sleepPlan(args, lang, true)
      return { text: say(lang, `Resume ${tabsEn(p.tabs.length)} (loaded again, staying where you are):\n`, `탭 ${p.tabs.length}개 깨우기 (지금 화면은 그대로):\n`) + listed(p.tabs) }
    },
    run: async (args: Record<string, unknown>, { lang }: { lang: Lang }) => {
      const p = await sleepPlan(args, lang, true)
      const n = (await ext.ask<number>('wakeTabs', { tabIds: p.tabs.map((t) => t.id) }).catch(() => 0)) ?? 0
      void refresh()
      return { text: say(lang, `Resumed ${tabsEn(n)}.`, `탭 ${n}개를 깨웠어요.`), data: { resumed: n },
        undo: step('wake', p.tabs.map(info), `Resume ${tabsEn(n)}`, `탭 ${n}개 깨우기`) }
    },
  },
  close_window: {
    card: async (args: Record<string, unknown>, lang: Lang) => {
      const w = await windowPlan(args, lang)
      return { text: say(lang, `Close a window with ${tabsEn(w.tabs.length)}:\n`, `탭 ${w.tabs.length}개가 있는 창 닫기:\n`) + listed(w.tabs) }
    },
    run: async (args: Record<string, unknown>, { lang }: { lang: Lang }) => {
      const w = await windowPlan(args, lang)
      forget(w.tabs.map((t) => t.id))
      const closed = (await ext.ask<TabInfo[]>('closeWindow', { windowId: w.id }).catch(() => null)) ?? []
      void refresh()
      return { text: say(lang, `Closed a window with ${tabsEn(closed.length)}.`, `탭 ${closed.length}개가 있는 창을 닫았어요.`), data: { closed: closed.length },
        undo: step('close', closed, `Close a window (${tabsEn(closed.length)})`, `창 닫기 (탭 ${closed.length}개)`) }
    },
  },
}

async function undo(changes: unknown[], direction: 'undo' | 'redo') {
  const list = (changes as Change[]).filter((c) => c && c.part === 'tabs' && Array.isArray(c.tabs))
  let done = 0
  const skipped: { id: string; why: string }[] = []
  for (const c of direction === 'undo' ? [...list].reverse() : list) {
    const back = direction === 'undo'
    const r = c.did === 'move' ? await (back ? moveBack(c.tabs) : moveAgain(c.tabs, c.to ?? {}))
      : c.did === 'suspend' || c.did === 'wake' ? await sleepAgain(c.tabs, (c.did === 'suspend') === back ? 'wakeTabs' : 'discardTabs')
      : (c.did === 'open') === back ? await closeAgain(c.tabs) : null
    if (r) { done += r.done; skipped.push(...r.skipped) }
    else {
      need('reopen', 'en')
      const back = await ext.ask<TabInfo[]>('reopen', { tabs: c.tabs }).catch(() => null)
      done += back?.length ?? 0
      if (!back) skipped.push({ id: 'tabs', why: 'the extension did not open them' })
    }
  }
  void refresh()
  return { done, skipped }
}

/** Answering, from now on (boot.ts) */
export function startPageTools() {
  servePageTools('tabcat', {
    tools: {
      open_tabs: {
        card: (args, lang) => {
          const p = openPlan(args, lang)
          const list = p.names.slice(0, 30).map((s) => `- ${s}`).join('\n') + (p.names.length > 30 ? `\n… (+${p.names.length - 30})` : '')
          return { text: say(lang, `Open ${tabsEn(p.n)} in this browser${p.newWindow ? ', in a new window' : ''}:\n`, `이 브라우저에서 탭 ${p.n}개 열기${p.newWindow ? ' (새 창)' : ''}:\n`) + list, marks: p.marks }
        },
        run: (args, { lang }) => openTabs(args, lang),
      },
      close_tabs: { card: (args, lang) => closeCard(args, lang), run: (args, { lang }) => closeTabs(args, lang) },
      ...tools,
    },
    undo,
  })
}
