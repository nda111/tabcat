// The privacy policy's text (1.x's js/privacy-text.js, for 2.0): a short summary, then the policy in numbered sections. A section is
// [heading, ...blocks]; a block is a paragraph (a string) or a list (an array), HTML of our own. Each language says the same thing:
// change them together, and the date in privacy.tsx.
import type { Lang } from '../i18n'

const A = (href: string, text: string) => `<a href="${href}" target="_blank" rel="noopener">${text}</a>`
const SITE = A('https://tabcat.ghyeok.com/', 'https://tabcat.ghyeok.com')
const HUB = A('https://hubcat.ghyeok.com/', 'hubcat.ghyeok.com')
const FAMILY_EN = A('https://hubcat.ghyeok.com/privacy/', 'CSW Studio privacy policy')
const FAMILY_KO = A('https://hubcat.ghyeok.com/privacy/', 'CSW Studio 개인정보처리방침')
const PAGES = A('https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement', 'GitHub Pages')
const ISSUES = A('https://github.com/nda111/tabcat/issues', 'https://github.com/nda111/tabcat/issues')

type Block = string | string[]
export type Policy = { title: string; effective: string; summaryTitle: string; summary: string; sections: [string, ...Block[]][] }

export const TEXT: Record<Lang, Policy> = {
  en: {
    title: 'Privacy Policy', effective: 'Effective date: {date}', summaryTitle: 'Summary',
    summary: `tabcat does not collect personal information. Everything you keep in tabcat is stored in your browser, on your device, and is not sent to the developer or to any third party. If you connect tabcat to a server of your own through the hub (${HUB}), your data is kept on that server as well, never with us.`,
    sections: [
      ['Scope',
        `This policy applies to the tabcat browser extension and the tabcat dashboard at ${SITE} (together, "tabcat"), developed by Yu Geunhyeok ("we"), and to tabcat's pages when a server serves them at its own address (see Your own server). What tabcat has in common with the other CSW Studio apps, the hub above all, is in the ${FAMILY_EN}; this page adds what is tabcat's own.`],
      ['Information tabcat processes',
        'tabcat processes the following information, only on your device:',
        ['The workspaces, groups, folders, links, notes and settings you create, what you deleted (Recently deleted) and what can be undone.',
          'The titles, addresses (URLs) and icons of tabs you choose to save.',
          'The titles and addresses of your open tabs, so they can be shown on the dashboard, saved, closed or put to sleep at your request.',
          'What this browser shows, such as the workspace open and the panels shown.'],
        'tabcat does not read the content of web pages, and does not use cookies, analytics, advertising or tracking of any kind.'],
      ['Purpose of processing',
        'This information is used only to provide tabcat\'s features: saving, organising, finding and reopening tabs, and putting idle tabs to sleep.'],
      ['Where it is kept',
        ['The dashboard keeps everything above in your browser\'s storage for tabcat.ghyeok.com (IndexedDB and local storage), on your device. Opened at a server\'s own site, it keeps it in the storage for that address instead.',
          'The extension keeps only the outline of your board (the names, symbols, colours and order of your workspaces, categories, groups and folders, without their links), so its toolbar button can show where to save a tab; the tabs you save with it, until the dashboard takes them; and, until the browser closes, which tab groups belong to which of your groups.',
          'If you used tabcat 1.x, the data it kept in the extension stays there after the dashboard has taken it, so nothing is lost if something goes wrong, until a later version removes it.',
          'The extension asks only for your tabs, tab groups, its right-click menu and its own storage. By default it has no access to any website, tabcat.ghyeok.com included, and runs nothing in web pages: the dashboard talks to it directly.',
          'If you open tabcat at a server\'s own site and allow the extension there (from the extension\'s own window, then your browser\'s prompt), the extension gets access to that one site only, and puts a connection script in its pages. The script only passes messages between tabcat\'s page on that site and the extension; it reads nothing from the page, and nothing is read from any other page. The extension then keeps the list of sites you allowed and opens the dashboard at that site. You can take a site back at any time in the extension\'s popup or in your browser\'s site settings.'],
        'We do not operate a server that receives this information, and we have no access to it. It is kept until you delete it in tabcat, remove the extension, or clear the site data of tabcat.ghyeok.com in your browser. What you delete in tabcat stays in Recently deleted for 30 days, so you can restore it, and is then removed for good.'],
      ['Your own server (optional)',
        `You can connect tabcat to a server that you, or someone you trust, runs. The connection is made through the hub at ${HUB}, which keeps the server's address and your sign-in in this browser (see the ${FAMILY_EN}). That server, not us, then keeps the following, only to provide its features and keep it safe. It is held by whoever runs the server; ask them about it.`,
        ['Your account on that server and your sign-ins to it.',
          'A copy of your tabcat data and the changes made to it, to keep each browser connected to your account the same.',
          'The open tabs (their addresses and titles) of each of your browsers while tabcat is open in it, so your other browsers can show them and ask it to open tabs.',
          'Workspaces you share, with their changes, for the people you share them with, and the invitations and notices about them.'],
        'Disconnecting stops tabcat sending anything there. Deleting your account on that server deletes its data there, as the server says.',
        'A server can also serve the hub and tabcat\'s pages itself, at addresses of its own (its own site). Opened there, the pages come from that server, run by its operator, not from us or GitHub Pages; the dashboard keeps your data in your browser\'s storage for that address, apart from tabcat.ghyeok.com\'s.'],
      ['Sharing and third-party services',
        'We do not sell, rent or share your information with anyone. tabcat\'s fonts, emoji list and maths renderer come with the dashboard itself; it loads nothing from other sites but these:',
        [`${PAGES}: hosting of the dashboard. GitHub receives your IP address and browser information when you open it, under its own privacy policy.`,
          'The sites you saved links to: to show a link\'s icon, the dashboard asks the link\'s own site for it (or uses the icon address its tab gave), as a browser does for a bookmark. That site receives your IP address.']],
      ['Your choices',
        'You can export your data to a file at any time from Settings; the file is saved only on your device. You can delete any item in tabcat, remove the extension, take back a site you allowed it on, or clear the dashboard\'s site data in your browser. Because we hold no information about you, there is nothing for us to access, correct or delete on your behalf.'],
      ['Children',
        'tabcat is not directed at children and does not knowingly collect information from anyone, including children.'],
      ['Changes to this policy',
        'If this policy changes, the updated version will be posted on this page with a new effective date.'],
      ['Contact',
        `For questions about this policy, please open an issue at ${ISSUES}.`],
    ],
  },
  ko: {
    title: '개인정보처리방침', effective: '시행일: {date}', summaryTitle: '요약',
    summary: `tabcat은 개인정보를 수집하지 않습니다. tabcat에 저장하는 모든 정보는 이용자의 기기에 있는 브라우저 안에 저장되며, 개발자나 제3자에게 전송되지 않습니다. 허브(${HUB})를 통해 직접 운영하는 서버에 연결하면 데이터가 그 서버에도 보관되며, 개발자에게는 보내지지 않습니다.`,
    sections: [
      ['적용 범위',
        `이 방침은 Yu Geunhyeok(이하 "개발자")이 개발한 tabcat 브라우저 확장 프로그램과 ${SITE}의 tabcat 대시보드(이하 통칭하여 "tabcat"), 그리고 서버가 자체 주소에서 내보내는 tabcat 페이지(직접 운영하는 서버 항목 참고)에 적용됩니다. 허브를 비롯해 tabcat이 다른 CSW Studio 앱들과 함께 쓰는 부분은 ${FAMILY_KO}에 있으며, 이 페이지는 tabcat에만 해당하는 내용을 더합니다.`],
      ['처리하는 정보',
        'tabcat은 다음 정보를 이용자의 기기 안에서만 처리합니다.',
        ['이용자가 만든 워크스페이스, 그룹, 폴더, 링크, 메모 및 설정, 삭제한 항목(최근 삭제)과 실행 취소 기록',
          '이용자가 저장하기로 선택한 탭의 제목, 주소(URL) 및 아이콘',
          '대시보드에 표시하고, 이용자의 요청에 따라 저장·닫기·재우기를 하기 위한 열린 탭의 제목과 주소',
          '열어 둔 워크스페이스, 보이는 패널 등 이 브라우저의 화면 상태'],
        'tabcat은 웹페이지의 내용을 읽지 않으며, 쿠키, 분석 도구, 광고 및 어떠한 형태의 추적도 사용하지 않습니다.'],
      ['처리 목적',
        '위 정보는 탭의 저장, 정리, 검색, 다시 열기 및 사용하지 않는 탭 재우기 등 tabcat의 기능을 제공하는 데에만 사용됩니다.'],
      ['보관 위치',
        ['대시보드는 위의 모든 정보를 이용자 기기의 브라우저 안, tabcat.ghyeok.com의 저장소(IndexedDB와 로컬 저장소)에 보관합니다. 서버의 자체 사이트에서 열었다면 그 주소의 저장소에 보관합니다.',
          '확장 프로그램은 툴바 버튼에서 탭을 저장할 곳을 보여 주기 위한 판의 윤곽(워크스페이스, 카테고리, 그룹, 폴더의 이름, 기호, 색, 순서. 링크는 제외), 그 버튼으로 저장한 탭(대시보드가 가져갈 때까지), 그리고 브라우저를 닫을 때까지 어느 탭 그룹이 어느 그룹에 해당하는지만 보관합니다.',
          'tabcat 1.x를 사용했다면, 1.x가 확장 프로그램에 보관하던 데이터는 대시보드가 가져간 뒤에도 문제가 생겼을 때 잃지 않도록 그대로 남아 있으며, 이후 버전에서 삭제됩니다.',
          '확장 프로그램은 탭, 탭 그룹, 우클릭 메뉴, 자체 저장소 권한만 요청합니다. 기본적으로 tabcat.ghyeok.com을 포함한 어떤 웹사이트에도 접근하지 않고, 웹페이지 안에서 아무것도 실행하지 않습니다. 대시보드는 확장 프로그램과 직접 통신합니다.',
          '서버의 자체 사이트에서 tabcat을 열고 그곳에서 확장 프로그램을 허락하면(확장 프로그램의 창에서, 이어서 브라우저의 확인 창에서), 확장 프로그램은 그 사이트 하나에만 접근 권한을 얻고 그 사이트의 페이지에 연결 스크립트를 넣습니다. 이 스크립트는 그 사이트의 tabcat 페이지와 확장 프로그램 사이에 메시지를 전달하기만 하며, 페이지의 내용을 읽지 않고, 다른 어떤 페이지에서도 아무것도 읽지 않습니다. 이후 확장 프로그램은 허락한 사이트 목록을 보관하고 대시보드를 그 사이트에서 엽니다. 허락은 언제든 확장 프로그램의 팝업이나 브라우저의 사이트 설정에서 거둘 수 있습니다.'],
        '개발자는 이 정보를 전송받는 서버를 운영하지 않으며, 이 정보에 접근할 수 없습니다. 정보는 이용자가 tabcat에서 삭제하거나, 확장 프로그램을 제거하거나, 브라우저에서 tabcat.ghyeok.com의 사이트 데이터를 삭제할 때까지 보관됩니다. tabcat에서 삭제한 항목은 복원할 수 있도록 최근 삭제에 30일 동안 보관된 뒤 완전히 삭제됩니다.'],
      ['직접 운영하는 서버 (선택)',
        `이용자나 이용자가 신뢰하는 사람이 운영하는 서버에 tabcat을 연결할 수 있습니다. 연결은 ${HUB}의 허브를 통해 이루어지며, 허브는 서버 주소와 로그인 정보를 이 브라우저에 보관합니다(${FAMILY_KO} 참고). 이 경우 개발자가 아닌 그 서버가 다음 정보를 보관하며, 서버의 기능 제공과 보안에만 사용합니다. 이 정보는 서버를 운영하는 사람이 관리하므로, 자세한 내용은 서버 운영자에게 문의하세요.`,
        ['그 서버의 계정과 로그인 기록',
          '같은 계정에 연결한 브라우저들을 똑같이 맞추기 위한 tabcat 데이터의 사본과 변경 내역',
          'tabcat이 열려 있는 동안 각 브라우저의 열린 탭(주소와 제목). 다른 브라우저에서 보고, 그 브라우저에 탭을 열어 달라고 요청할 수 있도록 보관합니다.',
          '공유한 워크스페이스와 그 변경 내역(공유한 사람들을 위해), 그리고 관련 초대와 알림'],
        '연결을 끊으면 tabcat은 그 서버에 아무것도 보내지 않습니다. 그 서버에서 계정을 삭제하면 서버가 안내하는 대로 서버에 있던 데이터가 삭제됩니다.',
        '서버는 허브와 tabcat 페이지를 자체 주소(자체 사이트)에서 직접 내보낼 수도 있습니다. 그곳에서 열면 페이지는 개발자나 GitHub Pages가 아니라 그 서버와 운영자가 제공하며, 대시보드는 데이터를 tabcat.ghyeok.com과 별도로 그 주소에 대한 브라우저 저장소에 보관합니다.'],
      ['제3자 제공 및 외부 서비스',
        '개발자는 이용자의 정보를 판매, 대여하거나 제3자에게 제공하지 않습니다. tabcat의 글꼴, 이모지 목록, 수식 표시 도구는 대시보드에 함께 들어 있으며, 대시보드는 다음 외에는 다른 사이트에서 아무것도 불러오지 않습니다.',
        [`${PAGES}: 대시보드 호스팅. 대시보드를 열 때 GitHub는 GitHub의 개인정보처리방침에 따라 이용자의 IP 주소와 브라우저 정보를 받습니다.`,
          '링크를 저장한 사이트: 링크의 아이콘을 보여 주기 위해, 대시보드는 브라우저가 북마크에 하듯 그 링크의 사이트에 아이콘을 요청합니다(또는 탭이 알려 준 아이콘 주소를 씁니다). 이때 그 사이트는 이용자의 IP 주소를 받습니다.']],
      ['이용자의 권리',
        '이용자는 언제든지 설정에서 데이터를 파일로 내보낼 수 있으며, 이 파일은 이용자의 기기에만 저장됩니다. 이용자는 tabcat에서 항목을 삭제하거나, 확장 프로그램을 제거하거나, 확장 프로그램을 허락한 사이트를 거두거나, 브라우저에서 대시보드의 사이트 데이터를 삭제할 수 있습니다. 개발자는 이용자에 관한 정보를 보유하지 않으므로, 개발자가 대신 열람·정정·삭제할 정보는 없습니다.'],
      ['아동의 개인정보',
        'tabcat은 아동을 대상으로 하지 않으며, 아동을 포함한 누구의 정보도 의도적으로 수집하지 않습니다.'],
      ['방침의 변경',
        '이 방침이 변경되는 경우, 변경된 내용을 새 시행일과 함께 이 페이지에 게시합니다.'],
      ['문의처',
        `이 방침에 관한 문의는 ${ISSUES}에 이슈로 남겨 주시기 바랍니다.`],
    ],
  },
}
