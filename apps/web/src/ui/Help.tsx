// Help (1.x's #help): how tabcat works, section by section, with "Take the tour" (on a computer only) and "Add sample workspaces" at its top. `?` opens it
// (not while typing).
import { useEffect } from 'react'
import { Compass, LayoutGrid } from 'lucide-react'
import { Button } from '@corecat/ui/components/button'
import { Dialog, DialogFooter, DialogHeader, DialogTitle } from '@corecat/ui/components/dialog'
import { ScrollingDialogContent } from './scrolls'
import { uid } from '../data/model'
import { sampleWorkspaces } from '../data/sample'
import { change } from '../data/store'
import { currentLang, words } from '../i18n'
import { useLang } from './lang'
import { openPanel, type PanelProps } from './panels'
import { setUi, useNarrow } from './state'
import { Logo } from './Symbol'
import { startTour, tourHere } from './Tour'
import { undoToast } from './undo'
import './dialogs.css'

const w = words({ title: 'Help', tour: 'Take the tour', sample: 'Add sample workspaces', sampleAdded: 'Sample workspaces added', close: 'Close' },
  { title: '도움말', tour: '둘러보기 시작', sample: '샘플 워크스페이스 추가', sampleAdded: '샘플 워크스페이스를 추가했어요', close: '닫기' })

// the sections, as 1.x had them (its locales' help.*.html; 2.0: no auto-suspend, the data kept by the dashboard)
const EN = {
  org: `<h4>How things are organized</h4>
<p><b>Workspace</b> › <b>Category</b> › <b>Group</b> › <b>Folder</b> (up to 4 levels) and <b>Link</b>.
Pick a workspace on the left and a category in the bar above the board; groups are the cards on the board.</p>`,
  saving: `<h4>Saving tabs</h4>
<ul>
<li>Drag a tab from <b>Open tabs</b> onto a group, a folder or between links. <kbd>Shift</kbd>-click or <kbd>Shift</kbd>-drag to pick several tabs (across windows), then drag one to bring them all, or right-click for Save / Suspend / Move to a new window / Close.</li>
<li>Drag a window's header to save every tab in it; drop on the gap between groups or below a column to make a new group.</li>
<li>Toolbar button: rename the tab and pick any group or folder under <b>Save to</b>.</li>
<li>Saved tabs close when <i>Close tabs after saving</i> is on (Settings).</li>
</ul>`,
  board: `<h4>The board</h4>
<ul>
<li>Groups stack in columns; the number of columns is in the category bar and in Settings.</li>
<li>Drag a group by its header: drop on a card's top or bottom edge, a gap, or the space below a column to place it; drop on the middle of another group to merge them.</li>
<li>Hover a gap between groups and click the line, or hover below a column, to add a group there.</li>
<li>Click empty space in a group's header to collapse or expand it; double-click its name to edit.</li>
</ul>`,
  select: `<h4>Selecting groups</h4>
<ul>
<li>Drag a box over empty board space, or <kbd>Ctrl</kbd>/<kbd>⌘</kbd>- or <kbd>Shift</kbd>-click a header. In the box, <kbd>Shift</kbd> inverts, <kbd>Ctrl</kbd>/<kbd>⌘</kbd> adds.</li>
<li>While groups are selected, clicks select instead of opening links. Drag one to move them all (<kbd>Esc</kbd> while dragging puts them back); <kbd>Alt</kbd>+arrows move them by one; <kbd>Delete</kbd> removes them; <kbd>Esc</kbd> clears.</li>
<li>Links and folders: <kbd>Shift</kbd>-click to select; selection stays within the first item's group, where a plain click then selects too. <kbd>Ctrl</kbd>/<kbd>⌘</kbd>-click opens a link in the background. <kbd>Shift</kbd>-drag a box within a group to select its rows. Right-click a selected item for actions on all of them.</li>
<li>Workspaces and categories: <kbd>Ctrl</kbd>/<kbd>⌘</kbd>-click selects one more, <kbd>Shift</kbd>-click a range; drag to move them.</li>
</ul>`,
  notes: `<h4>Notes and symbols</h4>
<ul>
<li>Group notes are Markdown with task checkboxes (<code>[ ]</code>, <code>[x]</code>) and math: <code>$…$</code> or <code>\\(…\\)</code> inline, <code>$$…$$</code> or <code>\\[…\\]</code> on its own, and LaTeX environments such as <code>\\begin{align}…\\end{align}</code> or <code>\\begin{pmatrix}…\\end{pmatrix}</code>.</li>
<li>A symbol is one emoji, letter or digit, or the tabcat logo; search emoji by name (in English) in the editor.</li>
</ul>`,
  memory: `<h4>Memory</h4>
<ul>
<li><b>Suspend</b> unloads the other tabs you aren’t looking at (they load again when opened or <b>resumed</b>); <b>Dedupe</b> closes duplicate tabs.</li>
</ul>`,
  keys: `<h4>Shortcuts</h4>
<table class="keys">
<tr><td><kbd>Ctrl</kbd>+<kbd>F</kbd></td><td>Search</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>Z</kbd> / <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>Z</kbd></td><td>Undo / redo (deleting, moving, saving, closing duplicates…)</td></tr>
<tr><td><kbd>?</kbd></td><td>This guide</td></tr>
<tr><td><kbd>Delete</kbd> · <kbd>Esc</kbd></td><td>Delete / clear selected groups</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>Enter</kbd></td><td>Save a note or the editor</td></tr>
<tr><td>Letter in a menu</td><td>Run that entry of a right-click / ⋯ menu (e.g. <kbd>D</kbd> delete, <kbd>E</kbd> edit)</td></tr>
<tr><td><kbd>Alt</kbd>+<kbd>Shift</kbd>+<kbd>S</kbd> / <kbd>A</kbd></td><td>Save this tab / window (anywhere)</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>X</kbd></td><td>Bring up the dashboard; again to go back (anywhere)</td></tr>
</table>`,
  data: `<h4>Your data</h4>
<p>Everything is kept in this browser; nothing is sent anywhere unless you connect a tabcat server of your own. Export / import it (or just your settings) in Settings.</p>`,
}
const KO: typeof EN = {
  org: `<h4>구성</h4>
<p><b>워크스페이스</b> › <b>카테고리</b> › <b>그룹</b> › <b>폴더</b>(최대 4단계) 순서로 <b>링크</b>를 담아요.
왼쪽에서 워크스페이스를, 보드 위 막대에서 카테고리를 골라보세요. 보드에 보이는 카드 하나하나가 그룹이에요.</p>`,
  saving: `<h4>탭 저장</h4>
<ul>
<li><b>열린 탭</b>에서 탭을 끌어 그룹이나 폴더, 링크 사이에 놓으면 저장돼요. <kbd>Shift</kbd>+클릭이나 <kbd>Shift</kbd>+드래그로 여러 탭을 고를 수 있고(다른 창의 탭도 함께), 하나만 끌어도 모두 같이 옮겨져요. 우클릭하면 저장, 재우기, 새 창으로 옮기기, 닫기를 할 수 있어요.</li>
<li>창 머리글을 끌면 그 창의 탭이 한꺼번에 저장돼요. 그룹 사이 틈이나 열 아래에 놓으면 새 그룹이 생겨요.</li>
<li>툴바 버튼으로는 보던 탭을 바로 저장할 수 있어요. 이름을 고치고 <b>저장 위치</b>에서 그룹이나 폴더를 골라보세요.</li>
<li>설정에서 <i>저장한 탭 닫기</i>를 켜 두면 저장한 탭은 닫혀요.</li>
</ul>`,
  board: `<h4>보드</h4>
<ul>
<li>그룹은 열에 차곡차곡 쌓여요. 열 개수는 카테고리 막대나 설정에서 바꿀 수 있어요.</li>
<li>그룹은 머리글을 잡고 끌어보세요. 카드의 위아래 가장자리나 틈, 열 아래 빈 곳에 놓으면 그 자리로 옮겨지고, 다른 그룹 한가운데에 놓으면 두 그룹이 하나로 합쳐져요.</li>
<li>그룹 사이 틈에 마우스를 올려 나타나는 선을 누르거나 열 아래에 마우스를 올리면, 그 자리에 새 그룹을 만들 수 있어요.</li>
<li>그룹 머리글의 빈 곳을 누르면 접고 펼 수 있고, 이름을 더블클릭하면 고칠 수 있어요.</li>
</ul>`,
  select: `<h4>그룹 선택</h4>
<ul>
<li>보드의 빈 곳에서 상자를 그리거나 머리글을 <kbd>Ctrl</kbd>/<kbd>⌘</kbd>+클릭 또는 <kbd>Shift</kbd>+클릭해 그룹을 골라요. 상자를 그릴 때 <kbd>Shift</kbd>를 누르면 선택이 반대로 바뀌고, <kbd>Ctrl</kbd>/<kbd>⌘</kbd>를 누르면 지금 선택에 더해져요.</li>
<li>그룹을 고른 동안에는 링크를 눌러도 열리지 않고 선택돼요. 하나를 끌면 고른 것이 모두 함께 옮겨지고(끄는 중에 <kbd>Esc</kbd>를 누르면 제자리로), <kbd>Alt</kbd>+화살표로 한 칸씩 옮기고, <kbd>Delete</kbd>로 지우고, <kbd>Esc</kbd>로 선택을 풀어요.</li>
<li>링크와 폴더는 <kbd>Shift</kbd>+클릭으로 골라요. 처음 고른 항목이 있는 그룹 안에서만 고를 수 있고, 그 그룹에서는 그냥 눌러도 골라져요. <kbd>Ctrl</kbd>/<kbd>⌘</kbd>+클릭하면 링크가 뒤쪽 탭에서 열려요. 그룹 안에서 <kbd>Shift</kbd>+드래그로 상자를 그리면 줄이 선택돼요. 고른 항목을 우클릭하면 한꺼번에 할 수 있는 일이 나와요.</li>
<li>워크스페이스와 카테고리는 <kbd>Ctrl</kbd>/<kbd>⌘</kbd>+클릭으로 하나씩 더하고, <kbd>Shift</kbd>+클릭으로 범위를 골라요. 끌어서 옮길 수 있어요.</li>
</ul>`,
  notes: `<h4>노트와 심볼</h4>
<ul>
<li>그룹 노트는 마크다운으로 써요. 할 일 체크박스(<code>[ ]</code>, <code>[x]</code>)와 수식도 쓸 수 있어요. 문장 속 수식은 <code>$…$</code>나 <code>\\(…\\)</code>, 따로 한 줄은 <code>$$…$$</code>나 <code>\\[…\\]</code>로 쓰고, <code>\\begin{align}…\\end{align}</code>, <code>\\begin{pmatrix}…\\end{pmatrix}</code> 같은 LaTeX 환경도 쓸 수 있어요.</li>
<li>심볼로는 이모지, 글자, 숫자, tabcat 로고 중 하나를 고를 수 있어요. 편집 창에서 이모지를 영어 이름으로 검색해보세요.</li>
</ul>`,
  memory: `<h4>메모리</h4>
<ul>
<li><b>재우기</b>는 지금 보고 있지 않은 탭을 메모리에서 내려요. 탭을 열거나 <b>깨우면</b> 다시 불러와요. <b>중복 정리</b>는 같은 주소로 열린 탭을 하나만 남기고 닫아요.</li>
</ul>`,
  keys: `<h4>단축키</h4>
<table class="keys">
<tr><td><kbd>Ctrl</kbd>+<kbd>F</kbd></td><td>검색</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>Z</kbd> / <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>Z</kbd></td><td>실행 취소 / 다시 실행 (삭제, 이동, 저장, 중복 정리 등)</td></tr>
<tr><td><kbd>?</kbd></td><td>이 도움말</td></tr>
<tr><td><kbd>Delete</kbd> · <kbd>Esc</kbd></td><td>고른 그룹 지우기 / 선택 풀기</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>Enter</kbd></td><td>노트나 편집 창 저장</td></tr>
<tr><td>메뉴의 글자</td><td>우클릭이나 ⋯ 메뉴에서 그 항목 실행 (예: <kbd>D</kbd> 삭제, <kbd>E</kbd> 수정)</td></tr>
<tr><td><kbd>Alt</kbd>+<kbd>Shift</kbd>+<kbd>S</kbd> / <kbd>A</kbd></td><td>보던 탭 / 창 저장 (어디서나)</td></tr>
<tr><td><kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>X</kbd></td><td>대시보드 불러오기, 다시 누르면 보던 탭으로 (어디서나)</td></tr>
</table>`,
  data: `<h4>내 데이터</h4>
<p>모든 데이터는 이 브라우저 안에 저장되고, 내 tabcat 서버에 연결하지 않는 한 어디로도 보내지 않아요. 설정에서 데이터(또는 설정만)를 내보내거나 가져올 수 있어요.</p>`,
}

/** The sample workspaces (a work board, a study board, a trip), in the page's language, beside what's there: one undo step; the first shown */
export async function addSamples() {
  const entry = uid()
  const ids = await change((d) => { const add = sampleWorkspaces(currentLang()); d.workspaces.push(...add); return add.map((n) => n.id) }, { by: 'user', label: 'sample', entry })
  if (ids[0]) setUi({ workspace: ids[0] })
  undoToast(w('sampleAdded'), entry)
}

export function HelpDialog({ open, onClose }: PanelProps) {
  useLang()
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== '?' || e.ctrlKey || e.metaKey || e.altKey) return
      const at = e.target as HTMLElement | null
      if (at?.closest('input, textarea, select, [contenteditable=""], [contenteditable=true], [role=dialog], [role=menu]')) return
      e.preventDefault()
      openPanel('help')
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])
  const text = currentLang() === 'ko' ? KO : EN
  const narrow = useNarrow() // (the tour: a computer's only (Tour.tsx's tourHere); narrowed while open, its button goes)
  return (
    <Dialog open={open} onOpenChange={(v) => { if (!v) onClose() }}>
      {/* (it opens at its top: no field to focus, and the first button isn't) */}
      <ScrollingDialogContent id="help" className="tc-dialog sm:max-w-[620px]" showCloseButton={false} aria-describedby={undefined} onOpenAutoFocus={(e) => e.preventDefault()}>
        <DialogHeader className="help-head">
          <DialogTitle className="logo-title"><Logo className="title-logo" />{w('title')}</DialogTitle>
          <span className="help-tools">
            {!narrow && tourHere() && <Button type="button" size="sm" variant="outline" id="help-tour" onClick={() => { onClose(); startTour() }}><Compass />{w('tour')}</Button>}
            <Button type="button" size="sm" variant="outline" id="help-sample" onClick={() => { onClose(); void addSamples() }}><LayoutGrid />{w('sample')}</Button>
          </span>
        </DialogHeader>
        <div className="guide">
          {(Object.keys(text) as (keyof typeof EN)[]).map((k) => <section key={k} data-section={k} dangerouslySetInnerHTML={{ __html: text[k] }} />)}
        </div>
        <DialogFooter><Button type="button" id="help-close" onClick={onClose}>{w('close')}</Button></DialogFooter>
      </ScrollingDialogContent>
    </Dialog>
  )
}
