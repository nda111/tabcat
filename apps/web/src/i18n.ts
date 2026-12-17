// The dashboard's words, in English and Korean (2.0: those two only). The language setting: 'auto' (the browser's), 'en' or 'ko'; a
// 1.x setting of another language reads as English.
const en = {
  defWorkspace: 'My Workspace', defCategory: 'General', defInbox: 'Inbox', defGroup: 'Group', defFolder: 'Folder', defLink: 'Untitled',
  defStart: 'Start here', defSampleFolder: 'Sample folder', defNestedFolder: 'Folder in a folder', savedAt: 'Saved {date}',
  loading: 'Loading…',
  workspaces: 'Workspaces', newWorkspace: 'New workspace', newCategory: 'New category', newGroup: 'New group',
  installApp: 'Install app', trash: 'Trash', installTheApp: 'Install the app', help: 'Help', about: 'About', settings: 'Settings', language: 'Language', languageAuto: 'Browser default',
  collapseSidebar: 'Hide the sidebar', expandSidebar: 'Show the sidebar', menu: 'Menu',
  columns: 'Columns', fewerColumns: 'Fewer columns', moreColumns: 'More columns',
  addLink: 'Add a link', addFolder: 'Add a folder', editNote: 'Note', openAll: 'Open all', more: 'More', openMany: 'Open {n} tabs?', shareClash: 'A workspace shared with you isn’t shown: it’s the same workspace as your shared “{name}” (a copy of it in another account). Ask them to share another, or leave that one.', popupsBlocked: 'The browser stopped {n} of the tabs: allow pop-ups for this site (at the right of the address bar) to open them all at once', fold: 'Fold', unfold: 'Unfold',
  notOpened: 'Not opened: {n} links have a script for an address (javascript: or the like). tabcat doesn’t run scripts from links.', notOpened1: 'Not opened: this link’s address is a script (javascript: or the like). tabcat doesn’t run scripts from links.',
  edit_workspace: 'Edit workspace', edit_category: 'Edit category', edit_group: 'Edit group', edit_folder: 'Edit folder', edit_link: 'Edit link',
  new_workspace: 'New workspace', new_category: 'New category', new_group: 'New group', new_folder: 'New folder', new_link: 'New link',
  f_name: 'Name', f_symbol: 'Symbol', f_description: 'Description', f_color: 'Colour', f_note: 'Note', f_url: 'Address', ctrlEnter: 'Ctrl+Enter to save',
  save: 'Save', cancel: 'Cancel', delete: 'Delete',
  err_url: 'Enter an address', err_urlBad: "That isn't a web address", err_name: 'Enter a name', err_symbol: 'One emoji, letter or digit', err_clash: 'Another group has this name and symbol',
  c_none: 'None', c_red: 'Red', c_orange: 'Orange', c_yellow: 'Yellow', c_green: 'Green', c_cyan: 'Teal', c_blue: 'Blue', c_purple: 'Purple', c_pink: 'Pink',
  m_open: 'Open', m_openWindow: 'Open in a new window', m_openAll: 'Open all ({n})', m_openAllWindow: 'Open all in a new window', m_edit: 'Edit…', m_copyUrl: 'Copy address',
  m_sort: 'Sort by name', m_dedupe: 'Remove duplicate links', m_setDefault: 'Save tabs here by default', m_unsetDefault: 'Not the default any more',
  m_addFolder: 'Add a folder', m_addLink: 'Add a link', m_add: 'Add', m_aLink: 'A link', m_aFolder: 'A folder', m_delete: 'Move to trash', copied: 'Address copied',
  del_workspace: 'Delete “{name}”?', del_links: 'Its {n} links go to the Trash.',
  mergeTitle: 'Merge “{from}” into “{into}”?', mergeText: 'Its {n} links and folders and its note go to the end of “{into}”, and “{from}” goes.', mergeOk: 'Merge',
  deleted: 'Deleted “{name}”', deletedN: 'Deleted {n} items', deletedGroups: 'Deleted {n} groups', moved: 'Moved',
  m_openLinks: 'Open {n} links', m_copyUrls: 'Copy addresses', m_clearSel: 'Clear selection', m_deleteItems: 'Move {n} to trash', m_collapseAll: 'Fold', m_expandAll: 'Unfold',
  copiedN: '{n} addresses copied', del_groups: 'Delete {n} groups?', del_group: 'Delete “{name}”?', newGroupHere: 'New group',
  dropTabsHere: 'Drop tabs here', emptyFolder: 'Empty folder', noGroups: 'No groups yet', search: 'Search',
}
const ko: typeof en = {
  defWorkspace: '내 워크스페이스', defCategory: '일반', defInbox: '받은 탭', defGroup: '그룹', defFolder: '폴더', defLink: '제목 없음',
  defStart: '시작하기', defSampleFolder: '예시 폴더', defNestedFolder: '폴더 속 폴더', savedAt: '{date} 저장',
  loading: '불러오는 중…',
  workspaces: '워크스페이스', newWorkspace: '새 워크스페이스', newCategory: '새 카테고리', newGroup: '새 그룹',
  installApp: '앱 설치', trash: '휴지통', installTheApp: '앱 설치', help: '도움말', about: '정보', settings: '설정', language: '언어', languageAuto: '브라우저 기본값',
  collapseSidebar: '사이드바 숨기기', expandSidebar: '사이드바 보이기', menu: '메뉴',
  columns: '칸', fewerColumns: '칸 줄이기', moreColumns: '칸 늘리기',
  addLink: '링크 추가', addFolder: '폴더 추가', editNote: '노트', openAll: '모두 열기', more: '더 보기', openMany: '탭 {n}개를 열까요?', shareClash: '공유받은 워크스페이스 하나를 보여 주지 않았어요. 내가 공유한 “{name}”와 같은 워크스페이스예요(다른 계정에 있는 복사본). 다른 것을 공유해 달라고 하거나, 그 공유에서 나가 주세요.', popupsBlocked: '브라우저가 탭 {n}개를 막았어요. 주소창 오른쪽에서 이 사이트의 팝업을 허용하면 한 번에 모두 열려요', fold: '접기', unfold: '펼치기',
  notOpened: '링크 {n}개를 열지 않았어요. 주소가 스크립트(javascript: 등)예요. tabcat은 링크의 스크립트를 실행하지 않아요.', notOpened1: '이 링크를 열지 않았어요. 주소가 스크립트(javascript: 등)예요. tabcat은 링크의 스크립트를 실행하지 않아요.',
  edit_workspace: '워크스페이스 편집', edit_category: '카테고리 편집', edit_group: '그룹 편집', edit_folder: '폴더 편집', edit_link: '링크 편집',
  new_workspace: '새 워크스페이스', new_category: '새 카테고리', new_group: '새 그룹', new_folder: '새 폴더', new_link: '새 링크',
  f_name: '이름', f_symbol: '기호', f_description: '설명', f_color: '색', f_note: '노트', f_url: '주소', ctrlEnter: 'Ctrl+Enter로 저장',
  save: '저장', cancel: '취소', delete: '삭제',
  err_url: '주소를 넣어 주세요', err_urlBad: '웹 주소가 아니에요', err_name: '이름을 넣어 주세요', err_symbol: '이모지, 글자, 숫자 하나', err_clash: '같은 이름과 기호의 그룹이 이미 있어요',
  c_none: '없음', c_red: '빨강', c_orange: '주황', c_yellow: '노랑', c_green: '초록', c_cyan: '청록', c_blue: '파랑', c_purple: '보라', c_pink: '분홍',
  m_open: '열기', m_openWindow: '새 창에서 열기', m_openAll: '모두 열기 ({n})', m_openAllWindow: '모두 새 창에서 열기', m_edit: '편집…', m_copyUrl: '주소 복사',
  m_sort: '이름순 정렬', m_dedupe: '중복 링크 지우기', m_setDefault: '기본 저장 그룹으로', m_unsetDefault: '기본 저장 그룹 해제',
  m_addFolder: '폴더 추가', m_addLink: '링크 추가', m_add: '추가', m_aLink: '링크', m_aFolder: '폴더', m_delete: '휴지통으로 이동', copied: '주소를 복사했어요',
  del_workspace: '“{name}”을(를) 삭제할까요?', del_links: '링크 {n}개는 휴지통으로 가요.',
  mergeTitle: '“{from}”을(를) “{into}”에 합칠까요?', mergeText: '링크와 폴더 {n}개와 노트가 “{into}” 끝으로 가고, “{from}”은(는) 없어져요.', mergeOk: '합치기',
  deleted: '“{name}” 삭제함', deletedN: '{n}개 삭제함', deletedGroups: '그룹 {n}개 삭제함', moved: '옮김',
  m_openLinks: '링크 {n}개 열기', m_copyUrls: '주소 복사', m_clearSel: '선택 해제', m_deleteItems: '{n}개 휴지통으로 이동', m_collapseAll: '접기', m_expandAll: '펼치기',
  copiedN: '주소 {n}개를 복사했어요', del_groups: '그룹 {n}개를 삭제할까요?', del_group: '“{name}”을(를) 삭제할까요?', newGroupHere: '새 그룹',
  dropTabsHere: '여기에 탭을 놓으세요', emptyFolder: '빈 폴더', noGroups: '아직 그룹이 없어요', search: '검색',
}
export type Key = keyof typeof en
export type Lang = 'en' | 'ko'

let lang: Lang = browserLang()
const langListeners = new Set<() => void>()
export function browserLang(): Lang {
  return (typeof navigator !== 'undefined' && navigator.language.toLowerCase().startsWith('ko')) ? 'ko' : 'en'
}
/** The setting ('auto', 'en', 'ko', or a 1.x language) as one of the two */
export const resolveLang = (setting?: string): Lang => (setting === 'ko' ? 'ko' : setting === 'en' ? 'en' : setting === 'auto' || !setting ? browserLang() : 'en')
export const setLang = (l: Lang) => {
  if (typeof document !== 'undefined') document.documentElement.lang = l
  if (l === lang) return
  lang = l
  for (const fn of langListeners) fn()
}
/** Told when the language changes (React: useLang in ui/lang.ts) */
export function onLang(fn: () => void) { langListeners.add(fn); return () => { langListeners.delete(fn) } }
export const currentLang = () => lang
export const t = (key: Key, vars: Record<string, string | number> = {}) =>
  (lang === 'ko' ? ko : en)[key].replace(/\{(\w+)\}/g, (_, k: string) => String(vars[k] ?? ''))

const fill = (text: string, vars: Record<string, string | number>) => text.replace(/\{(\w+)\}/g, (_, k: string) => String(vars[k] ?? ''))
/** A part's own words, in both languages, beside it (so each part of the dashboard keeps its words with it): its own `t`.
 *  `const w = words({ title: 'Settings' }, { title: '설정' }); w('title')` */
export function words<K extends string>(english: Record<K, string>, korean: Record<K, string>) {
  return (key: K, vars: Record<string, string | number> = {}) => fill((lang === 'ko' ? korean : english)[key], vars)
}
