// "What's new" (corecat 1.7.0's bulb in the sidebar's foot): the newest release's news as pages, a picture and a sentence or two each,
// and the earlier ones a line a feature ("Earlier"). The pictures (public/news) are of a made-up board only (tests/news_pictures.py),
// never of anyone's tabs, links or account.
import type { News } from '@corecat/ui/components/whats-new'
import { FolderPlus } from 'lucide-react'

export const RELEASES = 'https://github.com/nda111/tabcat/releases'
export const NEWS: News[] = [
  {
    version: '2.3.0', date: '2027-01-01',
    items: [
      { picture: '/news/2.3.0-ask.webp',
        en: { title: 'askcat, right here', text: 'With askcat on your server, its cat sits at the bottom right. Click it, or press Ctrl+K, to ask about what you picked, the category you’re looking at or your whole board. Search results can be asked about too.' },
        ko: { title: '여기서 바로 askcat', text: '서버에 askcat이 있으면 오른쪽 아래에 고양이가 앉아 있어요. 누르거나 Ctrl+K를 눌러, 고른 것이나 보고 있는 카테고리, 보드 전체에 대해 물어봐요. 검색 결과도 물어볼 수 있어요.' } },
      { picture: '/news/2.3.0-tools.webp',
        en: { title: 'askcat can tidy your board', text: 'Asked, askcat reads your board and open tabs, and does what you could in tabcat: saves, moves and sorts, edits names, notes and colours, makes and deletes, changes settings, in shared workspaces too as you may. Each change is shown first, marked on the board, and can be undone.' },
        ko: { title: 'askcat이 보드를 정리해요', text: '부탁하면 askcat이 보드와 열린 탭을 읽고, tabcat에서 내가 할 수 있는 일을 해요. 저장, 이동과 정렬, 이름·노트·색 바꾸기, 만들기와 삭제, 설정 바꾸기까지, 공유받은 워크스페이스도 권한만큼 다뤄요. 바꾸기 전에 먼저 보여 주고 보드에 표시하며, 되돌릴 수 있어요.' } },
    ],
  },
  { version: '2.2.1', date: '2026-12-18', items: [
    { en: { title: 'Menus under a finger', text: 'On a touch screen, a menu opens as a short tap lets go, so a scroll that starts on its button no longer opens it.' }, ko: { title: '손가락으로 여는 메뉴', text: '터치 화면에서는 짧게 탭하고 손을 뗄 때 메뉴가 열려서, 버튼 위에서 스크롤을 시작해도 메뉴가 열리지 않아요.' } },
  ] },
  { version: '2.2.0', date: '2026-12-17', items: [
    { en: { title: "What's new", text: 'News of each release, in the sidebar.' }, ko: { title: '새 소식', text: '릴리스마다 새 소식을 사이드바에서 봐요.' } },
    { en: { title: 'Tidier menus', text: 'Right-click menus in the same order as the other CSW Studio apps, with Move to trash last.' }, ko: { title: '정리된 메뉴', text: '오른쪽 클릭 메뉴가 다른 CSW Studio 앱과 같은 순서이고, 휴지통으로 이동은 맨 끝에 있어요.' } },
  ] },
  {
    version: '2.1.0', date: '2026-12-17',
    items: [
      { picture: '/news/2.1.0-sent.webp',
        en: { title: 'Every save reaches your server', text: 'Links saved while the dashboard was closed, or as it opened, are sent now. What earlier versions left behind is found and listed: you pick what to send.' },
        ko: { title: '저장한 건 모두 서버로', text: '대시보드를 닫아 둔 동안이나 여는 중에 저장한 링크도 이제 서버로 가요. 이전 버전이 못 보낸 것은 찾아서 목록으로 보여 주고, 보낼 것은 직접 골라요.' } },
      { picture: '/news/2.1.0-dbcat.webp',
        en: { title: 'Exports in dbcat', text: 'With dbcat on your server, Settings saves an export to your files there, and imports one from there.' },
        ko: { title: 'dbcat에 내보내기', text: '서버에 dbcat이 있으면 설정에서 내보낸 파일을 내 파일에 저장하고, 거기서 가져올 수도 있어요.' } },
      { picture: '/news/2.1.0-board.webp',
        en: { title: 'Your board, at once', text: 'Signed in, your own board is the first thing you see. A board of thousands of links opens about three times as fast.' },
        ko: { title: '내 보드가 바로', text: '로그인하면 처음부터 내 보드가 보여요. 링크가 수천 개인 보드도 세 배쯤 빨리 열려요.' } },
      { picture: '/news/2.1.0-trash.webp',
        en: { title: 'Days left in the Trash', text: 'Each thing in the Trash says how many days it’s kept still, and three or fewer stand out.' },
        ko: { title: '휴지통의 남은 기간', text: '휴지통의 항목마다 며칠 더 보관되는지 보여 주고, 3일 이하로 남으면 눈에 띄게 표시해요.' } },
      { icon: FolderPlus,
        en: { title: 'Drop on + for a category', text: 'Drop groups, links or open tabs on the + beside the categories: a new category is made with them in it.' },
        ko: { title: '+에 놓으면 새 카테고리', text: '그룹, 링크, 열린 탭을 카테고리 옆 +에 놓으면 그것들이 든 새 카테고리가 만들어져요.' } },
    ],
  },
  { version: '2.0.5', date: '2026-12-14', items: [
    { en: { title: 'Lists on a phone', text: 'A list pulled past its end with a finger gives again.' }, ko: { title: '휴대폰의 목록', text: '목록 끝을 넘겨 당겨도 다시 돌아와요.' } },
    { en: { title: 'Wide code and math in notes', text: 'They scroll sideways under a finger going sideways, and leave up and down to the board.' }, ko: { title: '노트 속 넓은 코드와 수식', text: '옆으로 밀면 옆으로 넘어가고, 위아래로 밀면 보드가 움직여요.' } },
  ] },
  { version: '2.0.4', date: '2026-12-14', items: [
    { en: { title: 'Newer versions told', text: 'Your server can tell you when a newer tabcat is out.' }, ko: { title: '새 버전 알림', text: '새 tabcat 버전이 나오면 서버가 알려 줄 수 있어요.' } },
    { en: { title: 'Off for a while', text: 'Your server’s admin can turn tabcat off and on again, its data kept.' }, ko: { title: '잠시 끄기', text: '서버 관리자가 tabcat을 껐다가 다시 켤 수 있고, 데이터는 그대로예요.' } },
  ] },
  { version: '2.0.3', date: '2026-12-14', items: [
    { en: { title: 'The open tabs panel', text: 'It folds to its rail and opens again smoothly.' }, ko: { title: '열린 탭 패널', text: '접혔다가 다시 펼쳐지는 모습이 매끄러워졌어요.' } },
    { en: { title: 'Your site after an update', text: 'A server’s own site you allowed keeps working after the extension updates.' }, ko: { title: '업데이트 뒤에도 내 사이트', text: '허용한 서버 사이트가 확장 프로그램이 업데이트된 뒤에도 계속 동작해요.' } },
  ] },
  { version: '2.0.2', date: '2026-12-13', items: [
    { en: { title: 'One account button', text: 'The account’s button and dialog are the same in every CSW Studio app.' }, ko: { title: '같은 계정 버튼', text: '계정 버튼과 창이 모든 CSW Studio 앱에서 같아요.' } },
    { en: { title: 'Loading', text: 'The first loading circle is in the middle of the screen, and fades out as the board comes.' }, ko: { title: '로딩', text: '첫 로딩 원이 화면 가운데에 나타나고, 보드가 뜨면 사라져요.' } },
  ] },
  { version: '2.0.1', date: '2026-12-13', items: [
    { en: { title: 'The right corecat', text: 'The server plugin goes only with the corecat it was made for.' }, ko: { title: '맞는 corecat', text: '서버 플러그인이 맞는 corecat 버전과만 함께 설치돼요.' } },
  ] },
  { version: '2.0.0', date: '2026-12-13', items: [
    { en: { title: 'Without the extension', text: 'The dashboard works in any browser, on a phone too.' }, ko: { title: '확장 프로그램 없이도', text: '대시보드가 어떤 브라우저에서도, 휴대폰에서도 동작해요.' } },
    { en: { title: 'Your own server', text: 'Connect a server once at the hub, and tabcat, pdfcat and bibcat all use it.' }, ko: { title: '내 서버', text: '허브에서 서버를 한 번 연결하면 tabcat, pdfcat, bibcat이 모두 써요.' } },
    { en: { title: 'Shared workspaces', text: 'Share a workspace with other accounts, as managers, editors or viewers.' }, ko: { title: '워크스페이스 공유', text: '워크스페이스를 다른 계정과 관리, 편집, 보기 권한으로 공유해요.' } },
    { en: { title: 'Saved with the dashboard closed', text: 'The toolbar button and the shortcuts save even while the dashboard is closed.' }, ko: { title: '대시보드를 닫아도 저장', text: '대시보드가 닫혀 있어도 툴바 버튼과 단축키로 저장돼요.' } },
    { en: { title: 'A layout for phones', text: 'The board in one column, the workspaces in a panel that slides in.' }, ko: { title: '휴대폰 화면', text: '보드는 한 줄로, 워크스페이스는 밀려 나오는 패널에 보여요.' } },
  ] },
]
