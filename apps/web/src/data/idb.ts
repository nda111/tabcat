// What the dashboard keeps in this browser: one IndexedDB database, a store of values by key
const DB = 'tabcat', STORE = 'kv'
let opened: Promise<IDBDatabase> | null = null
function db() {
  opened ??= new Promise((ok, no) => {
    const r = indexedDB.open(DB, 1)
    r.onupgradeneeded = () => r.result.createObjectStore(STORE)
    r.onsuccess = () => ok(r.result)
    r.onerror = () => no(r.error)
  })
  return opened
}
function run<T>(mode: IDBTransactionMode, fn: (s: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  return db().then((d) => new Promise<T>((ok, no) => {
    const tx = d.transaction(STORE, mode)
    const r = fn(tx.objectStore(STORE))
    tx.oncomplete = () => ok(r.result)
    tx.onerror = () => no(tx.error)
  }))
}
export const get = <T>(key: string) => run<T | undefined>('readonly', (s) => s.get(key) as IDBRequest<T | undefined>)
export const set = (key: string, value: unknown) => run('readwrite', (s) => s.put(value, key)).then(() => {})
/** `key`'s value changed in one go: no other dashboard's change comes between the reading and the writing */
export const update = <T>(key: string, fn: (was: T | undefined) => T) => db().then((d) => new Promise<void>((ok, no) => {
  const tx = d.transaction(STORE, 'readwrite'), s = tx.objectStore(STORE), r = s.get(key) as IDBRequest<T | undefined>
  r.onsuccess = () => { s.put(fn(r.result), key) }
  tx.oncomplete = () => ok()
  tx.onerror = tx.onabort = () => no(tx.error)
}))
export const del = (key: string) => run('readwrite', (s) => s.delete(key)).then(() => {})
export const keys = () => run<IDBValidKey[]>('readonly', (s) => s.getAllKeys()).then((k) => k.map(String))
