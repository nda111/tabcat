// What the CSW Studio family's apps (pdfcat, bibcat, …) can ask this extension, without it being updated for each of them
// (the same protocol as pdfcat's extension: see its apps/extension/family.ts): pages at *.ghyeok.com send messages straight
// to it (the manifest's externally_connectable); pages at an address the user has linked, through bridge.js (see
// linked.js); a page anywhere else can only read hello.json, to know it's there. What's handed between the apps goes
// between their pages; this does only what a page can't.
export const PROTOCOL = 1;
// What it does, besides saying hello (asked: see background.js). Unknown ones are answered { ok: false, reason: 'unknown' }.
export const CAPS = ['hello'];
export const isFamily = (origin = '') => /^https:\/\/([a-z0-9-]+\.)*ghyeok\.com$/.test(origin);
// What any page may read (hello.json holds the same: nothing of the user's, no settings or addresses)
export const hello = (version) => ({ app: 'tabcat', version, protocol: PROTOCOL, caps: [...CAPS] });
