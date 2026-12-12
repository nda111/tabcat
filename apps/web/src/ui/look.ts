// The look's settings put on the page (the theme is App.tsx's): the text size. As 1.x: five steps, each text's own size times the
// step's scale (--fs, for sizes given in px: `calc(13px * var(--fs, 1))`), and the root's font size with it (what corecat sizes in rem)
import type { Doc } from '../data/model'

export const FONT_SCALES = [0.85, 0.92, 1, 1.1, 1.2]
export const fontScaleOf = (step: unknown) => FONT_SCALES[Number.isInteger(step) ? Math.max(0, Math.min(4, step as number)) : 2]!

let shown = 0
export function applyLook(doc: Doc) {
  const scale = fontScaleOf(doc.look.fontScale)
  if (scale === shown) return
  shown = scale
  const root = document.documentElement
  root.style.setProperty('--fs', String(scale))
  if (scale === 1) root.style.removeProperty('font-size')
  else root.style.fontSize = `${16 * scale}px`
}
