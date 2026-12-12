// The page GitHub Pages shows for an address that isn't there (404.html, 1.x's): in the dashboard's language, and the way back to it.
// Its number comes in large, in tabcat's colour, after the card.
import { motion } from 'motion/react'
import { Button } from '@corecat/ui/components/button'
import { ScrollArea } from '@corecat/ui/components/scroll-area'
import { transitions } from '@corecat/ui/motion'
import { words } from '../i18n'
import { Logo } from '../ui/Symbol'
import { Card, startPage } from './page'

const w = words(
  { title: 'There\'s nothing here.', text: 'The address may be mistyped, or the page has moved.', home: 'Go to the dashboard' },
  { title: '여기엔 아무것도 없어요.', text: '주소가 잘못됐거나 페이지가 옮겨졌을 수 있어요.', home: '대시보드로' },
)

function NotFound() {
  return (
    <ScrollArea className="h-full">
    <main className="nf">
      <Card className="nf-card">
        <div className="nf-brand"><Logo className="size-[22px]" />tabcat</div>
        <motion.p className="nf-code" initial={{ opacity: 0, y: 8, scale: 0.92 }} animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ ...transitions.move, delay: 0.08 }}>404</motion.p>
        <h1>{w('title')}</h1>
        <p className="nf-text">{w('text')}</p>
        <Button asChild><a href="./">{w('home')}</a></Button>
      </Card>
    </main>
    </ScrollArea>
  )
}

void startPage({ title: () => '404 · tabcat', body: () => <NotFound />, frame: false })
