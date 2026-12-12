// The extension's few words (the toolbar's menu and popup), in English and Korean; the dashboard has its own. The language is the
// dashboard's setting, as it last said; none said yet, the browser's.
const en = {
  menuOpen: 'Open tabcat', menuSaveTab: 'Save this tab to tabcat', menuSaveLink: 'Save link to tabcat', menuSaveWindow: 'Save all tabs in this window',
  menuSuspend: 'Suspend inactive tabs', menuDedupe: 'Close duplicate tabs',
  saveTo: 'Save to', defaultGroup: 'The default group', closeAfter: 'Close tab after saving', saveTab: 'Save this tab', saveWindow: 'Save window',
  suspend: 'Suspend tabs', dedupe: 'Close duplicates', openDashboard: 'Open dashboard', undo: 'Undo', privacy: 'Privacy',
  savedOne: 'Saved', savedMany: 'Saved {n} tabs', undone: 'Undone', suspended: '{n} tabs suspended', closedDupes: '{n} duplicates closed',
  firstOpen: 'Open the dashboard once, and your groups show here.', nothingToSave: 'Nothing here to save',
  name: 'Name', cannotSave: 'This page cannot be saved', searchTargets: 'Search groups and folders', noTargets: 'No matching groups or folders',
  inboxNew: 'Inbox (new)', newGroupNote: 'A new group will be made', saveWindowTip: 'Save all tabs of this window as a new group',
  suspendTip: 'Suspend the other tabs to free memory',
  sitesTitle: 'Allowed sites', sitesNote: 'The dashboard opens at {site}.', takeBack: 'Take back', takenBack: 'Taken back',
  allowTitle: 'Allow tabcat on this site?',
  allowText: 'The tabcat dashboard at this address could then show your open tabs, and open, move or close them. The extension opens the dashboard here from then on. Allow it only for a server you run or trust.',
  allowNext: 'Your browser asks you next.', allow: 'Allow', cancel: 'Cancel', close: 'Close',
  allowed: 'Allowed. The dashboard here is loading again, with the extension.', allowedBefore: 'This site is allowed already.',
  denied: 'Not allowed: nothing changed.', noSite: 'No site was given to allow.', failed: 'It could not be allowed: {why}',
}
const ko: typeof en = {
  menuOpen: 'tabcat 열기', menuSaveTab: '이 탭을 tabcat에 저장', menuSaveLink: '링크를 tabcat에 저장', menuSaveWindow: '이 창의 탭 모두 저장',
  menuSuspend: '쓰지 않는 탭 잠재우기', menuDedupe: '중복 탭 닫기',
  saveTo: '저장할 곳', defaultGroup: '기본 그룹', closeAfter: '저장한 뒤 탭 닫기', saveTab: '이 탭 저장', saveWindow: '창 저장',
  suspend: '탭 잠재우기', dedupe: '중복 닫기', openDashboard: '대시보드 열기', undo: '되돌리기', privacy: '개인정보',
  savedOne: '저장했어요', savedMany: '탭 {n}개를 저장했어요', undone: '되돌렸어요', suspended: '탭 {n}개를 잠재웠어요', closedDupes: '중복 탭 {n}개를 닫았어요',
  firstOpen: '대시보드를 한 번 열면 여기에 그룹이 보여요.', nothingToSave: '저장할 것이 없어요',
  name: '이름', cannotSave: '이 페이지는 저장할 수 없어요', searchTargets: '그룹과 폴더 검색', noTargets: '일치하는 그룹이나 폴더가 없어요',
  inboxNew: '받은 탭 (새로 만들기)', newGroupNote: '새 그룹을 만들어요', saveWindowTip: '이 창의 모든 탭을 새 그룹으로 저장',
  suspendTip: '다른 탭을 잠재워 메모리 확보',
  sitesTitle: '허락한 사이트', sitesNote: '대시보드는 {site}에서 열려요.', takeBack: '거두기', takenBack: '거뒀어요',
  allowTitle: '이 사이트에서 tabcat을 허락할까요?',
  allowText: '이 주소의 tabcat 대시보드가 열린 탭을 보여 주고, 탭을 열고 옮기고 닫을 수 있게 돼요. 이후 확장 프로그램은 대시보드를 이 주소에서 열어요. 직접 운영하거나 믿을 수 있는 서버에만 허락하세요.',
  allowNext: '다음에 브라우저가 한 번 더 물어요.', allow: '허락', cancel: '취소', close: '닫기',
  allowed: '허락했어요. 이 사이트의 대시보드가 확장 프로그램과 함께 다시 열리고 있어요.', allowedBefore: '이 사이트는 이미 허락했어요.',
  denied: '허락하지 않았어요. 바뀐 것은 없어요.', noSite: '허락할 사이트가 주어지지 않았어요.', failed: '허락하지 못했어요: {why}',
}
export type Key = keyof typeof en
export type Lang = 'en' | 'ko'
export const browserLang = (): Lang => (chrome.i18n.getUILanguage().toLowerCase().startsWith('ko') ? 'ko' : 'en')
export const t = (lang: Lang, key: Key, vars: Record<string, string | number> = {}) =>
  (lang === 'ko' ? ko : en)[key].replace(/\{(\w+)\}/g, (_, k: string) => String(vars[k] ?? ''))
