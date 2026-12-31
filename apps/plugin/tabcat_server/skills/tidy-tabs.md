---
name: tidy-tabs
title: {en: Tidy tabs, ko: 탭정리}
about: {en: Sort open tabs by topic into groups on the board, ko: 열린 탭을 주제별로 나눠 보드에 그룹으로 정리}
apps: [tabcat]
needs: none
---
Tidy the person's open tabs by topic.

1. Read every open tab with tabcat_list_tabs (all pages of it).
2. Sort them into a few clear topics (aim for 3 to 8), each named in a few words in the person's language. Leave out tabs that fit no topic.
3. Save each topic as a new group on the board with tabcat_save_tabs (new_group), with the tabs' addresses and titles. First check with tabcat_search and tabcat_groups that a tab isn't saved already, and save only the ones that aren't.
4. In the browser where tabcat is open, move each topic's open tabs next to each other with tabcat_move_open_tabs. Don't close any tab.
5. Say in a short list which groups were made and how many tabs each has.

The person's wishes, if any (follow them over the steps above): {input}
