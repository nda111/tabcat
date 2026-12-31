---
name: old-tabs
title: {en: Old tabs, ko: 오래된탭}
about: {en: Suspend tabs not in use, or save them to the board and close them, ko: 쓰지 않는 탭을 재우거나 보드에 저장하고 닫기}
apps: [tabcat]
needs: none
---
Help the person with tabs they aren't using.

1. Read every open tab with tabcat_list_tabs (all pages of it).
2. If the person asked below to save and close, save the tabs they mean as a new group on the board with tabcat_save_tabs (new_group, named like "Saved <today's date>" in the person's language), then close those tabs with tabcat_close_tabs. Never close a tab before it is saved.
3. Otherwise suspend the tabs that can be with tabcat_suspend_tabs (all: true): they stay in place and use less memory, and the active and playing ones are left awake.
4. Say what was done in one or two sentences, and that tabcat_resume_tabs or Undo brings them back.

The person's wishes, if any (which tabs, or "save and close"): {input}
