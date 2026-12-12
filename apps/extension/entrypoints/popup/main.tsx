import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { setApp } from '@corecat/ui/lib/app'
import './popup.css'
import { Popup } from './Popup'

setApp('tabcat')
createRoot(document.getElementById('root')!).render(<StrictMode><Popup /></StrictMode>)
