// Which of the dashboard's dialogs is open (one at a time): settings, about, help, Recently deleted, the account. Opened from the
// sidebar's buttons, a menu or a shortcut; shown by Dialogs.tsx.
import { useSyncExternalStore } from 'react'

export type Panel = 'settings' | 'about' | 'help' | 'trash' | 'account' | 'mail' | 'share' | 'missed'
let open: { panel: Panel; arg?: unknown } | null = null
const listeners = new Set<() => void>()

export function openPanel(panel: Panel, arg?: unknown) { open = { panel, arg }; for (const l of listeners) l() }
export function closePanel() { open = null; for (const l of listeners) l() }
export const usePanel = () => useSyncExternalStore((fn) => { listeners.add(fn); return () => { listeners.delete(fn) } }, () => open)
/** What each dialog is given: whether it's open (false: it closes, as it goes), how to close it, what it was opened with */
export type PanelProps = { open: boolean; onClose: () => void; arg?: unknown }
