// About (1.x's #info): the extension's version (if there's one), the dashboard's, and where tabcat lives. (2.0: no updates to check
// for here: the store updates the extension, and the dashboard is the site's)
import type { MouseEvent } from 'react'
import { flushSync } from 'react-dom'
import { Button } from '@corecat/ui/components/button'
import { Dialog, DialogFooter, DialogHeader, DialogTitle } from '@corecat/ui/components/dialog'
import { ScrollingDialogContent } from './scrolls'
import * as ext from '../ext'
import { words } from '../i18n'
import { useLang } from './lang'
import type { PanelProps } from './panels'
import { Logo } from './Symbol'
import './dialogs.css'

const w = words({
  title: 'About', extension: 'Extension', notConnected: 'not connected', dashboard: 'Dashboard', source: 'Source code', privacy: 'Privacy',
  issues: 'Report a problem', license: 'License', close: 'Close',
}, {
  title: '정보', extension: '확장 프로그램', notConnected: '연결되지 않음', dashboard: '대시보드', source: '소스 코드', privacy: '개인정보처리방침',
  issues: '문제 신고', license: '라이선스', close: '닫기',
})
const REPO = 'https://github.com/nda111/tabcat'

export function AboutDialog({ open, onClose }: PanelProps) {
  useLang()
  // A link followed: the dialog goes at once (no fading out, which would wait, the tab behind, for the page's return), then the page
  // opens. (A middle or modified click: the browser's own way, the dialog staying.)
  const follow = (e: MouseEvent<HTMLAnchorElement>) => {
    if (e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return
    e.preventDefault()
    const root = document.documentElement
    root.dataset.goingAt = ''
    flushSync(onClose)
    window.open(e.currentTarget.href, '_blank', 'noopener')
    requestAnimationFrame(() => delete root.dataset.goingAt)
  }
  const a = (href: string, text: string) => <a href={href} target="_blank" rel="noopener" onClick={follow}>{text}</a>
  return (
    <Dialog open={open} onOpenChange={(v) => { if (!v) onClose() }}>
      <ScrollingDialogContent id="info" className="tc-dialog sm:max-w-[420px]" showCloseButton={false} aria-describedby={undefined}>
        <DialogHeader><DialogTitle className="logo-title"><Logo className="title-logo" />{w('title')}</DialogTitle></DialogHeader>
        <dl className="info-list">
          <dt>{w('extension')}</dt><dd id="info-ext">{ext.extension()?.version ?? w('notConnected')}</dd>
          <dt>{w('dashboard')}</dt><dd id="info-dash">{__VERSION__}</dd>
          <dt>{w('source')}</dt><dd>{a(REPO, 'github.com/nda111/tabcat')}</dd>
          <dt>{w('privacy')}</dt><dd>{a('./privacy.html', 'tabcat.ghyeok.com/privacy')}</dd>
          <dt>{w('issues')}</dt><dd>{a(`${REPO}/issues`, 'github.com/nda111/tabcat/issues')}</dd>
        </dl>
        <DialogFooter className="info-foot">
          <span className="info-legal">© 2026 Yu Geunhyeok · {a(`${REPO}/blob/main/LICENSE`, w('license'))}</span>
          <Button type="button" id="info-close" onClick={onClose}>{w('close')}</Button>
        </DialogFooter>
      </ScrollingDialogContent>
    </Dialog>
  )
}
