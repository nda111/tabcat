// An address dragged in from elsewhere (another window's tab strip, a page's link) and dropped on the board: a link there (on a card,
// or a folder or list in it: there; on empty board space: a new group in that column)
import type { DragEvent } from 'react'
import { insertNode, makeLink, type Category } from '../data/model'
import { columnOf, newGroupWith } from '../data/moves'
import { change, current } from '../data/store'
import { siteName } from './text'

export function dropUrls(e: DragEvent, cat: Category) {
  const text = e.dataTransfer.getData('text/uri-list') || e.dataTransfer.getData('text/plain') || ''
  const url = text.split(/\r?\n/).map((s) => s.trim()).find((s) => s && !s.startsWith('#'))
  if (!url || !/^[a-z][a-z0-9+.-]*:/i.test(url)) return
  e.preventDefault()
  const link = () => makeLink({ url, name: siteName(url) || url })
  const at = e.target as HTMLElement
  const into = at.closest<HTMLElement>('.folder')?.dataset.id ?? at.closest<HTMLElement>('.tc-group')?.dataset.id
  if (into) return void change((d) => insertNode(d, into, link()) || false, { by: 'user', label: 'add-link' })
  const col = at.closest<HTMLElement>('.col')
  const last = col ? [...col.querySelectorAll<HTMLElement>(':scope > .tc-group')].at(-1) : null
  const g = last ? cat.groups.find((x) => x.id === last.dataset.id) : null
  void newGroupWith(cat.id, g ? columnOf(current(), cat, g) : +(col?.dataset.col ?? 0), { afterId: g?.id ?? null }, [], false, 'add-link', (d, id) => { insertNode(d, id, link()) })
}
