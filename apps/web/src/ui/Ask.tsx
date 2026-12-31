// askcat in tabcat (corecat's command window, 1.13: @corecat/ui/ask CommandWindow). askcat's cat sits at the bottom right holding
// tabcat's fan of cards (violet: the cat stays askcat's colours); a click, or Ctrl+K / ⌘K, opens the box about what's picked, else the
// category shown, the workspace or the whole board (scope), with a few suggestions. A card askcat would like approved marks in the board
// what it would change (preview: the tool's marks, board.py's touched ids). Search's results open it about the links found (Search.tsx).
//
// Whether askcat is here is asked once for each account, as soon as the hub says who's signed in, and the window is drawn as it's known:
// no askcat on the server, nothing drawn. The last answer is kept for each account in this browser, so a page drawn again shows the cat
// at once while it's asked behind it.
import { useEffect, useSyncExternalStore } from 'react'
import { CommandWindow, type CatItem, type CommandSuggestion, type PreviewCard, type ScopeItem } from '@corecat/ui/ask'
import { createAsk } from '@corecat/client'
import { locate, type Link, type Node } from '../data/model'
import { current } from '../data/store'
import { useConn } from '../data/hub'
import { currentLang, words } from '../i18n'
import { getUi } from './state'
import { groups, items } from './selection'

const w = words({
  found: '{n} tabs found for “{q}”', found1: '1 tab found for “{q}”', picked: '{n} picked', picked1: '1 picked',
  board: 'Your whole board',
  sortPicked: 'Sort these by name', tidyPicked: 'Put these into a new group, with a fitting name', dupPicked: 'Find any of these saved twice',
  sumPlace: 'What’s saved here? Sum it up', tidyPlace: 'Tidy this: group the loose tabs by topic', dupPlace: 'Find tabs saved twice here',
  sumBoard: 'What have I saved most about?', dupBoard: 'Find tabs I saved twice', emptyBoard: 'Which groups are empty?',
}, {
  found: '“{q}” 검색 결과 탭 {n}개', found1: '“{q}” 검색 결과 탭 1개', picked: '고른 {n}개', picked1: '고른 1개',
  board: '보드 전체',
  sortPicked: '이것들을 이름순으로 정렬해 줘', tidyPicked: '이것들을 어울리는 이름의 새 그룹에 넣어 줘', dupPicked: '이 중에 두 번 저장된 게 있는지 찾아 줘',
  sumPlace: '여기 저장된 걸 요약해 줘', tidyPlace: '여기를 정리해 줘: 흩어진 탭을 주제별로 묶어서', dupPlace: '여기서 두 번 저장된 탭을 찾아 줘',
  sumBoard: '내가 가장 많이 저장한 주제가 뭐야?', dupBoard: '두 번 저장한 탭을 찾아 줘', emptyBoard: '비어 있는 그룹이 어디야?',
})

const MOST = 200 // (a scope's things named, at most: the rest counted)

// ---------- whether askcat is here ----------
let asker: ReturnType<typeof createAsk> | null = null
const askOf = () => (asker ??= createAsk('tabcat'))
const SEEN = 'tabcat:askcat' // (localStorage: the accounts askcat was found here for, last asked)
const seen = (): number[] => { try { const l = JSON.parse(localStorage.getItem(SEEN) ?? '[]'); return Array.isArray(l) ? l : [] } catch { return [] } }
function remember(who: number, can: boolean) {
  const l = seen().filter((x) => x !== who)
  try { localStorage.setItem(SEEN, JSON.stringify(can ? [...l, who] : l)) } catch { /* (not kept: asked again next time) */ }
}
let known: { who: number; can: boolean } = { who: 0, can: false }
let asking = 0
const heard = new Set<() => void>()
function lookFor(who: number) {
  if (known.who === who || asking === who) return
  asking = who
  void askOf().status().then((s) => s.ready || s.why === 'no-model' || s.why === 'no-sight', () => false).then((can) => {
    if (asking !== who) return
    asking = 0
    known = { who, can }
    remember(who, can)
    heard.forEach((f) => f())
  })
}
/** The account signed in here, as the hub says (0: none) */
export function useAccount() {
  const { hub } = useConn()
  return hub.server && hub.user ? hub.user.id : 0
}
/** Whether askcat can be asked by this account here (one with no model yet too: its box says how to set it up); till it's answered,
 *  what it was the last time here */
export function useAskcat() {
  const who = useAccount()
  const now = useSyncExternalStore((f) => { heard.add(f); return () => void heard.delete(f) }, () => known)
  useEffect(() => { if (who) lookFor(who) }, [who])
  if (!who) return false
  return now.who === who ? now.can : seen().includes(who)
}

// ---------- what it's about ----------
const nameOf = (n: Node) => ('name' in n && n.name) || (n.type === 'link' ? n.url : '') || n.type
type Key = Parameters<typeof w>[0]
const said = (key: 'found' | 'picked', n: number, v: Record<string, string | number> = {}) => w((n === 1 ? `${key}1` : key) as Key, { n, ...v })

/** The links found by a search, as a picked scope (Search.tsx's "Ask askcat about these") */
export function linksScope(q: string, links: Link[]): ScopeItem {
  return { id: 'found', of: 'picked', label: said('found', links.length, { q }), items: links.slice(0, MOST).map((l) => ({ id: l.id, label: nameOf(l) })),
           more: Math.max(0, links.length - MOST), needs: ['items'] }
}

function scope(): ScopeItem[] {
  const doc = current(), ui = getUi(), out: ScopeItem[] = []
  const picked = [...groups.get(), ...items.get()].map((id) => locate(doc, id)?.node).filter((n): n is Node => !!n)
  if (picked.length) out.push({ id: 'picked', of: 'picked', label: said('picked', picked.length), items: picked.slice(0, MOST).map((n) => ({ id: n.id, label: nameOf(n) })), more: Math.max(0, picked.length - MOST), needs: ['items'] })
  const ws = doc.workspaces.find((x) => x.id === ui.workspace && !x.stub) ?? doc.workspaces.find((x) => !x.stub)
  const cat = ws && (ws.categories.find((c) => c.id === ui.categories[ws.id]) ?? ws.categories[0])
  if (ws && cat) out.push({ id: cat.id, of: 'place', label: `${cat.name} · ${ws.name}`, ref: cat.id })
  if (ws) out.push({ id: ws.id, of: 'place', label: ws.name, ref: ws.id })
  out.push({ id: 'board', of: 'app', label: w('board') })
  return out
}

function suggestions(s: ScopeItem | null): CommandSuggestion[] {
  const of = s?.of ?? 'app'
  const keys: Key[] = of === 'picked' ? ['sortPicked', 'tidyPicked', 'dupPicked'] : of === 'place' ? ['sumPlace', 'tidyPlace', 'dupPlace'] : ['sumBoard', 'dupBoard', 'emptyBoard']
  return keys.map((k) => ({ label: w(k), prompt: w(k) }))
}

/** What a card would change, marked in the board till it's answered (the tool's marks: ids of the things it touches) */
function preview(card: PreviewCard) {
  const marked: Element[] = []
  for (const id of card.marks) for (const el of document.querySelectorAll(`[data-id="${CSS.escape(id)}"]`)) { el.classList.add('ask-marked', 'corecat-ask'); marked.push(el) }
  return () => marked.forEach((el) => el.classList.remove('ask-marked', 'corecat-ask')) // (corecat-ask: askcat's colours on it, while marked)
}

/** tabcat's fan of cards, in the cat's paws (its 120×140 box: over the belly, the paws drawn over it) */
const FAN: CatItem = {
  at: 'paws',
  svg: (
    <g strokeWidth="2.5" strokeLinejoin="round" style={{ stroke: '#ffffff' }}>
      <rect x="38" y="84" width="27" height="36" rx="4" transform="rotate(-22 51 122)" fill="#7c3aed" />
      <rect x="46.5" y="80" width="27" height="36" rx="4" fill="#8b5cf6" />
      <rect x="55" y="84" width="27" height="36" rx="4" transform="rotate(22 69 122)" fill="#a78bfa" />
      <path d="M52 89 h16 M52 95 h11" style={{ stroke: '#ffffff', opacity: 0.85 }} strokeWidth="2.5" strokeLinecap="round" />
    </g>
  ),
}

export function AskHost() {
  const here = useAskcat()
  const who = useAccount()
  if (!here) return null
  return <CommandWindow app="tabcat" lang={currentLang() === 'ko' ? 'ko' : 'en'} item={FAN} scope={scope} suggestions={suggestions} preview={preview} account={who} shortcutIn="fields" />
}
