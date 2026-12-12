// Asking before something that can't be taken back at once (deleting a workspace, say)
import { useSyncExternalStore } from 'react'
import { Button } from '@corecat/ui/components/button'
import { Dialog, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@corecat/ui/components/dialog'
import { ScrollingDialogContent } from './scrolls'
import { t } from '../i18n'

type Ask = { title: string; text?: string; ok: string; danger?: boolean; done: (yes: boolean) => void }
let ask: Ask | null = null
const listeners = new Set<() => void>()
export function confirmDialog(o: Omit<Ask, 'done'>): Promise<boolean> {
  // (a frame later: a menu that asked, closing, would take the dialog for an outside click and close it)
  return new Promise((done) => requestAnimationFrame(() => { ask = { ...o, done }; for (const l of listeners) l() }))
}
export function ConfirmHost() {
  const a = useSyncExternalStore((fn) => { listeners.add(fn); return () => listeners.delete(fn) }, () => ask)
  if (!a) return null
  const close = (yes: boolean) => { ask = null; for (const l of listeners) l(); a.done(yes) }
  return (
    <Dialog open onOpenChange={(on) => { if (!on) close(false) }}>
      <ScrollingDialogContent id="confirm" className="sm:max-w-sm">
        <DialogHeader><DialogTitle>{a.title}</DialogTitle>{a.text ? <DialogDescription>{a.text}</DialogDescription> : null}</DialogHeader>
        <DialogFooter>
          <Button variant="outline" onClick={() => close(false)}>{t('cancel')}</Button>
          <Button variant={a.danger ? 'destructive' : 'default'} id="confirm-ok" onClick={() => close(true)}>{a.ok}</Button>
        </DialogFooter>
      </ScrollingDialogContent>
    </Dialog>
  )
}
