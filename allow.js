// "Let this page use tabcat?": a page on this computer (localhost, 127.0.0.1) asking to be the dashboard. Any program
// running here may serve such a page, so none is linked up with the extension until the user says so, here: a window
// of the extension's own, which no web page can click for them. Allowed, the address is remembered (see
// originAllowed in background.js) and its pages loaded again.
import * as S from './lib/store.js';
import { localizePage, applyLook, fitWindow } from './lib/page.js';
import { t } from './lib/i18n.js';

const $ = (s) => document.querySelector(s);
const settings = await S.loadSettings();
localizePage(settings.language);
const hue = applyLook(settings, { keep: true });
// (kept for next time: a window opened without its look in its address shows it from its first paint, see connect-look.js)
try { localStorage.setItem('tabcat:popupLook', JSON.stringify({ theme: settings.theme, accent: settings.accent, hue })); } catch { /* storage unavailable */ }
const origin = new URLSearchParams(location.search).get('origin') || '';
$('#origin').textContent = origin;
document.title = 'tabcat';
$('#go').focus();

fitWindow(); // (the window as tall as what it holds, in this language)
addEventListener('keydown', (e) => { if (e.key === 'Escape') window.close(); });
$('#cancel').addEventListener('click', () => window.close());
// A tabcat server running here (its page said so to the extension, or the address does: /api/hello): what's asked is connecting to it, as the connect window
// does (allowed only, the page would show the browser's own data, apart from the server, with nothing to disconnect)
const server = new URLSearchParams(location.search).get('server') === '1' || await fetch(`${origin}/api/hello`, { cache: 'no-store', signal: AbortSignal.timeout(1500) })
  .then((r) => r.ok && r.json()).then((j) => j?.tabcat === true, () => false);
if (server) {
  for (const [id, key] of [['#title', 'allowServerTitle'], ['#text', 'allowServerText'], ['#go', 'allowServerButton']]) {
    $(id).dataset.i18n = key;
    $(id).textContent = t(key);
  }
  document.body.dataset.server = '';
  fitWindow();
}
$('#form').addEventListener('submit', async (e) => {
  e.preventDefault();
  if (!server) {
    await chrome.runtime.sendMessage({ cmd: 'allowOrigin', args: { origin } }).catch(() => {});
    return window.close();
  }
  // (asked first, straight from the click: only a click may ask; as connect.js does)
  const say = (key) => { $('#msg').textContent = t(key); $('#msg').classList.add('error'); fitWindow({ ease: true }); };
  const patterns = ['https', 'http'].map((p) => `${p}://${new URL(origin).hostname}/*`);
  if (!(await chrome.permissions.request({ origins: patterns }).catch(() => false))) return say('connectDenied');
  $('#go').disabled = true;
  const r = await chrome.runtime.sendMessage({ cmd: 'connectServer', args: { origin } }).catch((err) => ({ error: String(err?.message || err) }));
  if (!r || r.error) { $('#go').disabled = false; return say('connectFailed'); }
  window.close();
});
