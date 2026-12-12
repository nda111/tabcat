// The extension's own pages (the popup) ask the worker: it does what closes them (the popup goes as its tab is closed). Each acts on the
// popup's window: the tab in front there, its tabs.
import { openDashboard } from './dashboard'
import { lastSave, save, saveWindow, undoLast } from './saving'
import { dashboardKnown, isDashboard, urlOf } from './env'
import { closeDuplicates, duplicates, isSaveable, suspend, suspendable } from './tabs'
import { loadView, savingTo, setLastGroupId } from './view'

type Args = { windowId?: number; to?: string | null; closeAfter?: boolean; title?: string }
const front = async (windowId?: number) => (await chrome.tabs.query(windowId != null ? { windowId, active: true } : { active: true, lastFocusedWindow: true }))[0]
const handlers: Record<string, (a: Args) => Promise<unknown>> = {
  popupState: async (a) => {
    await dashboardKnown
    const view = await loadView(), tab = await front(a.windowId)
    return {
      view,
      // the popup's first pick: the default group, else the last used (1.x)
      to: await savingTo(view),
      // the tab in front, to save: its name, address and icon (on the dashboard itself, nothing to save)
      tab: tab && { title: tab.title || urlOf(tab), url: urlOf(tab), icon: /^https?:/.test(tab.favIconUrl || '') ? tab.favIconUrl! : '', saveable: isSaveable(tab), dashboard: isDashboard(urlOf(tab)) },
      last: !!(await lastSave()),
      dupes: duplicates(await chrome.tabs.query({})).length,
      sleepy: suspendable(await chrome.tabs.query(a.windowId != null ? { windowId: a.windowId } : {})).length,
      shortcut: (await chrome.commands.getAll()).find((c) => c.name === 'open-dashboard')?.shortcut || '',
    }
  },
  // (the group or folder saved to, remembered: the last used, as 1.x)
  saveTab: async (a) => {
    const t = await front(a.windowId)
    const r = t ? await save([t], { to: a.to, closeAfter: a.closeAfter, title: a.title }) : null
    if (r && a.to) await setLastGroupId(a.to)
    return r
  },
  saveWindow: async (a) => { const w = a.windowId ?? (await front())?.windowId; return w != null ? saveWindow(w, a) : null },
  undo: () => undoLast(),
  suspend: async (a) => suspend({ windowId: a.windowId }),
  dedupe: async () => (await closeDuplicates()).length,
  openDashboard: () => openDashboard(),
}

export function watchOwn() {
  chrome.runtime.onMessage.addListener((msg: { cmd?: string; args?: Args }, sender, answer) => {
    if (sender.id !== chrome.runtime.id || !sender.url?.startsWith(chrome.runtime.getURL(''))) return false
    const fn = handlers[msg?.cmd ?? '']
    if (!fn) return false
    fn(msg.args ?? {}).then(answer, () => answer(null))
    return true
  })
}
