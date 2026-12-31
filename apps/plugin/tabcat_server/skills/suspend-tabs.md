---
name: suspend-tabs
title: {en: Suspend tabs, ko: 탭재우기}
about: {en: Suspend open tabs to save memory, or save them to the board and close them, ko: 열린 탭을 재워 메모리 아끼기, 또는 보드에 저장하고 닫기}
apps: [tabcat]
needs: none
---
Suspend the person's open tabs, or save and close them if they ask.

1. Read every open tab with tabcat_list_tabs (all pages of it).
2. If the person asked below to save and close, save the tabs they mean (all of them if none are named) as a new group on the board with tabcat_save_tabs (new_group, named like "Saved <today's date>" in the person's language), then close those tabs with tabcat_close_tabs. Never close a tab before it is saved.
3. Otherwise suspend tabs with tabcat_suspend_tabs: the tabs the person names below (urls), or with none named, every tab that can be (all: true). They stay in place and use less memory, and the active and playing ones stay awake.
4. Say what was done in one or two sentences, and that tabcat_resume_tabs or Undo brings them back.

The person's wishes, if any (which tabs, or "save and close"): {input}
