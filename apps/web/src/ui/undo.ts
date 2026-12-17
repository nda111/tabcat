// What an undo step is called (a toast after Ctrl+Z says what was undone), and the toast after a change that offers to undo it
import { toast } from 'sonner'
import * as history from '../data/history'
import { words } from '../i18n'

const w = words({
  undid: 'Undone: {what}', redid: 'Redone: {what}', undo: 'Undo', nothing: 'Nothing to undo',
  'add-workspace': 'new workspace', 'add-category': 'new category', 'add-group': 'new group', 'add-folder': 'new folder', 'add-link': 'new link',
  edit: 'edit', note: 'note', task: 'task', delete: 'delete', duplicate: 'duplicate', move: 'move', sort: 'sort', dedupe: 'duplicates removed',
  'default-group': 'default group', restore: 'restore', forget: 'deleted permanently', save: 'tabs saved', 'close-tabs': 'tabs closed', import: 'import',
  outbox: 'tabs saved', columns: 'columns', settings: 'settings', sample: 'sample workspaces', merge: 'groups merged', user: 'change',
}, {
  undid: '실행 취소: {what}', redid: '다시 실행: {what}', undo: '실행 취소', nothing: '실행 취소할 것이 없어요',
  'add-workspace': '새 워크스페이스', 'add-category': '새 카테고리', 'add-group': '새 그룹', 'add-folder': '새 폴더', 'add-link': '새 링크',
  edit: '편집', note: '노트', task: '할 일', delete: '삭제', duplicate: '복제', move: '옮기기', sort: '정렬', dedupe: '중복 지우기',
  'default-group': '기본 그룹', restore: '되살리기', forget: '완전히 삭제', save: '탭 저장', 'close-tabs': '탭 닫기', import: '가져오기',
  outbox: '탭 저장', columns: '칸', settings: '설정', sample: '예시 워크스페이스', merge: '그룹 합치기', user: '변경',
})
type Label = Parameters<typeof w>[0]
const what = (label: string) => w((label in LABELS ? label : 'user') as Label)
const LABELS: Record<string, true> = Object.fromEntries(['add-workspace', 'add-category', 'add-group', 'add-folder', 'add-link', 'edit', 'note', 'task', 'delete', 'duplicate', 'move', 'sort', 'dedupe', 'default-group', 'restore', 'forget', 'save', 'close-tabs', 'import', 'outbox', 'columns', 'settings', 'sample', 'merge'].map((k) => [k, true]))

export const undoText = (way: 'undo' | 'redo', e: history.Entry) => w(way === 'undo' ? 'undid' : 'redid', { what: what(e.label) })

/** A toast saying `message`, with Undo (that change, `entry`: store.change's how.entry, or the last one) */
export function undoToast(message: string, entry?: string) {
  const id = entry ?? history.state().undo?.id
  toast(message, { action: { label: w('undo'), onClick: () => void history.undo(id) } })
}
