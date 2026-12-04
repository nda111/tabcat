// Emoji search backed by emoji-picker-element's database (emojibase data, cached in IndexedDB),
// loaded from the CDN on first use.

const DB_URL = 'https://cdn.jsdelivr.net/npm/emoji-picker-element@1.29.1/database.js';
const DATA = (locale, set = 'cldr') => `https://cdn.jsdelivr.net/npm/emoji-picker-element-data@1.8.0/${locale}/${set}/data.json`;
// the dashboard's languages -> the emoji data's (names and keywords in that language: searched beside English)
const LOCALES = { ko: 'ko', ja: 'ja', 'zh-CN': 'zh', es: 'es', de: 'de', fr: 'fr', 'pt-BR': 'pt' };
const loading = new Map();

function db(locale = 'en') {
  if (!loading.has(locale)) {
    loading.set(locale, import(DB_URL)
      .then(({ default: Database }) => new Database({ locale, dataSource: locale === 'en' ? DATA('en', 'emojibase') : DATA(locale) }))
      .catch((err) => { loading.delete(locale); throw err; }));
  }
  return loading.get(locale);
}

const pick = (e) => ({ unicode: e.unicode, name: e.annotation || e.name || '' });

// "flag", "국기"...: every flag (the flags' group), as no one word finds them all
const FLAGS = /^(flags?|국기|깃발|旗|国旗|旗帜|banderas?|flaggen?|drapeaux?|bandeiras?)$/i;
const FLAG_GROUP = 9;

// Countries as people call them, where the emoji data names them otherwise ("한국": 대한민국, "미국": 미합중국…):
// typed in full or begun (two letters on), the flag comes first
const ALIASES = {
  '🇰🇷': ['한국', '남한', '코리아', 'korea', 'south korea', '韓国', '韩国', 'corea', 'corée', 'coreia', 'südkorea'],
  '🇰🇵': ['북한', 'north korea', '北朝鮮', '朝鲜'],
  '🇺🇸': ['미국', 'usa', 'america', 'united states', 'アメリカ', '美国', 'eeuu', 'estados unidos', 'amérique', 'amerika'],
  '🇬🇧': ['영국', 'uk', 'britain', 'england', 'イギリス', '英国', 'reino unido', 'royaume-uni', 'großbritannien'],
  '🇯🇵': ['일본', 'japan', '日本'],
  '🇨🇳': ['중국', 'china', '中国'],
  '🇹🇼': ['대만', 'taiwan', '台湾'],
  '🇩🇪': ['독일', 'germany', 'deutschland', 'ドイツ', '德国'],
  '🇫🇷': ['프랑스', 'france', 'フランス', '法国'],
};
const aliased = (query) => {
  const q = query.trim().toLowerCase();
  if ([...q].length < 2) return [];
  return Object.entries(ALIASES).filter(([, names]) => names.some((n) => n.startsWith(q))).map(([unicode]) => unicode);
};

// In English and the dashboard's language (`lang`), what's found in its own language first
export async function searchEmoji(query, limit = 80, lang = 'en') {
  if (FLAGS.test(query.trim())) return (await (await db()).getEmojiByGroup(FLAG_GROUP)).filter((e) => e.unicode).map(pick);
  // (and the language the query's letters are in, whatever the dashboard's: 한글 Korean, かな Japanese, 漢字 both
  // Chinese and Japanese)
  const locales = new Set([LOCALES[lang]]);
  if (/\p{Script=Hangul}/u.test(query)) locales.add('ko');
  if (/[\p{Script=Hiragana}\p{Script=Katakana}]/u.test(query)) locales.add('ja');
  if (/\p{Script=Han}/u.test(query)) { locales.add('zh'); locales.add('ja'); }
  locales.delete(undefined);
  const lists = await Promise.all([
    ...[...locales].map((l) => db(l).then((d) => d.getEmojiBySearchQuery(query)).catch(() => [])),
    db().then((d) => d.getEmojiBySearchQuery(query)),
  ]);
  const flags = await Promise.all(aliased(query).map((u) => db().then((d) => d.getEmojiByUnicodeOrName(u)).catch(() => null)));
  const seen = new Set();
  const found = [...flags.filter(Boolean), ...lists.flat()].filter((e) => e.unicode && !seen.has(e.unicode) && seen.add(e.unicode));
  return found.filter((e) => e.unicode).slice(0, limit).map(pick);
}

// The emoji of one of emojibase's groups (0 smileys … 9 flags), up to `version` (newer ones many systems can't draw yet)
export async function emojiGroup(group, version = 15) {
  return (await (await db()).getEmojiByGroup(group)).filter((e) => e.unicode && !(e.version > version)).map(pick);
}

export async function favoriteEmoji(limit) {
  return (await (await db()).getTopFavoriteEmoji(limit)).filter((e) => e.unicode).map(pick);
}

export async function recordEmoji(unicode) {
  try { await (await db()).incrementFavoriteEmojiCount(unicode); } catch { /* best effort */ }
}
