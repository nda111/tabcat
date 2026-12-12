// The page's and the toolbar button's menus. Saving goes into the outbox (the dashboard puts it on the board).
import { openDashboard } from './dashboard'
import { browserLang, t, type Key, type Lang } from './i18n'
import * as O from './outbox'
import { save, saveWindow } from './saving'
import { closeDuplicates, suspend } from './tabs'
import { loadView, savingTo } from './view'

const MENUS: [string, Key, [`${chrome.contextMenus.ContextType}`, ...`${chrome.contextMenus.ContextType}`[]]][] = [
  ['go-tabcat', 'menuOpen', ['page', 'action']],
  ['save-tab', 'menuSaveTab', ['page']],
  ['save-link', 'menuSaveLink', ['link']],
  ['save-window', 'menuSaveWindow', ['page', 'action']],
  ['suspend', 'menuSuspend', ['page', 'action']],
  ['dedupe', 'menuDedupe', ['action']],
]
export const language = async (): Promise<Lang> => (await loadView())?.settings.language ?? browserLang()

let chain: Promise<unknown> = Promise.resolve()
export function buildMenus() {
  chain = chain.then(async () => {
    const lang = await language()
    await chrome.contextMenus.removeAll()
    for (const [id, key, contexts] of MENUS) chrome.contextMenus.create({ id, title: t(lang, key), contexts }, () => void chrome.runtime.lastError)
  }).catch(() => {})
  return chain
}

export function watchMenus() {
  chrome.contextMenus.onClicked.addListener(async (info, tab) => {
    switch (info.menuItemId) {
      case 'go-tabcat': return openDashboard()
      case 'save-tab': if (tab) await save([tab]); return
      case 'save-link':
        if (info.linkUrl) await O.add({ to: await savingTo(), tabs: [{ url: info.linkUrl, title: info.selectionText || info.linkUrl, icon: '' }] })
        return
      case 'save-window': if (tab) await saveWindow(tab.windowId); return
      case 'suspend': await suspend({ windowId: tab?.windowId }); return
      case 'dedupe': await closeDuplicates(); return
    }
  })
}
