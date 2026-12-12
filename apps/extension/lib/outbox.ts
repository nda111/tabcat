// What's saved from the popup, the menu or a shortcut, for the dashboard (the data's) to put on the board: kept here until the dashboard
// says it has it (then gone), whether it's open now or the next time it opens. Nothing's lost on the way.
export type SavedTab = { url: string; title: string; icon: string }
export type Sent =
  | { id: string; at: number; kind: 'save'; to: string | null; newGroup?: boolean; tabs: SavedTab[] }  // to: a group or folder (newGroup: a new group in its category); null, the dashboard's default
  | { id: string; at: number; kind: 'undo'; of: string }                                               // one already taken: undo it
const KEY = 'tabcat:outbox'
let chain: Promise<unknown> = Promise.resolve()

const uid = () => crypto.randomUUID()
export async function list(): Promise<Sent[]> {
  return ((await chrome.storage.local.get(KEY))[KEY] as Sent[] | undefined) ?? []
}
function change<T>(fn: (items: Sent[]) => T | Promise<T>): Promise<T> {
  const run = chain.then(async () => {
    const items = await list()
    const out = await fn(items)
    await chrome.storage.local.set({ [KEY]: items })
    return out
  })
  chain = run.catch(() => {})
  return run
}

export const add = (item: Omit<Extract<Sent, { kind: 'save' }>, 'id' | 'at' | 'kind'>) =>
  change((items) => { const it: Sent = { id: uid(), at: Date.now(), kind: 'save', ...item }; items.push(it); return it })
/** Undone before the dashboard took it: just taken out (true); taken already: an undo for it sent (false) */
export const undo = (of: string) => change((items) => {
  const i = items.findIndex((x) => x.id === of)
  if (i >= 0) { items.splice(i, 1); return true }
  items.push({ id: uid(), at: Date.now(), kind: 'undo', of })
  return false
})
/** The dashboard has these: out */
export const taken = (ids: string[]) => change((items) => { const gone = new Set(ids); items.splice(0, items.length, ...items.filter((x) => !gone.has(x.id))) })
