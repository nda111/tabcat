// A node's symbol: an emoji as text, a letter or digit as a small badge, the logo in tabcat's colour
import { cn } from 'cn'
import { FAMILY_NAMES, isLetterSymbol, isLogoSymbol, logoOf, type FamilyLogo } from '../data/model'

/** tabcat's logo, or another CSW Studio app's (`app`), in that app's colour */
export function Logo({ className, app }: { className?: string; app?: FamilyLogo }) {
  return <span aria-hidden className={cn('logo inline-block', className)} data-logo={app && app !== 'tabcat' ? app : undefined} />
}

export function Sym({ symbol, className, letterClass }: { symbol: string; className?: string; letterClass?: string }) {
  if (!symbol) return null
  if (isLogoSymbol(symbol)) return <span className={cn('sym sym-logo', className)} role="img" aria-label={FAMILY_NAMES[logoOf(symbol)]}><Logo app={logoOf(symbol)} /></span>
  if (/^data:image\//.test(symbol)) return <span className={cn('sym sym-pic', className)}><img src={symbol} alt="" /></span>
  if (isLetterSymbol(symbol)) return <span className={cn('sym sym-letter', className, letterClass)}><span className="sym-glyph">{symbol}</span></span>
  return <span className={cn('sym', className)}>{symbol}</span>
}
