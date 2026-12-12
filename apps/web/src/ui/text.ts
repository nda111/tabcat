// Small things about text (1.x's tree.js): symbols, addresses, a site's name
import { isLetterSymbol, isLogoSymbol } from '../data/model'

const segmenter = typeof Intl !== 'undefined' && Intl.Segmenter ? new Intl.Segmenter() : null
let RGI: RegExp | null = null
try { RGI = new RegExp('^\\p{RGI_Emoji}$', 'v') } catch { /* no /v */ }
export function isSingleEmoji(s: string) {
  if (!s) return true
  if (RGI?.test(s)) return true
  const n = segmenter ? [...segmenter.segment(s)].length : [...s].length
  return n === 1 && /\p{Extended_Pictographic}|\p{Regional_Indicator}|⃣/u.test(s)
}
/** A picture as a symbol (an image of the user's, as a data: address) */
export const isPicSymbol = (s: string) => /^data:image\//.test(s)
/** Optional: one emoji, one capital letter or digit, the logo, or a picture */
export const isValidSymbol = (s: string) => !s || isLetterSymbol(s) || isLogoSymbol(s) || isSingleEmoji(s) || isPicSymbol(s)

export function normalizeUrl(u: string) {
  const v = (u || '').trim()
  if (!v) return ''
  return /^[a-z][a-z0-9+.-]*:/i.test(v) ? v : `https://${v}`
}
// A site's name from its address: the main part of its domain, each word capitalised ("www.overleaf.com" -> "Overleaf")
const SECOND_LEVEL = /^(co|com|ac|go|or|ne|re|org|net|edu|gov|gv|mil|nic|sch|ltd|plc)$/
export function siteName(u: string) {
  let host: string
  try { host = new URL(normalizeUrl(u)).hostname } catch { return '' }
  if (!host || /^[\d.]+$|:/.test(host)) return ''
  const parts = host.split('.')
  if (parts.length < 2) return ''
  let i = parts.length - 2
  if (i > 0 && SECOND_LEVEL.test(parts[i]!) && parts[i + 1]!.length === 2) i--
  return parts[i]!.split(/[-_]+/).filter(Boolean).map((w) => w[0]!.toUpperCase() + w.slice(1)).join(' ')
}
