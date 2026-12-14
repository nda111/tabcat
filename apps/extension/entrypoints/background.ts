// tabcat's extension: only what the browser has to do (05_v2_bridge.md). The data, its history, the trash and syncing are the dashboard's
// (tabcat.ghyeok.com); the extension reads and moves tabs, keeps tab groups looking like their group, brings the dashboard, and keeps
// what's saved from the popup, the menu or a shortcut until the dashboard takes it.
import { answerFamily } from '@corecat/extension/family'
import { toggleDashboard, watchDashboard } from '../lib/dashboard'
import { watchBridge } from '../lib/bridge'
import { buildMenus, watchMenus } from '../lib/menus'
import { save, saveWindow } from '../lib/saving'
import { watchOwn } from '../lib/own'
import { watchTabGroups } from '../lib/tabgroups'
import { DEFAULT_DASHBOARD } from '../lib/env'
import { followSites } from '@corecat/extension/sites'
import { BRIDGE_SCRIPT, watchSites } from '../lib/sites'

export default defineBackground(() => {
  // (the servers' own sites allowed: their connection scripts put back after the extension updates or reloads, or the browser starts;
  // Chrome keeps the list and the permission but drops the scripts)
  followSites({ script: BRIDGE_SCRIPT })
  const local = import.meta.env.MODE === 'test' || import.meta.env.MODE === 'development'
  answerFamily({ app: 'tabcat', local })
  watchBridge({ local })
  watchDashboard()
  watchTabGroups()
  watchMenus()
  watchOwn()
  watchSites()
  chrome.runtime.onInstalled.addListener(() => void buildMenus())
  // newly installed: the welcome page (what tabcat is, its shortcut, the way to the dashboard), as 1.x
  chrome.runtime.onInstalled.addListener(({ reason }) => { if (reason === 'install' && !local) void chrome.tabs.create({ url: new URL('welcome.html', DEFAULT_DASHBOARD).href }) })
  chrome.runtime.onStartup.addListener(() => void buildMenus())
  chrome.commands.onCommand.addListener(async (command, tab) => {
    if (command === 'open-dashboard') return toggleDashboard(tab)
    if (command === 'save-tab') {
      const [t] = tab ? [tab] : await chrome.tabs.query({ active: true, currentWindow: true })
      if (t) await save([t])
    } else if (command === 'save-window') await saveWindow((await chrome.windows.getLastFocused()).id!)
  })
})
