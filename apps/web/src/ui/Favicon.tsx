// A link's icon: its own (kept from its tab), else the site's (/favicon.ico), else a globe in tabcat's colour
import { useState } from 'react'

const siteIcon = (url: string) => { try { const u = new URL(url); return /^https?:$/.test(u.protocol) ? `${u.origin}/favicon.ico` : null } catch { return null } }
/** The picture a row's tooltip shows before its label (corecat Tooltips' data-tip-icon): the icon the row shows first */
export const tipIcon = (url: string, icon?: string) => icon || siteIcon(url) || undefined

export function Favicon({ url, icon }: { url: string; icon?: string }) {
  const tries = [...new Set([icon, siteIcon(url)].filter((x): x is string => !!x))]
  const [at, setAt] = useState(0)
  if (at >= tries.length) return <span aria-hidden className="fav fav-blank" />
  return <img className="fav" alt="" loading="lazy" draggable={false} src={tries[at]} onError={() => setAt(at + 1)} />
}
