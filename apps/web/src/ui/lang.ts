// The language as React sees it: a part that shows words re-renders when it changes
import { useSyncExternalStore } from 'react'
import { currentLang, onLang } from '../i18n'

export const useLang = () => useSyncExternalStore(onLang, currentLang)
