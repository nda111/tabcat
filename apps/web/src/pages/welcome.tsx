// The welcome page, which the extension opens once it's installed (1.x's welcome.html, for 2.0: 1.x's three ways to use tabcat are
// one now, the dashboard here, with a server of one's own through the hub if wanted): what tabcat is, its shortcuts, the way in
import { motion } from 'motion/react'
import { Keyboard, LayoutGrid, Server } from 'lucide-react'
import type { ReactNode } from 'react'
import { Button } from '@corecat/ui/components/button'
import { transitions } from '@corecat/ui/motion'
import { words } from '../i18n'
import { Logo } from '../ui/Symbol'
import { startPage } from './page'

const w = words({
  title: 'Welcome', hello: 'tabcat is ready',
  lead: 'Save your tabs into groups and open them again whenever you need.',
  shortcut: 'Press {keys} anywhere to open your dashboard.',
  boardTitle: 'Your dashboard', boardText: 'Your workspaces, groups and links live here, in this browser. Drag your open tabs onto the board, or save the tab you\'re on with tabcat\'s toolbar button.', open: 'Open the dashboard',
  keysTitle: 'Shortcuts', keysText: '{save} saves the tab you\'re on, {window} all the tabs in its window, and {menu} opens tabcat\'s toolbar menu. To change them, open {page} in a new tab.',
  serverTitle: 'Your own server (optional)', serverText: 'The same tabs on every computer, and workspaces to share: connect tabcat to a server you run, or one someone you trust runs, through the hub. Without one, tabcat works just the same.', server: 'How to run a server',
}, {
  title: '환영합니다', hello: 'tabcat이 준비됐어요',
  lead: '탭을 그룹으로 저장해 두고 필요할 때 다시 여세요.',
  shortcut: '어디서든 {keys}를 누르면 대시보드가 열려요.',
  boardTitle: '대시보드', boardText: '워크스페이스, 그룹, 링크는 이 브라우저 안의 대시보드에 있어요. 열린 탭을 판으로 끌어다 놓거나, tabcat 툴바 버튼으로 지금 보는 탭을 저장하세요.', open: '대시보드 열기',
  keysTitle: '단축키', keysText: '{save}는 지금 보는 탭을, {window}는 그 창의 탭 전부를 저장하고, {menu}는 tabcat 툴바 메뉴를 열어요. 바꾸려면 새 탭에서 {page}를 여세요.',
  serverTitle: '내 서버 (선택)', serverText: '모든 컴퓨터에서 같은 탭을, 함께 쓰는 워크스페이스를. 직접 운영하거나 믿는 사람이 운영하는 서버에 허브를 통해 연결하세요. 서버가 없어도 tabcat은 똑같이 동작해요.', server: '서버 운영 방법',
})

const MAC = /Mac|iPhone|iPad/.test(navigator.platform)
const SHORTCUTS = /Edg\//.test(navigator.userAgent) ? 'edge://extensions/shortcuts' : 'chrome://extensions/shortcuts'
const Keys = ({ keys }: { keys: string }) => <kbd>{keys}</kbd>
/** One of the sentences, with things put in its {places} */
function say(key: Parameters<typeof w>[0], parts: Record<string, ReactNode>) {
  const text = w(key, Object.fromEntries(Object.keys(parts).map((k) => [k, `{${k}}`])))
  return text.split(/(\{\w+\})/).map((bit, i) => { const m = /^\{(\w+)\}$/.exec(bit); return m ? <span key={i}>{parts[m[1]!]}</span> : bit })
}

function Way({ i, icon, title, children }: { i: number; icon: ReactNode; title: string; children: ReactNode }) {
  return (
    <motion.article className="doc-card way shadow-sm" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ ...transitions.base, delay: 0.08 + i * 0.07 }}>
      <span className="way-icon" aria-hidden>{icon}</span>
      <div className="way-body"><h2>{title}</h2>{children}</div>
    </motion.article>
  )
}

function Welcome() {
  return (
    <>
      <motion.section className="welcome-hero" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={transitions.base}>
        <Logo className="logo" />
        <h1>{w('hello')}</h1>
        <p>{w('lead')}</p>
        <p className="text-foreground">{say('shortcut', { keys: <Keys keys={MAC ? '⌘ Shift X' : 'Ctrl+Shift+X'} /> })}</p>
      </motion.section>
      <div className="welcome-ways">
        <Way i={0} icon={<LayoutGrid />} title={w('boardTitle')}>
          <p>{w('boardText')}</p>
          <div className="way-actions"><Button asChild><a href="./">{w('open')}</a></Button></div>
        </Way>
        <Way i={1} icon={<Keyboard />} title={w('keysTitle')}>
          <p>{say('keysText', { save: <Keys keys="Alt+Shift+S" />, window: <Keys keys="Alt+Shift+A" />, menu: <Keys keys="Alt+Shift+C" />, page: <code className="select-all">{SHORTCUTS}</code> })}</p>
        </Way>
        <Way i={2} icon={<Server />} title={w('serverTitle')}>
          <p>{w('serverText')}</p>
          <div className="way-actions"><Button asChild variant="outline"><a href="https://hubcat.ghyeok.com/" target="_blank" rel="noopener">{w('server')}</a></Button></div>
        </Way>
      </div>
    </>
  )
}

void startPage({ title: () => `tabcat · ${w('title')}`, body: () => <Welcome /> })
