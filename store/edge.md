# Microsoft Edge Add-ons listing: tabcat

Everything to fill in at Partner Center (https://partner.microsoft.com/dashboard/microsoftedge). Edge takes the same
package as the Chrome Web Store, and most of the text is the same: where this says so, take it from
[listing.md](listing.md).

## Submitting

The first time: **Create new extension**. A new version: the extension → **Packages** → upload, then **Publish**.

1. **Packages**: upload `extension-v<version>-store.zip` (the release workflow's artifact, or
   `python tools/release.py extension` from the release's commit), the same file as for the Chrome Web Store.
2. **Availability**: as below. **Save & Continue**.
3. **Properties**: as below.
4. **Privacy**: as below.
5. **Store listings**: one row for each of the 8 languages (they come from the package's `_locales`): **Edit
   details**, paste the description, upload the images, paste the search terms.
6. **Publish**: the notes for certification below. Certification takes up to 7 business days.

After the first is published, its listing's address (on the extension's **Overview** page) goes in the dashboard's
and the welcome page's "install it" links and in the README.

---

## Availability

- Visibility: Public
- Markets: all (the default)

## Properties

- **Category**: Productivity
- **Website**: https://github.com/nda111/tabcat
- **Support contact detail**: https://github.com/nda111/tabcat/issues
- **Mature content**: no

## Privacy

**Single purpose**: as in [listing.md](listing.md#privacy-practices-tab).

**Permission justifications**: as in listing.md, except these two, which name Chrome there:

`tabGroups`
```
Groups can be opened as a tab group in the browser with the group's name and colour, and tabcat keeps an opened tab group linked to its group so renaming or recolouring one updates the other.
```

`favicon`
```
Shows each saved link's and open tab's icon on the dashboard and in the toolbar popup, from the browser's own favicon cache (chrome-extension://…/_favicon/), without fetching icons from the web.
```

If Partner Center asks about the optional host permissions (`http://*/*`, `https://*/*`) or the content script's
address (`https://tabcat.ghyeok.com/*`), the justifications are in listing.md as well. They say Chrome shows the
prompt; on Edge, Edge does: change the word if it's pasted.

**Are you using remote code?**: "No, I am not using remote code."

**Data usage**: as in listing.md: tick **Web history** only (tab titles and URLs, sent nowhere but to a tabcat server
the user runs and connects to themselves), and every certification.

**Privacy Policy URL**: https://tabcat.ghyeok.com/privacy

## Store listings

For each language: **Description** from listing.md (the language's own section; at least 250 characters, which each
is), and the images below. The name and short description come from the package.

**Images** (upload them for English, then **Duplicate** each to every language; for Korean, replace the screenshots
with those in `ko/`)
- Extension logo (300×300): `edge/logo-300x300.png` (`icons/logo.svg`, drawn at that size)
- Small promotional tile (440×280): `en/promo-small-440x280.png`
- Large promotional tile (1400×560): `en/promo-marquee-1400x560.png`
- Screenshots (1280×800, at most 6), in this order: `1-board.png`, `2-dark.png`, `3-search.png`, `4-popup.png`,
  `5-settings.png`
- YouTube video URL: the same as the Chrome Web Store's, if there is one

**Search terms** (at most 7, each at most 30 characters, at most 21 words in all; each language's own; one per line
below, one per box in Partner Center)

English
```
tab manager
save tabs
tab groups
session manager
bookmarks board
tab sleep
workspaces
```

한국어 (ko)
```
탭 관리
탭 저장
탭 그룹
세션 관리
북마크 보드
탭 절전
작업 공간
```

日本語 (ja)
```
タブ管理
タブ保存
タブグループ
セッション管理
ブックマーク ボード
タブ スリープ
ワークスペース
```

简体中文 (zh_CN)
```
标签页管理
保存标签页
标签页分组
会话管理
书签看板
标签页休眠
工作区
```

Deutsch (de)
```
Tab-Manager
Tabs speichern
Tab-Gruppen
Sitzungsmanager
Lesezeichen Board
Tabs schlafen legen
Arbeitsbereiche
```

Español (es)
```
gestor de pestañas
guardar pestañas
grupos de pestañas
gestor de sesiones
tablero de marcadores
suspender pestañas
espacios de trabajo
```

Français (fr)
```
gestionnaire d'onglets
enregistrer onglets
groupes d'onglets
gestionnaire de sessions
tableau de favoris
mise en veille onglets
espaces de travail
```

Português (pt_BR)
```
gerenciador de abas
salvar abas
grupos de abas
gerenciador de sessões
quadro de favoritos
suspender abas
espaços de trabalho
```

## Notes for certification

```
No account needed.
1. Install: a welcome page opens; choose "Open the dashboard" (https://tabcat.ghyeok.com).
2. Save a tab with the toolbar button, or drag one from "Open tabs" onto a group.
3. Ctrl+Shift+X opens the dashboard anytime.
Optional: "Connect to a server…" (the toolbar button's right-click menu) needs a tabcat server the user runs (https://github.com/nda111/tabcat/tree/main/server). Only then does Edge ask for that one address's permission. Without it, everything works locally.
The same extension is on the Chrome Web Store: https://chromewebstore.google.com/detail/tabcat/ojkddimicblompbmfelkfocpgmeflaib
```
