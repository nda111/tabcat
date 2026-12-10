// "Link this app with tabcat?": an app of the CSW Studio family at an address of the user's own asks to be linked (see
// lib/linked.js), opening this page (web-accessible) with its origin. The user says so here, in a page of the
// extension's own that no web page can click for them, and the browser asks to allow that site. Then its pages may ask
// what *.ghyeok.com's ask straight (lib/family.js): whether tabcat is there, and what it does.
import * as S from './lib/store.js';
import { localizePage, applyLook, fitWindow } from './lib/page.js';
import { t } from './lib/i18n.js';
import { link, linkedIn, originOf } from './lib/linked.js';

const $ = (s) => document.querySelector(s);
const settings = await S.loadSettings();
localizePage(settings.language);
applyLook(settings, { keep: true });
const origin = originOf(new URLSearchParams(location.search).get('origin') || '');
$('#origin').textContent = origin || t('linkWrong');
document.title = t('linkTitle');
const done = () => { $('#go').textContent = t('linkDone'); $('#go').disabled = true; $('#cancel').hidden = true; };
if (!origin) $('#go').hidden = true;
else if ((await linkedIn()).includes(origin)) done();
else $('#go').focus();
fitWindow();
addEventListener('keydown', (e) => { if (e.key === 'Escape') window.close(); });
$('#cancel').addEventListener('click', () => window.close());
$('#form').addEventListener('submit', async (e) => {
  e.preventDefault();
  if (!origin || $('#go').disabled) return;
  // (asked straight from the click: only a click may ask)
  if (!(await link(origin))) {
    $('#msg').textContent = t('connectDenied');
    $('#msg').classList.add('error');
    return void fitWindow({ ease: true });
  }
  done();
  setTimeout(() => window.close(), 900);
});
