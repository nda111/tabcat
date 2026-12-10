// The family's apps at addresses of the user's own (a server of one's own, say), which can't be named in the manifest as
// *.ghyeok.com is (see family.js): each is linked by the user once (link.html, or the Linked addresses page). It's
// allowed then, and bridge.js is put in its pages, which hands on what they ask and the answers. The tabcat server
// connected to counts as linked: it was allowed when connecting. (As pdfcat's extension does: its linked.ts.)
import * as S from './store.js';

const LINKED = 'tabcat:linked', IGNORED = 'tabcat:ignored', BRIDGE = 'family-bridge';

// An address's origin, if it's one that may be linked: a web page's, and not *.ghyeok.com's (which needs no link)
export function originOf(address) {
  try {
    const { protocol, origin } = new URL(address);
    return /^https?:$/.test(protocol) && !/^https:\/\/([a-z0-9-]+\.)*ghyeok\.com$/.test(origin) ? origin : '';
  } catch { return ''; }
}
// (match patterns have no port: the bridge is in all of that host's pages, and what's asked is answered only for an
// origin linked)
const patternOf = (origin) => { const { protocol, hostname } = new URL(origin); return `${protocol}//${hostname}/*`; };
const serverOrigin = async () => originOf((await S.loadSettings()).server || '');

export const linkedIn = async () => (await chrome.storage.local.get(LINKED))[LINKED] || [];
export const ignoredIn = async () => (await chrome.storage.local.get(IGNORED))[IGNORED] || [];
// (answered: linked, or the server connected to)
export async function mayAsk(origin) {
  return !!origin && ((await linkedIn()).includes(origin) || origin === await serverOrigin());
}

export async function putBridges() {
  const origins = [...await linkedIn(), await serverOrigin()].filter(Boolean);
  await chrome.scripting.unregisterContentScripts({ ids: [BRIDGE] }).catch(() => {});
  if (origins.length) {
    await chrome.scripting.registerContentScripts([{ id: BRIDGE, js: ['bridge.js'], matches: [...new Set(origins.map(patternOf))], runAt: 'document_start', persistAcrossSessions: true }]);
  }
}
// (right after a click: only then does the browser ask)
export async function link(origin) {
  if (!origin || !(await chrome.permissions.request({ origins: [patternOf(origin)] }).catch(() => false))) return false;
  const all = [...new Set([...await linkedIn(), origin])];
  await chrome.storage.local.set({ [LINKED]: all, [IGNORED]: (await ignoredIn()).filter((o) => o !== origin) });
  await putBridges();
  return true;
}
export async function unlink(origin) {
  const all = (await linkedIn()).filter((o) => o !== origin);
  await chrome.storage.local.set({ [LINKED]: all });
  await putBridges();
  // (the site kept while another of its ports is linked, or it's the server's, connected to)
  const server = await serverOrigin();
  const used = all.some((o) => patternOf(o) === patternOf(origin)) || (server && new URL(server).hostname === new URL(origin).hostname);
  if (!used) await chrome.permissions.remove({ origins: [patternOf(origin)] }).catch(() => {});
}
export async function ignore(origin) {
  await chrome.storage.local.set({ [IGNORED]: [...new Set([...await ignoredIn(), origin])] });
}

// ---- finding them: each server of the family's apps says which of them are on its computer, at
// /.well-known/csw-studio.json (each writes itself into ~/.csw-studio/apps/ as it starts: see the server's family.py).
// Asked of the servers known already (those linked, and the tabcat server connected to), so one of them shows the
// rest on its computer.
export async function find() {
  const [linked, ignored, server] = await Promise.all([linkedIn(), ignoredIn(), serverOrigin()]);
  const known = new Set([...linked, server].filter(Boolean)), found = new Map();
  await Promise.all([...known].map(async (asked) => {
    try {
      const said = await (await fetch(new URL('/.well-known/csw-studio.json', asked), { signal: AbortSignal.timeout(4000), cache: 'no-store', credentials: 'omit' })).json();
      for (const one of said?.apps || []) {
        // (where it says it is, if it knows (behind a proxy it may not); else at a port of the same host)
        const there = one?.address || (one?.port ? `${one.scheme || new URL(asked).protocol.slice(0, -1)}://${new URL(asked).hostname}:${one.port}` : '');
        const origin = originOf(String(there));
        if (origin && one.app && !known.has(origin) && !ignored.includes(origin)) found.set(origin, { origin, app: String(one.app).slice(0, 40), version: String(one.version || '').slice(0, 20) });
      }
    } catch { /* not there, or not one that says */ }
  }));
  return [...found.values()];
}
