# Chrome Web Store listing: tabcat 2.0

Everything to paste into the Developer Dashboard (https://chrome.google.com/webstore/devconsole) for 2.0.0, in English
and Korean only. What changed in the manifest since 1.3.0, and what the reviewer may ask: [permissions.md](permissions.md).
(1.x's listing, in eight languages, is `store/listing.md`; Edge's is `store/edge.md`.)

## Submitting 2.0.0

1. **Package** tab → *Upload new package*: the store's zip (`npm run zip -w @tabcat/extension`, or the release's
   artifact), built without a `key` (the store keeps its own id, `ojkddimicblompbmfelkfocpgmeflaib`).
2. **Store listing** tab: paste the English description; under *Localized listings*, keep Korean and paste its
   description; **remove the six other languages** (日本語, 简体中文, Deutsch, Español, Français, Português): the
   extension no longer has their `_locales`.
3. **Privacy practices** tab: the single purpose, the permissions below (five now, with `scripting`, and the optional
   host permissions; remove the justifications for `unlimitedStorage`, `alarms` and `favicon`), remote code and data
   usage. Save.
4. **Submit for review**, with the test instructions below.

---

## Store listing tab

**Name**: `tabcat` (from the manifest).

**Summary** (from the manifest's `extDescription`, ≤ 132 characters):

- en (111): `Save tabs into groups and open them again whenever you need. Tabs you're not using sleep, keeping things light.`
- ko (54): `탭을 그룹으로 저장해 두고, 필요할 때 다시 열어보세요. 안 쓰는 탭은 재워서 가볍게 지켜드려요.`

**Category**: Productivity › Workflow & Planning

**Language**: English (the default), and Korean under *Localized listings*.

**Graphics**: the screenshots (1280×800) and promo tiles are 1.x's (`store/en/`, `store/ko/`) until 2.0's are taken.
New ones should show: the board, dark theme with open tabs beside it, search, saving from the toolbar popup, Settings,
and the dashboard on a phone.

**Homepage URL**: https://github.com/nda111/tabcat
**Support URL**: https://github.com/nda111/tabcat/issues

### Description: English

```
Save tabs into groups, and open them again whenever you need. Tabs you're not using sleep, keeping your browser light.

tabcat gives your tabs a board, at tabcat.ghyeok.com. Open it with Ctrl+Shift+X.

SAVE TABS
• Drag a tab from Open tabs onto a group, or a whole window at once.
• From any page, the toolbar button saves the tab to the group you pick.
• Alt+Shift+S saves the tab, Alt+Shift+A the whole window.
• Saved while the board is closed, they're kept and put on it the next time it opens.

KEEP THEM IN ORDER
• Workspaces (say, work and study), each split into categories.
• Groups are cards on a board. They hold links and folders, up to four levels deep.
• Drag anything anywhere. Give anything a symbol, and groups a colour.
• Notes in Markdown, with checkboxes and maths.

OPEN THEM AGAIN
• One link, or a whole group or folder at once, as tabs or as a tab group that keeps the group's name and colour.

STAY LIGHT
• Put tabs you aren't looking at to sleep.
• Close duplicate tabs in one click.

AND
• Ctrl+F searches links, folders, groups and notes.
• Ctrl+Z undoes adding, editing, deleting, moving and saving, and closing tabs.
• What you delete stays in Recently deleted for 30 days.
• Light and dark themes, English and Korean.
• The board works without the extension too, on your phone as well. Install it as an app for a window of its own.

YOUR OWN SERVER (OPTIONAL)
• Connect a server of your own (hubcat server) once, through hubcat.ghyeok.com.
• Your board stays the same in every browser signed in to your account, live.
• See the tabs open in your other browsers, and open them here.

YOUR DATA STAYS WITH YOU
Everything is kept in your browser: no account, no analytics, no ads. The extension itself keeps only the outline of your board and connects to nothing. Connected to your own server, your data goes to that server only, never to us. Export it to a file whenever you like.

Coming from tabcat 1.x? Open the board once after updating: your groups come along.

tabcat is open source (AGPL-3.0): https://github.com/nda111/tabcat
```

### Description: 한국어 (ko)

```
탭을 그룹으로 저장해 두고, 필요할 때 다시 열어보세요. 안 쓰는 탭은 재워서 브라우저를 가볍게 지켜드려요.

tabcat은 탭에게 보드를 만들어 줘요(tabcat.ghyeok.com). Ctrl+Shift+X로 열 수 있어요.

탭 저장하기
• 열린 탭에서 탭을 그룹으로 끌어다 놓거나, 창 전체를 한 번에 저장해요.
• 어느 페이지에서든 툴바 버튼으로 원하는 그룹에 저장해요.
• Alt+Shift+S는 지금 탭을, Alt+Shift+A는 창 전체를 저장해요.
• 보드가 닫혀 있을 때 저장한 탭도 잘 보관했다가, 다음에 보드를 열면 넣어 줘요.

정리하기
• 업무, 공부처럼 워크스페이스를 나누고, 그 안을 카테고리로 나눠요.
• 그룹은 보드 위의 카드예요. 링크와 폴더를 4단계까지 담을 수 있어요.
• 무엇이든 끌어서 옮기고, 무엇에든 기호를, 그룹에는 색을 붙여요.
• 메모는 마크다운으로 쓰고, 체크박스와 수식도 넣을 수 있어요.

다시 열기
• 링크 하나, 또는 그룹이나 폴더 전체를 탭이나 탭 그룹으로 한 번에 열어요. 탭 그룹은 그룹의 이름과 색을 따라가요.

가볍게 지키기
• 보고 있지 않은 탭을 재워요.
• 중복된 탭은 한 번에 닫아요.

그리고
• Ctrl+F로 링크, 폴더, 그룹, 메모를 찾아요.
• Ctrl+Z로 추가, 수정, 삭제, 이동, 저장, 탭 닫기를 되돌려요.
• 삭제한 것은 휴지통에 30일 동안 남아요.
• 밝은 테마와 어두운 테마, 영어와 한국어를 지원해요.
• 보드는 확장 프로그램 없이도, 휴대폰에서도 쓸 수 있어요. 앱으로 설치하면 전용 창에서 열려요.

내 서버 (선택)
• 내 서버(hubcat 서버)를 hubcat.ghyeok.com에서 한 번만 연결해요.
• 같은 계정으로 로그인한 모든 브라우저에서 보드가 실시간으로 똑같이 맞춰져요.
• 다른 브라우저에 열린 탭을 보고, 여기서 열 수 있어요.

데이터는 내 브라우저에만
모든 것이 브라우저 안에 저장돼요. 계정도, 분석 도구도, 광고도 없어요. 확장 프로그램은 보드의 목차만 갖고 있고, 어디에도 연결하지 않아요. 내 서버에 연결하면 데이터는 그 서버로만 가고, 개발자에게는 가지 않아요. 언제든 파일로 내보낼 수 있어요.

tabcat 1.x를 쓰셨나요? 업데이트한 뒤 보드를 한 번 열면 그룹이 그대로 옮겨져요.

tabcat은 오픈 소스(AGPL-3.0)예요: https://github.com/nda111/tabcat
```

---

## Privacy practices tab

**Single purpose**

```
tabcat saves the user's tabs into groups on a board, and opens them again when the user wants them; it also puts tabs the user isn't using to sleep. The board (dashboard) is the web page at https://tabcat.ghyeok.com, which keeps the user's data in the browser and asks the extension to do what only the browser can: list the open tabs, open, move, close and discard them, and keep tab groups named like their group. The extension's toolbar button, right-click menu and shortcuts save the current tab or window for the board.
```

**Permission justifications**

`tabs`
```
To save tabs, tabcat reads the title, URL and icon address of the user's open tabs: the current tab when the user saves it from the toolbar button, the right-click menu or a shortcut, or a window's tabs when the user saves the window. The dashboard (https://tabcat.ghyeok.com) lists the open tabs so they can be dragged into groups, and the extension opens, closes, moves, reopens (to undo) and discards (puts to sleep) tabs when the user asks, and brings the dashboard tab forward with the shortcut. Titles and URLs are passed only to the tabcat dashboard in the same browser; they leave the computer only if the user connects tabcat to a server of their own, never to the developer.
```

`tabGroups`
```
A group or folder can be opened as a Chrome tab group with its name and colour; tabcat keeps that tab group linked to it (for the browser session), so renaming or recolouring the group updates the tab group. The dashboard also shows the open tabs' tab groups, and dropping a tab between two tabs of a tab group puts it in that group.
```

`contextMenus`
```
Adds tabcat's actions to the right-click menu: on a page, open tabcat, save this tab, save all tabs in this window, and put inactive tabs to sleep; on a link, save the link; on the toolbar button, also close duplicate tabs.
```

`storage`
```
Keeps, on the user's computer: a copy of the outline of the user's board (the names, symbols, colours and order of workspaces, categories, groups and folders, without links) so the toolbar popup can offer where to save a tab; the tabs saved from the popup, menu or shortcuts until the dashboard takes them; and, for the browser session, which tab groups belong to which group and which tab to return to with the shortcut.
```

`scripting`
```
tabcat's dashboard can also be served by the person's own server, at the server's own address (a self-hosted server can serve tabcat's pages itself). When the person opens it there, the dashboard offers "Allow tabcat on this site"; the extension's own window (allow.html) shows that site, and only when the person clicks Allow there (and then accepts the browser's own prompt for that site) does the extension register one content script, with chrome.scripting.registerContentScripts, for that site only. The script is part of the extension package (no remote code). It only passes messages between tabcat's dashboard page on that site and the extension, the same messages tabcat.ghyeok.com sends through externally_connectable. Nothing is read from the page or from any other page. Taking the site back (from the extension's popup, or the browser's site settings) unregisters the script.
```

**Host permissions** (optional only: none at install or update)
```
They are never asked for at install or update. They exist because the address of a person's own server cannot be known in advance: when the person allows their server's site from the extension's own window, the extension asks the browser for that one host (chrome.permissions.request, from the click), so the connection script above can run there. One site at a time, only for sites the person allows; given back (chrome.permissions.remove) when the site is taken back. The extension collects no data and sends nothing anywhere: it keeps only the list of sites allowed and which address its dashboard opens at.
```

**Remote code**: "No, I am not using remote code."
```
All of the extension's JavaScript is in the package. The dashboard at tabcat.ghyeok.com is a separate web page that exchanges messages with the extension (externally_connectable); no code from it runs in the extension.
```

**Data usage**
- What user data do you collect? Tick **Web history** (the titles and URLs of tabs, which the extension reads and
  passes to the tabcat dashboard in the same browser) and leave everything else unticked. The extension sends nothing
  off the user's computer and contacts no server. A server, if the user connects one, is connected by the dashboard
  through hubcat.ghyeok.com, and is the user's own.
- Tick all three certifications (not sold or transferred to third parties outside the approved use cases; not used
  for purposes unrelated to the single purpose; not used to determine creditworthiness or for lending).

**Privacy policy URL**: https://tabcat.ghyeok.com/privacy

---

## Distribution tab

- Visibility: Public
- Regions: all

## Test instructions (for the reviewer)

The box takes 500 characters at most (this is 474).

```
No account needed.
1. Install: a welcome page opens; choose "Open the dashboard" (https://tabcat.ghyeok.com). The board is that page; your data stays in the browser.
2. Save a tab with the toolbar button (pick a group), or drag one from "Open tabs" onto a group.
3. Ctrl+Shift+X brings up the board and goes back.
4. Right-click a page: save the tab or the window to tabcat.
A server is optional and connected from the board, not the extension; everything works without one.
```
