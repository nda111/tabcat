import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { setApp } from '@corecat/ui/lib/app'
import './allow.css'
import { Allow } from './Allow'

setApp('tabcat')
createRoot(document.getElementById('root')!).render(<StrictMode><Allow /></StrictMode>)
