// "Connect to a server": the address of a tabcat dashboard the user's own server hosts. Connecting asks
// the browser to let tabcat work there (only a click in an extension page may ask), checks that a tabcat
// dashboard answers, then the extension links up with it (see connectServer in background.js) and opens it.
import * as S from './lib/store.js';
import { t } from './lib/i18n.js';
import { localizePage, applyLook, fitWindow } from './lib/page.js';

const $ = (s) => document.querySelector(s);
const settings = await S.loadSettings();
localizePage(settings.language);
const hue = applyLook(settings, { keep: true });
// (kept for next time: a window opened without its look in its address shows it from its first paint, see connect-look.js)
try { localStorage.setItem('tabcat:popupLook', JSON.stringify({ theme: settings.theme, accent: settings.accent, hue })); } catch { /* storage unavailable */ }
document.title = 'tabcat';
$('#address').focus();

fitWindow(); // (the window as tall as what it holds, in this language)
// Esc closes it, as Cancel does
addEventListener('keydown', (e) => { if (e.key === 'Escape') window.close(); });

const say = (key, error = false) => {
  $('#msg').textContent = key ? t(key) : '';
  $('#msg').classList.toggle('error', error);
  if (document.body.classList.contains('asking')) fitWindow({ ease: true }); // (its line made room for, there)
};

// what was typed, as the origins to try: as typed, or, with no http:// or https://, https first, then http
function originsOf(text) {
  const v = text.trim();
  if (!v) return null;
  const typed = /^[a-z]+:\/\//i.test(v);
  const out = [];
  for (const full of typed ? [v] : [`https://${v}`, `http://${v}`]) {
    try {
      const u = new URL(full);
      if (/^https?:$/.test(u.protocol) && /^([a-z0-9-]+\.)*[a-z0-9-]+$|^\[[0-9a-f:.]+\]$/i.test(u.hostname)) out.push(u.origin);
    } catch { /* not an address */ }
  }
  return out.length ? out : null;
}

// a tabcat dashboard there: its web app manifest names it
async function isTabcat(origin) {
  const r = await fetch(`${origin}/manifest.webmanifest`, { cache: 'no-store', signal: AbortSignal.timeout(6000) });
  if (!r.ok) return false;
  return (await r.json().catch(() => ({}))).name === 'tabcat';
}

// opened with a server's address (from the explore page, or a server's own page asking: see background.js), it's
// asked about: connect to this one? (one click), another address still enterable. Opened by a web page itself
// (a server's page not linked up, through the address of this window), only that page's own address is taken
let given = new URLSearchParams(location.search).get('address');
if (given && document.referrer && !document.referrer.startsWith(location.origin)) {
  try { if (new URL(given).origin !== new URL(document.referrer).origin) given = null; } catch { given = null; }
}
if (given) {
  $('#address').value = given.replace(/^https?:\/\//, '');
  $('#address').hidden = true;
  $('#asked').hidden = false;
  $('#asked').textContent = given;
  for (const [id, key] of [['#title', 'connectAskTitle'], ['#text', 'connectAskText']]) { $(id).dataset.i18n = key; $(id).textContent = t(key); }
  $('#other').hidden = false;
  document.body.classList.add('asking');
  $('#go').focus();
  fitWindow();
}
// another address: the question gives way to the form, in place (the title and the text cross-fade, the address
// asked about turns into the field holding it, rising into place), the window fitted to it after
$('#other').addEventListener('click', async () => {
  const out = [$('#title'), $('#text'), $('#asked'), $('#other')];
  const fade = { duration: 140, easing: 'ease-in', fill: 'forwards' };
  await Promise.all(out.map((el) => el.animate([{ opacity: 1 }, { opacity: 0, transform: 'translateY(-3px)' }], fade).finished.catch(() => {})));
  $('#asked').hidden = true; $('#other').hidden = true; $('#address').hidden = false;
  document.body.classList.remove('asking');
  for (const [id, key] of [['#title', 'connectTitle'], ['#text', 'connectText']]) { $(id).dataset.i18n = key; $(id).textContent = t(key); }
  for (const el of out) el.getAnimations().forEach((a) => a.cancel());
  const rise = { duration: 220, easing: 'cubic-bezier(.2, .8, .2, 1)' };
  for (const [i, el] of [$('#title'), $('#text'), $('#address')].entries()) {
    el.animate([{ opacity: 0, transform: 'translateY(5px)' }, { opacity: 1, transform: 'none' }], { ...rise, delay: i * 40, fill: 'backwards' });
  }
  $('#address').select(); $('#address').focus();
  fitWindow({ ease: true });
});
// (connected already, another is connected to only once that one's disconnected: no finding others meanwhile)
if (settings.server) $('#explore').hidden = true;
// finding one: the explore page (tabcat servers on this network and tailnet), where each connects from
$('#explore').addEventListener('click', async () => {
  await chrome.tabs.create({ url: 'https://tabcat.ghyeok.com/explore' }).catch(() => {});
  window.close();
});

$('#form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const origins = originsOf($('#address').value);
  if (!origins) return say('connectBadUrl', true);
  // (permissions go by host, any port, both schemes, one pattern each as the manifest's optional ones are;
  // asked first, straight from the click: only a click may ask)
  const patterns = ['https', 'http'].map((p) => `${p}://${new URL(origins[0]).hostname}/*`);
  if (!(await chrome.permissions.request({ origins: patterns }).catch(() => false))) return say('connectDenied', true);
  say('connectChecking');
  $('#go').disabled = true;
  let origin = null, reached = false;
  for (const o of origins) {
    try { if (await isTabcat(o)) { origin = o; break; } reached = true; } catch { /* not reached */ }
  }
  if (!origin) {
    $('#go').disabled = false;
    if (!settings.server || new URL(settings.server).hostname !== new URL(origins[0]).hostname) await chrome.permissions.remove({ origins: patterns }).catch(() => {});
    return say(reached ? 'connectNotTabcat' : 'connectUnreachable', true);
  }
  // the extension links up with it: should that fail (rarely: the leave taken back meanwhile, the extension
  // reloaded under this window…), each in its own words
  let r;
  try { r = await chrome.runtime.sendMessage({ cmd: 'connectServer', args: { origin } }); } catch (err) { r = { error: String(err?.message || err) }; }
  if (!r || r.error) {
    $('#go').disabled = false;
    const e = r?.error || '';
    return say(e === 'not-allowed' ? 'connectDenied' : e === 'bad-origin' ? 'connectBadUrl' : 'connectFailed', true);
  }
  window.close();
});
$('#cancel').addEventListener('click', () => window.close());
