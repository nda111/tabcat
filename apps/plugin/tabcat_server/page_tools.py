"""tabcat's tools answered by an open dashboard (corecat 1.13's app.page_tool; the dashboard's ui/pageTools.ts): opening and closing tabs
in the browser it's open in, through the extension, as the open tabs panel does. Each is one step: undoing it closes what was opened,
or opens again what was closed, where it was (the dashboard asked again: core.on_page(..., 'undo')). With no dashboard open, or one in a
browser without the extension, the tool says so."""
from .plugin import app

TOUCH_TABS = {'en': 'the tabs open in the browser where tabcat is open (each change can be undone at once)',
              'ko': 'tabcat이 열린 브라우저의 탭 (바꾼 것은 한 번에 되돌릴 수 있음)'}

app.page_tool('open_tabs', "Open tabs in the browser where tabcat's dashboard is open: addresses, and saved tabs, groups or folders by their ids (a group or folder as a tab group of its own when the settings say so).",
              params={'urls': {'type': 'array', 'items': {'type': 'string'}, 'description': 'Addresses to open'},
                      'ids': {'type': 'array', 'items': {'type': 'string'}, 'description': 'Saved tabs, groups or folders to open, by their ids'},
                      'new_window': {'type': 'boolean', 'description': 'true: in a new window'}},
              optional=('urls', 'ids', 'new_window'), kind='change', step=True, touches=TOUCH_TABS, limit=60,
              label={'en': 'Open tabs', 'ko': '탭 열기'})

app.page_tool('close_tabs', "Close tabs in the browser where tabcat's dashboard is open: those open at these addresses (as tabcat_list_tabs gives them), or every duplicate (each address's active tab kept).",
              params={'urls': {'type': 'array', 'items': {'type': 'string'}, 'description': 'The addresses of the tabs to close (every tab open at one)'},
                      'duplicates': {'type': 'boolean', 'description': 'true: close the tabs whose address another tab has'}},
              optional=('urls', 'duplicates'), kind='change', step=True, touches=TOUCH_TABS, limit=60,
              label={'en': 'Close tabs', 'ko': '탭 닫기'})

URLS = {'type': 'array', 'items': {'type': 'string'}, 'description': 'The addresses of the tabs (every tab open at one), as tabcat_list_tabs gives them'}

app.page_tool('focus_tab', "Go to a tab in the browser where tabcat's dashboard is open: the first tab open at this address, its window brought forward.",
              params={'url': {'type': 'string', 'description': "The tab's address"}}, kind='change', touches=TOUCH_TABS, limit=30,
              label={'en': 'Go to a tab', 'ko': '탭으로 가기'})

app.page_tool('move_open_tabs', "Move tabs open in the browser where tabcat's dashboard is open: before another tab (in its window), or together into a new window.",
              params={'urls': URLS, 'before': {'type': 'string', 'description': "The address of the tab to put them before (its window's)"},
                      'new_window': {'type': 'boolean', 'description': 'true: into a new window'}},
              optional=('before', 'new_window'), kind='change', step=True, touches=TOUCH_TABS, limit=60,
              label={'en': 'Move open tabs', 'ko': '열린 탭 옮기기'})

app.page_tool('suspend_tabs', "Suspend tabs in the browser where tabcat's dashboard is open (unloaded, to save memory; they stay in place): these, or every one that can be (all).",
              params={'urls': URLS, 'all': {'type': 'boolean', 'description': 'true: every tab that can be (not the active or playing ones)'}},
              optional=('urls', 'all'), kind='change', step=True, touches=TOUCH_TABS, limit=60,
              label={'en': 'Suspend tabs', 'ko': '탭 재우기'})

app.page_tool('resume_tabs', "Resume suspended tabs in the browser where tabcat's dashboard is open (loaded again, without going to them).",
              params={'urls': URLS}, kind='change', step=True, touches=TOUCH_TABS, limit=60,
              label={'en': 'Resume tabs', 'ko': '탭 깨우기'})

app.page_tool('close_window', "Close a whole window in the browser where tabcat's dashboard is open, the one with a tab at this address (not the dashboard's own window).",
              params={'url': {'type': 'string', 'description': 'The address of a tab in that window'}}, kind='change', step=True, touches=TOUCH_TABS, limit=60,
              label={'en': 'Close a window', 'ko': '창 닫기'})


def tabs_redo(user, changes, direction):
    """A page tool's step undone or done again by an open dashboard: {done, skipped}"""
    try:
        got = app.core.on_page(user, 'tabcat', 'undo', {'changes': changes, 'direction': direction}, seconds=30)
    except app.core.PageError as e:
        return 0, [{'id': 'tabs', 'why': e.message}]
    return int(got.get('done') or 0), [s for s in got.get('skipped') or [] if isinstance(s, dict)]
