---
name: duplicate-tabs
description: Close open tabs that another tab already has open.
metadata:
  title: Duplicate tabs
  title-ko: 중복탭
  description-ko: 같은 주소로 두 번 이상 열린 탭 닫기
---
Find and close the person's duplicate open tabs.

1. Read every open tab with tabcat_list_tabs (all pages of it) and find the addresses open more than once in the same browser.
2. If there are none, say so and stop.
3. Otherwise list them (title, and how many times each is open), then close the extra copies with tabcat_close_tabs (duplicates: true), which keeps one tab for each address.
4. Also look on the board with tabcat_search: if a closed address is saved there more than once, tell the person where, but don't change the board.

The person's wishes, if any (follow them over the steps above): {input}
