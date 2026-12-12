// The doc as React sees it: the store's, kept up to date
import { useSyncExternalStore } from 'react'
import * as store from '../data/store'

// (a change made at once, a drop's, drawn before it's kept: store.changeNow)
export const useDoc = () => useSyncExternalStore((fn) => {
  const stop = store.listen(fn), stopShown = store.listenShown(fn)
  return () => { stop(); stopShown() }
}, store.shown)
