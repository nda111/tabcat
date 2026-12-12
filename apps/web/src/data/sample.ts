// Sample workspaces (Help > Add sample workspaces; 1.x's web/js/sample.js): a work board, a study board and a trip, in the dashboard's
// language (English or Korean), for trying tabcat out. Each link's icon is an emoji drawn as a little picture (nothing is fetched).
import { normalizeNode, type Workspace } from './model'
import type { Lang } from '../i18n'

// English text -> Korean; names of sites stay as they are
const KO: Record<string, string> = {
  "Work": "업무",
  "Day job": "회사 일",
  "Study": "공부",
  "Lisbon trip": "리스본 여행",
  "May 12–19": "5월 12–19일",
  "Project Atlas": "아틀라스 프로젝트",
  "Hiring": "채용",
  "Admin": "행정",
  "Machine learning": "머신러닝",
  "Plans": "계획",
  "Design": "디자인",
  "Sprint 14": "스프린트 14",
  "Frontend": "프론트엔드",
  "Backend": "백엔드",
  "Tooling": "도구",
  "Research": "리서치",
  "Meetings": "회의",
  "Analytics": "분석",
  "Reading later": "나중에 읽기",
  "Inbox": "받은편지함",
  "Candidates": "지원자",
  "Expenses": "경비",
  "Courses": "강의",
  "Papers": "논문",
  "Tools": "도구",
  "Getting there": "가는 길",
  "Stay": "숙소",
  "Eat": "맛집",
  "See": "구경",
  "Getting around": "이동",
  "Pull requests": "풀 리퀘스트",
  "Calendar": "캘린더",
  "Weekly notes — Notion": "주간 회의록 — Notion",
  "Board — Linear": "보드 — Linear",
  "Coolors palettes": "Coolors 팔레트",
  "Dribbble shots": "Dribbble 레퍼런스",
  "TypeScript handbook": "TypeScript 핸드북",
  "Postgres docs": "Postgres 문서",
  "Cloudflare dashboard": "Cloudflare 대시보드",
  "Sentry issues": "Sentry 이슈",
  "Flights — Google": "항공권 — Google",
  "Lisbon airport": "리스본 공항",
  "Airbnb — Alfama flat": "Airbnb — 알파마 숙소",
  "Belém Tower": "벨렝 탑",
  "Sintra day trip": "신트라 당일치기",
  "Gulbenkian Museum": "굴벤키안 미술관",
  "Carris trams": "카리스 트램",
  "Metro de Lisboa": "리스본 지하철",
  "**Due Friday**\n\n[x] Ship the onboarding flow\n[x] Fix the login redirect\n[ ] Review PR #212\n[ ] Write the release notes": "**금요일 마감**\n\n[x] 온보딩 화면 배포\n[x] 로그인 리다이렉트 수정\n[ ] PR #212 리뷰\n[ ] 릴리스 노트 쓰기",
  "Standup at **10:00**, retro on Thursdays.": "스탠드업 **10:00**, 회고는 목요일.",
  "Notation: $\\mathcal{L}(\\theta) = -\\sum_i \\log p_\\theta(y_i \\mid x_i)$": "표기: $\\mathcal{L}(\\theta) = -\\sum_i \\log p_\\theta(y_i \\mid x_i)$",
  "[x] Book flights\n[x] Passport valid until 2029\n[ ] Travel insurance": "[x] 항공권 예약\n[x] 여권 2029년까지 유효\n[ ] 여행자 보험",
}

type Raw = Record<string, unknown>
// (a link's icon: an emoji, drawn by the system's emoji font)
const emoji = (e: string) => 'data:image/svg+xml,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><text x="16" y="26" font-size="27" text-anchor="middle">${e}</text></svg>`)
const L = (name: string, url: string, e: string): Raw => ({ type: 'link', name, url, icon: emoji(e), description: '' })
const F = (name: string, items: Raw[], symbol = ''): Raw => ({ type: 'folder', name, symbol, collapsed: false, items })
const G = (name: string, column: number, items: Raw[], { symbol = '', color = '', note = '' } = {}): Raw => ({ type: 'group', name, column, symbol, color, note, collapsed: false, items })
const C = (name: string, groups: Raw[]): Raw => ({ type: 'category', name, groups })
const W = (name: string, symbol: string, categories: Raw[], description = ''): Raw => ({ type: 'workspace', name, symbol, description, categories })

const BOARD = (): Raw[] => [
  W('Work', '💼', [
    C('Project Atlas', [
      G('Design', 0, [L('Atlas — Figma', 'https://www.figma.com/', '✏️'), L('Material Design 3', 'https://m3.material.io/', '🧩'),
        L('Coolors palettes', 'https://coolors.co/', '🌈'), L('Dribbble shots', 'https://dribbble.com/', '🏀')], { symbol: '🎨', color: 'purple' }),
      G('Sprint 14', 0, [L('Board — Linear', 'https://linear.app/', '📋'), L('Pull requests', 'https://github.com/pulls', '🔀')],
        { color: 'orange', note: '**Due Friday**\n\n[x] Ship the onboarding flow\n[x] Fix the login redirect\n[ ] Review PR #212\n[ ] Write the release notes' }),
      G('Frontend', 1, [L('React', 'https://react.dev/', '⚛️'), L('MDN Web Docs', 'https://developer.mozilla.org/', '📘'),
        F('Tooling', [L('Vite', 'https://vite.dev/', '⚡'), L('TypeScript handbook', 'https://www.typescriptlang.org/docs/', '📗'), L('Can I use', 'https://caniuse.com/', '✅')], '🛠️'),
        L('web.dev', 'https://web.dev/', '🌐')], { symbol: '⚛️', color: 'blue' }),
      G('Backend', 1, [L('Postgres docs', 'https://www.postgresql.org/docs/', '🐘'), L('Redis', 'https://redis.io/docs/', '🧱'),
        L('Cloudflare dashboard', 'https://dash.cloudflare.com/', '☁️')], { symbol: 'B', color: 'cyan' }),
      G('Research', 2, [L('Nielsen Norman Group', 'https://www.nngroup.com/articles/', '🧠'), L('Smashing Magazine', 'https://www.smashingmagazine.com/', '📰'),
        L('A List Apart', 'https://alistapart.com/', '📐'), L('CSS-Tricks', 'https://css-tricks.com/', '🪄'), L('Hacker News', 'https://news.ycombinator.com/', '🗞️')], { symbol: '🔬', color: 'green' }),
      G('Meetings', 2, [L('Calendar', 'https://calendar.google.com/', '🗓️'), L('Meet', 'https://meet.google.com/', '🎥'), L('Weekly notes — Notion', 'https://www.notion.so/', '📝')],
        { symbol: '📅', color: 'yellow', note: 'Standup at **10:00**, retro on Thursdays.' }),
      G('Analytics', 3, [L('Search Console', 'https://search.google.com/search-console', '🔍'), L('Plausible', 'https://plausible.io/', '📊'),
        L('Sentry issues', 'https://sentry.io/', '🐛')], { symbol: '📈', color: 'pink' }),
      G('Reading later', 3, [L('Refactoring UI', 'https://www.refactoringui.com/', '🖌️'), L('The Pragmatic Engineer', 'https://newsletter.pragmaticengineer.com/', '📨'),
        L('Lobsters', 'https://lobste.rs/', '🦞'), L('Stratechery', 'https://stratechery.com/', '♟️')], { symbol: '📖' }),
      G('Inbox', 3, [L('Gmail', 'https://mail.google.com/', '📧'), L('Slack', 'https://app.slack.com/', '💬'), L('Google Drive', 'https://drive.google.com/', '🗂️')], { symbol: '✉️', color: 'red' }),
    ]),
    C('Hiring', [G('Candidates', 0, [L('Greenhouse', 'https://www.greenhouse.io/', '🌱')])]),
    C('Admin', [G('Expenses', 0, [L('Expensify', 'https://www.expensify.com/', '🧾')])]),
  ], 'Day job'),
  W('Study', '📚', [C('Machine learning', [
    G('Courses', 0, [L('fast.ai', 'https://course.fast.ai/', '🚀'), L('CS229', 'https://cs229.stanford.edu/', '🏫'), L('Coursera', 'https://www.coursera.org/', '🖥️')], { symbol: '🎓', color: 'blue' }),
    G('Papers', 1, [L('arXiv cs.LG', 'https://arxiv.org/list/cs.LG/recent', '📑'), L('Papers with Code', 'https://paperswithcode.com/', '💻'), L('Distill', 'https://distill.pub/', '💧')],
      { symbol: '📄', color: 'purple', note: 'Notation: $\\mathcal{L}(\\theta) = -\\sum_i \\log p_\\theta(y_i \\mid x_i)$' }),
    G('Tools', 2, [L('Colab', 'https://colab.research.google.com/', '📓'), L('Hugging Face', 'https://huggingface.co/', '🤗'), L('Kaggle', 'https://www.kaggle.com/', '🏆')], { symbol: '🧪', color: 'green' }),
  ])]),
  W('Lisbon trip', '✈️', [C('Plans', [
    G('Getting there', 0, [L('Flights — Google', 'https://www.google.com/travel/flights', '🎫'), L('TAP Air Portugal', 'https://www.flytap.com/', '🛩️'), L('Lisbon airport', 'https://www.aeroportolisboa.pt/', '🛄')],
      { symbol: '🛫', color: 'blue', note: '[x] Book flights\n[x] Passport valid until 2029\n[ ] Travel insurance' }),
    G('Stay', 1, [L('Airbnb — Alfama flat', 'https://www.airbnb.com/', '🛏️'), L('Booking.com', 'https://www.booking.com/', '🏨')], { symbol: '🏠', color: 'orange' }),
    G('Eat', 2, [L('Time Out Market', 'https://www.timeoutmarket.com/', '🥘'), L('Pastéis de Belém', 'https://pasteisdebelem.pt/', '🥮'), L('The Fork', 'https://www.thefork.com/', '🍴')], { symbol: '🍽️', color: 'red' }),
    G('See', 1, [L('Belém Tower', 'https://www.visitlisboa.com/', '🗼'), L('Sintra day trip', 'https://www.parquesdesintra.pt/', '🏰'), L('Gulbenkian Museum', 'https://gulbenkian.pt/', '🖼️')], { symbol: '🏛️', color: 'green' }),
    G('Getting around', 0, [L('Carris trams', 'https://www.carris.pt/', '🚃'), L('Metro de Lisboa', 'https://www.metrolisboa.pt/', '🚇'), L('Bolt', 'https://bolt.eu/', '🚕')], { symbol: '🚋', color: 'yellow' }),
  ])], 'May 12–19'),
]

/** The sample workspaces, their text in `lang`, each node with an id of its own */
export function sampleWorkspaces(lang: Lang): Workspace[] {
  const tr = (s: string) => (lang === 'ko' && KO[s]) || s
  const walk = (n: Raw): Raw => {
    for (const k of ['name', 'description', 'note']) if (typeof n[k] === 'string') n[k] = tr(n[k] as string)
    for (const k of ['categories', 'groups', 'items']) (n[k] as Raw[] | undefined)?.forEach(walk)
    return n
  }
  return BOARD().map(walk).map((w) => normalizeNode(w) as Workspace)
}
