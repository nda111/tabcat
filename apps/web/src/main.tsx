import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { setApp } from '@corecat/ui/lib/app'
import './app.css'
import { App } from './App'

setApp('tabcat')
if (matchMedia('(pointer: coarse)').matches) document.documentElement.dataset.touch = ''

// Two quick taps on a phone make a dblclick, which edits (a category's tab, a workspace, a group, a link): switching categories by
// tapping opened the editor. On touch, editing is the press-and-hold menu's; a dblclick made by a finger stops here, before the
// dashboard hears it.
let finger = false
addEventListener('pointerdown', (e) => { finger = e.pointerType === 'touch' }, true)
addEventListener('dblclick', (e) => { if (finger) e.stopPropagation() }, true)
createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>)
