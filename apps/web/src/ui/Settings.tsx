// Settings (1.x's #settings): General (language), Appearance (theme, text size, board columns), Saving (the default group, closing
// saved tabs), Tabs (the pinned dashboard, tab groups when opening all), Data (export / import the data or the settings, what the first
// connect kept aside here and the account's earlier data saved on the server, reset) and Shortcuts. Each change is the user's, one undo
// step; the pinned dashboard is this browser's alone. Rows that need the extension are shown only with it (its caps).
import { MissedRow } from './Missed'
import { KeptData, SavedOnServer } from './FirstConnect'
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Download, HardDriveDownload, HardDriveUpload, Monitor, Moon, RotateCcw, Sparkles, Sun, Upload } from 'lucide-react'
import { toast } from 'sonner'
import { Button } from '@corecat/ui/components/button'
import { Checkbox } from '@corecat/ui/components/checkbox'
import { Dialog, DialogFooter, DialogHeader, DialogTitle } from '@corecat/ui/components/dialog'
import { ScrollingDialogContent } from './scrolls'
import { NumberInput } from '@corecat/ui/components/number-input'
import { Segmented } from '@corecat/ui/components/segmented'
import { Select } from '@corecat/ui/components/select'
import { Slider } from '@corecat/ui/components/slider'
import { changeSmoothly } from '@corecat/ui/lib/smoothly'
import * as ext from '../ext'
import { resolveLang, setLang, words } from '../i18n'
import { setDefaultGroup } from '../data/actions'
import { applySettings, dataFile, dataFileName, download, importWorkspaces, readJson, resetSettings, settingsFile, settingsFileName, settingsIn, workspacesIn } from '../data/io'
import { allGroups, locate, MAX_COLUMNS, type Look } from '../data/model'
import * as store from '../data/store'
import { sendView } from '../data/view'
import { confirmDialog } from './Confirm'
import { useDoc } from './doc'
import { lookForDrive, readFromDrive, saveToDrive, useDrive } from '../data/drive'
import { useInstall } from './install'
import { useLang } from './lang'
import { fontScaleOf } from './look'
import type { PanelProps } from './panels'
import { closePanel } from './panels'
import { PickerHost, pickNodes } from './Picker'
import { setUi } from './state'
import { Logo, Sym } from './Symbol'
import { undoToast } from './undo'
import './dialogs.css'
import './settings.css'

const w = words({
  title: 'Settings', general: 'General', app: 'App', installApp: 'Install app', installSide: 'Show in sidebar', language: 'Language', langAuto: 'Browser default',
  appearance: 'Appearance', theme: 'Theme', themeAuto: 'System', themeLight: 'Light', themeDark: 'Dark', motion: 'Motion', motionOn: 'On', motionSystem: 'System',
  fontSize: 'Text size', fontSample: 'This is how text will look.', fs0: 'Smallest', fs1: 'Small', fs2: 'Normal', fs3: 'Large', fs4: 'Largest',
  columns: 'Board columns (1–8)',
  saving: 'Saving', defaultGroup: 'Default group', defaultGroupNone: 'The last one used', closeOnSave: 'Close tabs after saving them',
  tabs: 'Tabs', pinned: 'Keep the dashboard as a pinned tab', groupTabs: 'Group tabs when opening all',
  data: 'Data', export: 'Export data', import: 'Import data', exportSettings: 'Export settings', importSettings: 'Import settings', reset: 'Reset settings',
  dataNote: 'Import adds the selected items as new workspaces; nothing is overwritten. Settings files hold the options above.',
  toDrive: 'Save to dbcat', fromDrive: 'Import from dbcat', settingsToDrive: 'Save settings to dbcat', settingsFromDrive: 'Import settings from dbcat', btnSettingsToDrive: 'Settings to dbcat', btnSettingsFromDrive: 'Settings from dbcat',
  saved: 'Saved “{name}” to dbcat', saveFailed: 'Couldn’t save to dbcat: {error}', locked: 'this file is locked; unlock it in dbcat first',
  exportTitle: 'Export data', exportOk: 'Export', importTitle: 'Import from {file}', importOk: 'Import',
  imported: 'Imported {n} workspaces', imported1: 'Imported 1 workspace', importFailed: 'Import failed: {error}', settingsImported: 'Settings imported',
  resetTitle: 'Reset all settings?', resetText: 'Language, theme, text size, columns and the other options go back to their defaults. Workspaces, groups and links are not reset.',
  resetOk: 'Reset', settingsReset: 'Settings reset to their defaults',
  shortcuts: 'Shortcuts', kSearch: 'search', kSaveTab: 'save tab', kSaveWindow: 'save window', kDashboard: 'open dashboard', kPopup: 'tabcat’s menu', kChange: 'change at',
  missing: 'Ctrl+Shift+X isn’t set to bring up the dashboard: another extension may have it.', setShortcut: 'Set shortcut',
  done: 'Done',
}, {
  title: '설정', general: '일반', app: '앱', installApp: '앱 설치', installSide: '사이드바에 표시', language: '언어', langAuto: '브라우저 기본값',
  appearance: '모양', theme: '테마', themeAuto: '시스템', themeLight: '라이트', themeDark: '다크', motion: '움직임', motionOn: '켜기', motionSystem: '시스템',
  fontSize: '글자 크기', fontSample: '이 크기로 글자가 표시됩니다.', fs0: '아주 작게', fs1: '작게', fs2: '보통', fs3: '크게', fs4: '아주 크게',
  columns: '보드 열 수 (1–8)',
  saving: '저장', defaultGroup: '기본 그룹', defaultGroupNone: '마지막에 쓴 그룹', closeOnSave: '저장한 탭 닫기',
  tabs: '탭', pinned: '대시보드를 고정 탭으로 쓰기', groupTabs: '모두 열기 시 탭 그룹으로 묶기',
  data: '데이터', export: '데이터 내보내기', import: '데이터 가져오기', exportSettings: '설정 내보내기', importSettings: '설정 가져오기', reset: '설정 초기화',
  dataNote: '가져온 항목은 새 워크스페이스로 추가되며 기존 데이터를 덮어쓰지 않습니다. 설정 파일에는 위의 옵션이 담깁니다.',
  toDrive: 'dbcat에 저장', fromDrive: 'dbcat에서 가져오기', settingsToDrive: '설정을 dbcat에 저장', settingsFromDrive: 'dbcat에서 설정 가져오기', btnSettingsToDrive: '설정을 dbcat에 저장', btnSettingsFromDrive: 'dbcat에서 설정 가져오기',
  saved: '“{name}” 파일을 dbcat에 저장했습니다.', saveFailed: 'dbcat에 저장하지 못했습니다: {error}', locked: '잠긴 파일입니다. dbcat에서 먼저 잠금을 풀어 주세요',
  exportTitle: '데이터 내보내기', exportOk: '내보내기', importTitle: '{file}에서 가져오기', importOk: '가져오기',
  imported: '워크스페이스 {n}개를 가져왔습니다.', imported1: '워크스페이스 1개를 가져왔습니다.', importFailed: '가져오기 실패: {error}', settingsImported: '설정을 가져왔습니다.',
  resetTitle: '설정을 모두 초기화할까요?', resetText: '언어, 테마, 글자 크기, 열 개수 등 모든 옵션이 기본값으로 돌아갑니다. 워크스페이스, 그룹, 링크는 초기화되지 않습니다.',
  resetOk: '초기화', settingsReset: '설정을 기본값으로 되돌렸습니다.',
  shortcuts: '단축키', kSearch: '검색', kSaveTab: '탭 저장', kSaveWindow: '창 저장', kDashboard: '대시보드 열기', kPopup: 'tabcat 메뉴', kChange: '변경:',
  missing: '대시보드를 여는 단축키(Ctrl+Shift+X)가 지정되지 않았습니다. 다른 확장 프로그램이 쓰고 있을 수 있습니다.', setShortcut: '단축키 설정',
  done: '완료',
})
const FS = ['fs0', 'fs1', 'fs2', 'fs3', 'fs4'] as const
const SHORTCUTS_PAGE = 'chrome://extensions/shortcuts'

/** A setting changed (one undo step); nothing if it's that already */
function set<K extends keyof Look>(key: K, value: Look[K]) {
  return store.change((d) => { if (d.look[key] === value) return false; d.look[key] = value }, { by: 'user', label: 'settings' })
}
/** The language shown at once, the page fading into it (corecat's smoothly), then kept */
export function setLanguage(v: string) {
  changeSmoothly(() => setLang(resolveLang(v)))
  void set('language', v)
}
function setTheme(v: Look['theme']) {
  // (the page fades from the old look into the new; App.tsx keeps data-theme as the doc has it)
  changeSmoothly(() => { const root = document.documentElement; if (v === 'auto') delete root.dataset.theme; else root.dataset.theme = v }, false)
  void set('theme', v)
}
/** The shortcuts page: a page can't open chrome:// addresses, the extension can */
export function openShortcuts() {
  if (ext.can('openUrls')) void ext.ask('openUrls', { sets: [{ urls: [SHORTCUTS_PAGE] }], active: true })
  else void navigator.clipboard?.writeText(SHORTCUTS_PAGE)
}

function Field({ label, children, id }: { label: string; children: ReactNode; id?: string }) {
  return <div className="field" id={id}><span className="field-label">{label}</span>{children}</div>
}
function Check({ name, checked, onChange, children }: { name: string; checked: boolean; onChange: (v: boolean) => void; children: ReactNode }) {
  return <label className="check"><Checkbox name={name} checked={checked} onCheckedChange={(v) => onChange(v === true)} /><span>{children}</span></label>
}

// Text size: five steps; dragged, the line below takes each step's size as it's passed; let go (or a key), the page takes it
function TextSize({ step }: { step: number }) {
  const [at, setAt] = useState(step)
  const box = useRef<HTMLDivElement>(null)
  useEffect(() => setAt(step), [step])
  useEffect(() => {
    const el = box.current!
    // (the range's own change: let go, or a key)
    const done = (e: Event) => { const v = (e.target as HTMLInputElement).valueAsNumber; if (Number.isInteger(v)) void set('fontScale', v) }
    el.addEventListener('change', done)
    return () => el.removeEventListener('change', done)
  }, [])
  return (
    <div className="fs-field">
      <span className="field-label" id="fs-label">{w('fontSize')}</span>
      <div className="fs-slider" id="fs-slider" ref={box} aria-valuenow={at}>
        <span className="fs-a" aria-hidden>A</span>
        <Slider value={at} min={0} max={4} step={1} label={`${w('fontSize')}: ${w(FS[at] ?? 'fs2')}`} className="flex-1" onChange={setAt} />
        <span className="fs-a big" aria-hidden>A</span>
      </div>
      <p className="fs-sample" id="fs-sample" style={{ fontSize: `calc(13px * ${fontScaleOf(at)})` }}>{w('fontSample')}</p>
    </div>
  )
}

// the app: installed from here while the browser offers it, and whether the sidebar shows Install app (install.tsx)
function InstallRow() {
  const { offered, inSidebar, install, showInSidebar } = useInstall()
  if (!offered) return null
  return (
    <div className="setting-row" id="install-row">
      <span className="setting-name">{w('app')}</span>
      <Button type="button" size="sm" variant="outline" id="settings-install" onClick={() => void install()}><Download />{w('installApp')}</Button>
      <span className="grow" />
      <Check name="installSide" checked={inSidebar} onChange={(v) => showInSidebar(v)}>{w('installSide')}</Check>
    </div>
  )
}

function Shortcuts() {
  const [missing, setMissing] = useState(false)
  useEffect(() => {
    if (!ext.can('shortcuts')) return
    void ext.ask<Record<string, string>>('getShortcuts').then((s) => setMissing(!s['open-dashboard'])).catch(() => {})
  }, [])
  const k = (keys: string, what: string) => <><kbd>{keys}</kbd> {what}</>
  return (
    <fieldset>
      <legend>{w('shortcuts')}</legend>
      <p className="muted small keys-line">
        {k('Ctrl+F', w('kSearch'))} · {k('Alt+Shift+C', w('kPopup'))} · {k('Alt+Shift+S', w('kSaveTab'))} · {k('Alt+Shift+A', w('kSaveWindow'))} · {k('Ctrl+Shift+X', w('kDashboard'))} · {w('kChange')}{' '}
        <a href={SHORTCUTS_PAGE} id="shortcuts-link" onClick={(e) => { e.preventDefault(); openShortcuts() }}><code>{SHORTCUTS_PAGE}</code></a>
      </p>
      {missing && <p className="shortcut-missing" id="shortcut-missing"><span>{w('missing')}</span>
        <Button type="button" size="sm" variant="outline" id="shortcut-set" onClick={openShortcuts}>{w('setShortcut')}</Button></p>}
    </fieldset>
  )
}

function Data() {
  const dataInput = useRef<HTMLInputElement>(null), settingsInput = useRef<HTMLInputElement>(null)
  const failed = (e: unknown) => toast(w('importFailed', { error: e instanceof Error ? e.message : String(e) }))
  // (the person's files on their server, dbcat's: there, each export and import has it beside this computer (data/drive.ts))
  const drive = useDrive()
  useEffect(() => { void lookForDrive() }, [])
  const save = async (name: string, payload: unknown, title: string) => {
    try {
      const saved = await saveToDrive(name, payload, title)
      if (saved) toast(w('saved', { name: saved }))
    } catch (e) { toast(w('saveFailed', { error: e instanceof Error ? e.message : String(e) })) }
  }
  const fromDrive = async (title: string, then: (file: Blob, name: string) => Promise<void>) => {
    try {
      const got = await readFromDrive(title, w('importOk'))
      if (!got) return
      if (!got.blob) throw new Error(w('locked'))
      await then(got.blob, got.name)
    } catch (e) { failed(e) }
  }
  const exportData = async (to: 'here' | 'drive') => {
    const picked = await pickNodes({ title: w('exportTitle'), ok: w('exportOk'), workspaces: store.current().workspaces.filter((x) => !x.stub) })
    if (!picked) return
    if (to === 'drive') await save(dataFileName(picked), dataFile(picked), w('toDrive'))
    else download(dataFileName(picked), dataFile(picked))
  }
  const importData = async (file: Blob, name: string) => {
    try {
      const list = workspacesIn(await readJson(file))
      const picked = await pickNodes({ title: w('importTitle', { file: name }), ok: w('importOk'), workspaces: list })
      if (!picked?.length) return
      // (Settings closes first, so the new workspaces are seen arriving; one Undo takes them away)
      closePanel()
      const { ids, entry } = await importWorkspaces(picked)
      if (ids[0]) setUi({ workspace: ids[0] })
      undoToast(ids.length === 1 ? w('imported1') : w('imported', { n: ids.length }), entry)
    } catch (e) { failed(e) }
  }
  const importSettings = async (file: Blob) => {
    try {
      const patch = settingsIn(await readJson(file))
      if (patch.language) setLang(resolveLang(patch.language))
      await applySettings(patch)
      toast(w('settingsImported'))
    } catch (e) { failed(e) }
  }
  const reset = async () => {
    if (!(await confirmDialog({ title: w('resetTitle'), text: w('resetText'), ok: w('resetOk'), danger: true }))) return
    setLang(resolveLang('auto'))
    await resetSettings()
    store.setLocal({ pinnedDashboard: true })
    void sendView(store.current())
    toast(w('settingsReset'))
  }
  const file = (ref: React.RefObject<HTMLInputElement | null>, id: string, then: (f: File) => void) => (
    <input ref={ref} id={id} type="file" accept=".json,application/json" hidden onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) then(f) }} />
  )
  return (
    <fieldset>
      <legend>{w('data')}</legend>
      <div className="data-row">
        <Button type="button" variant="outline" id="btn-export" onClick={() => void exportData('here')}><Download />{w('export')}</Button>
        <Button type="button" variant="outline" id="btn-import" onClick={() => dataInput.current?.click()}><Upload />{w('import')}</Button>
        {file(dataInput, 'import-file', (f) => void importData(f, f.name))}
      </div>
      {drive && <div className="data-row">
        <Button type="button" variant="outline" id="btn-export-drive" onClick={() => void exportData('drive')}><HardDriveDownload />{w('toDrive')}</Button>
        <Button type="button" variant="outline" id="btn-import-drive" onClick={() => void fromDrive(w('fromDrive'), importData)}><HardDriveUpload />{w('fromDrive')}</Button>
      </div>}
      <div className="data-row">
        <Button type="button" variant="outline" id="btn-export-settings" onClick={() => download(settingsFileName(), settingsFile(store.current().look))}><Download />{w('exportSettings')}</Button>
        <Button type="button" variant="outline" id="btn-import-settings" onClick={() => settingsInput.current?.click()}><Upload />{w('importSettings')}</Button>
        {file(settingsInput, 'import-settings-file', (f) => void importSettings(f))}
      </div>
      {drive && <div className="data-row">
        <Button type="button" variant="outline" id="btn-export-settings-drive" onClick={() => void save(settingsFileName(), settingsFile(store.current().look), w('settingsToDrive'))}><HardDriveDownload />{w('btnSettingsToDrive')}</Button>
        <Button type="button" variant="outline" id="btn-import-settings-drive" onClick={() => void fromDrive(w('settingsFromDrive'), importSettings)}><HardDriveUpload />{w('btnSettingsFromDrive')}</Button>
      </div>}
      <MissedRow />
      <KeptData />
      <SavedOnServer />
      <div className="data-row one">
        <Button type="button" variant="outline" id="btn-reset-settings" onClick={() => void reset()}><RotateCcw />{w('reset')}</Button>
      </div>
      <p className="muted small">{w('dataNote')}</p>
    </fieldset>
  )
}

/** The language setting as the pickers show it: the browser's ('auto'), or one of the two */
export const languageOf = (look: Look) => look.language === 'en' || look.language === 'ko' ? look.language : look.language === 'auto' || !look.language ? 'auto' : 'en'

export function SettingsDialog({ open, onClose }: PanelProps) {
  const doc = useDoc()
  useLang()
  const look = doc.look
  const [pinned, setPinned] = useState(() => store.local().pinnedDashboard)
  useEffect(() => { if (open) setPinned(store.local().pinnedDashboard) }, [open])
  const groups = allGroups(doc)
  const NONE = '-'
  const defaultId = look.defaultGroupId && locate(doc, look.defaultGroupId) ? look.defaultGroupId : NONE
  const language = languageOf(look)
  return (
    <>
      <Dialog open={open} onOpenChange={(v) => { if (!v) onClose() }}>
        <ScrollingDialogContent id="settings" className="tc-dialog sm:max-w-[480px]" showCloseButton={false} aria-describedby={undefined}>
          <DialogHeader><DialogTitle className="logo-title"><Logo className="title-logo" />{w('title')}</DialogTitle></DialogHeader>
          <div className="settings-body">
            <fieldset>
              <legend>{w('general')}</legend>
              <Field label={w('language')} id="language-field">
                <Select label={w('language')} value={language} className="field-select" onChange={setLanguage}
                  options={[{ value: 'auto', label: w('langAuto') }, { value: 'en', label: 'English' }, { value: 'ko', label: '한국어' }]} />
              </Field>
              <InstallRow />
            </fieldset>
            <fieldset>
              <legend>{w('appearance')}</legend>
              <div className="setting-row">
                <span className="setting-name">{w('theme')}</span>
                <Segmented label={w('theme')} value={look.theme} onChange={setTheme} className="theme-opts"
                  options={[{ value: 'auto', label: w('themeAuto'), icon: Monitor }, { value: 'light', label: w('themeLight'), icon: Sun }, { value: 'dark', label: w('themeDark'), icon: Moon }]} />
              </div>
              <div className="setting-row">
                <span className="setting-name">{w('motion')}</span>
                <Segmented label={w('motion')} value={look.motion === 'system' ? 'system' : 'on'} onChange={(v: 'on' | 'system') => void set('motion', v)} className="motion-opts"
                  options={[{ value: 'on', label: w('motionOn'), icon: Sparkles }, { value: 'system', label: w('motionSystem'), icon: Monitor }]} />
              </div>
              <TextSize step={Number.isInteger(look.fontScale) ? Math.max(0, Math.min(4, look.fontScale)) : 2} />
              <Field label={w('columns')}>
                <NumberInput id="columns" label={w('columns')} value={look.columns} min={1} max={MAX_COLUMNS} className="w-full"
                  onChange={(v) => { if (Number.isInteger(v)) void set('columns', Math.min(MAX_COLUMNS, Math.max(1, v))) }} />
              </Field>
            </fieldset>
            {ext.can('view') && (
              <fieldset id="saving-fields">
                <legend>{w('saving')}</legend>
                <Field label={w('defaultGroup')} id="default-group-field">
                  <Select label={w('defaultGroup')} value={defaultId} className="field-select default-group-select"
                    onChange={(v) => void setDefaultGroup(v === NONE ? null : v)}
                    options={[{ value: NONE, label: w('defaultGroupNone') }, ...groups.map(({ ws, cat, group }) => ({
                      // (as 1.x's: under "Workspace › Category", set in; its symbol as the board draws it, or the room for one)
                      value: group.id, label: group.name, group: `${ws.name} › ${cat.name}`, depth: 1,
                      icon: group.symbol ? <Sym symbol={group.symbol} className="menu-sym" /> : '',
                    }))]} />
                </Field>
                <Check name="closeOnSave" checked={look.closeOnSave} onChange={(v) => void set('closeOnSave', v)}>{w('closeOnSave')}</Check>
              </fieldset>
            )}
            {(ext.can('view') || ext.can('tabGroups')) && (
              <fieldset>
                <legend>{w('tabs')}</legend>
                {ext.can('view') && <Check name="pinnedDashboard" checked={pinned} onChange={(v) => { store.setLocal({ pinnedDashboard: v }); setPinned(v); void sendView(store.current()) }}>{w('pinned')}</Check>}
                {ext.can('tabGroups') && <Check name="groupTabs" checked={look.groupTabs !== false} onChange={(v) => void set('groupTabs', v)}>{w('groupTabs')}</Check>}
              </fieldset>
            )}
            <Data />
            {ext.can('shortcuts') && <Shortcuts key={String(open)} />}
          </div>
          <DialogFooter>
            <Button type="button" id="settings-done" onClick={onClose}>{w('done')}</Button>
          </DialogFooter>
        </ScrollingDialogContent>
      </Dialog>
      <PickerHost />
    </>
  )
}
