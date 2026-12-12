// Emoji to pick from, searched by name in English and, the dashboard in Korean, in Korean too (emojibase's data, bundled: loaded the
// first time the picker opens). As 1.x's (js/emoji.js): each of the groups on its own, the newest emoji left out (many systems can't
// draw them yet), and the ones picked most, kept in this browser, suggested first.
export type Emoji = { unicode: string; label: string; tags: string[]; ko?: string; group?: number }
let all: Promise<Emoji[]> | null = null
export function emojis(): Promise<Emoji[]> {
  all ??= Promise.all([import('emojibase-data/en/data.json'), import('emojibase-data/ko/compact.json')]).then(([en, ko]) => {
    const kos = new Map((ko.default as { hexcode: string; label: string }[]).map((e) => [e.hexcode, e.label]))
    return (en.default as { hexcode: string; label: string; tags?: string[]; emoji: string; group?: number; version?: number }[])
      // (no skin tone swatches on their own (group 2), no regional letters (no group), nothing newer than Emoji 15)
      .filter((e) => e.group != null && e.group !== 2 && !((e.version ?? 0) > 15))
      .map((e) => ({ unicode: e.emoji, label: e.label, tags: e.tags ?? [], ko: kos.get(e.hexcode), group: e.group }))
  })
  return all
}
const FLAGS = /^(flags?|국기|깃발)$/i
const FLAG_GROUP = 9
const ALIASES: Record<string, string[]> = {
  '🇰🇷': ['한국', '남한', '코리아', 'korea', 'south korea'], '🇰🇵': ['북한', 'north korea'], '🇺🇸': ['미국', 'usa', 'america', 'united states'],
  '🇬🇧': ['영국', 'uk', 'britain', 'england'], '🇯🇵': ['일본', 'japan'], '🇨🇳': ['중국', 'china'], '🇹🇼': ['대만', 'taiwan'],
  '🇩🇪': ['독일', 'germany', 'deutschland'], '🇫🇷': ['프랑스', 'france'],
}
export function search(list: Emoji[], q: string) {
  const s = q.trim().toLowerCase()
  if (!s) return list
  if (FLAGS.test(s)) return list.filter((e) => e.group === FLAG_GROUP)
  const first = Object.entries(ALIASES).filter(([, names]) => names.some((n) => [...s].length >= 2 && n.startsWith(s))).map(([u]) => u)
  // (each word typed begins a word of its name or one of its tags, as 1.x's search did; in Korean, anywhere in its name)
  const tokens = s.split(/\s+/)
  // (those named so first: the name itself, then its name's words, then its tags or Korean name)
  const rank = (e: Emoji) => {
    const label = e.label.toLowerCase(), words = label.split(/[\s“”"(),:.-]+/)
    if (label === s || e.ko === s) return 0
    if (tokens.every((x) => words.some((y) => y.startsWith(x)))) return 1
    if ((e.ko ?? '').includes(s) || tokens.every((x) => [...words, ...e.tags].some((y) => y.startsWith(x)))) return 2
    return 3
  }
  const ranked = list.map((e) => [rank(e), e] as const).filter(([r]) => r < 3)
  const hits = ranked.sort((a, b) => a[0] - b[0]).map(([, e]) => e)
  return [...list.filter((e) => first.includes(e.unicode)), ...hits.filter((e) => !first.includes(e.unicode))]
}
/** One of emojibase's groups: 0 smileys … 9 flags */
export const inGroup = (list: Emoji[], group: number) => list.filter((e) => e.group === group)

// The emoji picked, and how often (this browser's: as 1.x kept them, in the emoji data's own store)
const KEY = 'tabcat:pickedEmoji'
function picked(): Record<string, number> {
  try { return JSON.parse(localStorage.getItem(KEY) || '{}') as Record<string, number> } catch { return {} }
}
/** The ones picked most, most first */
export const favoriteEmoji = (limit: number) => Object.entries(picked()).sort((a, b) => b[1] - a[1]).slice(0, limit).map(([u]) => u)
export function recordEmoji(unicode: string) {
  const counts = picked()
  counts[unicode] = (counts[unicode] ?? 0) + 1
  try { localStorage.setItem(KEY, JSON.stringify(counts)) } catch { /* (storage full or off: not kept) */ }
}
