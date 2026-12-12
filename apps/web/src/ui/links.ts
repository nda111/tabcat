import type { Item, Link } from '../data/model'
/** Every link in these, folders' too, in order */
export const allLinks = (items: Item[]): Link[] => items.flatMap((n) => (n.type === 'link' ? [n] : allLinks(n.items)))
