// The Linked addresses page (see lib/linked.js): an address typed in, or found (through the servers linked already, and
// the tabcat server connected to), linked; under the box, a list of what's found (first, to be linked or ignored), the
// server connected to, and what's linked. The list grows up to five rows, then scrolls with a thin bar of its own. (As
// pdfcat's extension's settings do: its entrypoints/setup/linked-list.ts. Rows always move as they come and go: tabcat's
// motion is never turned off.)
import * as S from './lib/store.js';
import { localizePage, applyLook } from './lib/page.js';
import { t } from './lib/i18n.js';
import { find, ignore, link, linkedIn, originOf, unlink } from './lib/linked.js';

const settings = await S.loadSettings();
localizePage(settings.language);
applyLook(settings, { keep: true });
document.title = `${t('linkedTitle')} · tabcat`;

const soft = 'cubic-bezier(.35, .1, .15, 1)', ROW = 44;
const section = document.querySelector('#linked'), form = section.querySelector('form'), address = form.querySelector('input'), finder = section.querySelector('#find');
const wrong = section.querySelector('.wrong'), note = section.querySelector('.note'), box = section.querySelector('.box'), list = box.querySelector('ul'), thumb = box.querySelector('.thumb');
let found = [];

function rowOf({ key, origin, app, kind }) {
  const row = document.createElement('li'), what = document.createElement('span'), tools = document.createElement('span');
  row.dataset.key = key;
  if (kind === 'found') row.dataset.found = '';
  what.className = 'what';
  if (app) { const name = document.createElement('b'); name.textContent = app; what.append(name, ' '); }
  what.append(origin);
  what.title = origin;
  tools.className = 'tools';
  const button = (key, primary, act) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = primary ? 'btn primary' : 'btn';
    b.textContent = t(key);
    b.addEventListener('click', () => void act().then(render));
    tools.append(b);
  };
  if (kind === 'found') {
    button('linkedIgnore', false, async () => { await ignore(origin); found = found.filter((f) => f.origin !== origin); });
    button('linkedLink', true, async () => { if (await link(origin)) found = found.filter((f) => f.origin !== origin); });
  } else if (kind === 'server') {
    const tag = document.createElement('span');
    tag.className = 'tag';
    tag.textContent = t('linkedServer');
    tools.append(tag);
  } else button('linkedUnlink', false, () => unlink(origin));
  row.append(what, tools);
  return row;
}
// (the address faded at its end, where it's longer than there's room for)
const fade = (row) => { const what = row.querySelector('.what'); what.dataset.long = String(what.scrollWidth > what.clientWidth + 1); };

// What's there now, each row in or out as it comes and goes (one after another: it's asked for from more than one place)
let drawn = Promise.resolve();
const render = () => (drawn = drawn.then(draw, draw));
async function draw() {
  const linked = await linkedIn(), server = originOf((await S.loadSettings()).server || '');
  const rows = [
    ...found.map((f) => ({ key: `found ${f.origin}`, origin: f.origin, app: f.app, kind: 'found' })),
    ...(server ? [{ key: `server ${server}`, origin: server, app: 'tabcat', kind: 'server' }] : []),
    ...linked.filter((o) => o !== server).map((origin) => ({ key: `linked ${origin}`, origin, kind: 'linked' })),
  ];
  const keys = new Set(rows.map((r) => r.key)), there = new Map([...list.children].filter((e) => !e.dataset.going).map((e) => [e.dataset.key, e]));
  const quick = box.hidden; // (the first ones, as the page opens: there at once)
  for (const [key, row] of there) {
    if (keys.has(key)) continue;
    row.dataset.going = 'true';
    row.animate([{ height: `${ROW}px`, opacity: 1 }, { height: '0px', opacity: 0, paddingBlock: 0, borderTopWidth: 0 }], { duration: 260, easing: soft, fill: 'forwards' })
      .finished.then(() => { row.remove(); bar(); if (!list.children.length) box.hidden = true; });
  }
  let before = list.firstElementChild;
  for (const r of rows) {
    while (before?.dataset.going) before = before.nextElementSibling;
    let row = there.get(r.key);
    if (!row) {
      row = rowOf(r);
      list.insertBefore(row, before);
      if (!quick) row.animate([{ height: '0px', opacity: 0 }, { height: `${ROW}px`, opacity: 1 }], { duration: 300, easing: soft });
    } else if (row !== before) list.insertBefore(row, before);
    else before = before.nextElementSibling;
    fade(row);
  }
  if (rows.length) box.hidden = false;
  bar();
}

// ---- the bar: thin, shown while it's scrolled or the pointer is on it, and it can be held and moved
let hide = 0;
function bar(show = false) {
  const { clientHeight: seen, scrollHeight: all, scrollTop: at } = list;
  thumb.hidden = all <= seen + 1;
  if (thumb.hidden) return;
  const tall = Math.max(24, (seen / all) * seen);
  thumb.style.height = `${tall}px`;
  thumb.style.transform = `translateY(${(at / (all - seen)) * (seen - tall)}px)`;
  if (!show) return;
  thumb.dataset.shown = 'true';
  clearTimeout(hide);
  hide = setTimeout(() => { if (!thumb.dataset.held && !box.matches(':hover')) delete thumb.dataset.shown; }, 900);
}
list.addEventListener('scroll', () => bar(true), { passive: true });
box.addEventListener('pointerenter', () => bar(true));
box.addEventListener('pointerleave', () => bar(true));
thumb.addEventListener('pointerdown', (e) => {
  e.preventDefault();
  thumb.setPointerCapture(e.pointerId);
  thumb.dataset.held = 'true';
  const from = e.clientY, top = list.scrollTop, per = (list.scrollHeight - list.clientHeight) / (list.clientHeight - thumb.offsetHeight);
  const move = (m) => { list.scrollTop = top + (m.clientY - from) * per; };
  thumb.addEventListener('pointermove', move);
  thumb.addEventListener('pointerup', () => { thumb.removeEventListener('pointermove', move); delete thumb.dataset.held; bar(true); }, { once: true });
});
new ResizeObserver(() => { bar(); for (const row of list.children) fade(row); }).observe(list);

// ---- typed in
address.addEventListener('input', () => { wrong.hidden = true; });
form.addEventListener('submit', (e) => {
  e.preventDefault();
  const origin = originOf(address.value.trim());
  wrong.hidden = !!origin;
  if (origin) void link(origin).then((done) => { if (done) { address.value = ''; found = found.filter((f) => f.origin !== origin); } return render(); });
});

// ---- found
let noted = 0;
async function look() {
  finder.disabled = true;
  finder.textContent = t('linkedFinding');
  try {
    const now = await find(), known = new Set(found.map((f) => f.origin));
    found = [...now.filter((f) => !known.has(f.origin)), ...found.filter((f) => now.some((n) => n.origin === f.origin))];
    note.hidden = now.length > 0;
    clearTimeout(noted);
    if (!now.length) noted = setTimeout(() => { note.hidden = true; }, 5000);
    await render();
    list.scrollTo({ top: 0, behavior: 'smooth' });
  } finally {
    finder.disabled = false;
    finder.textContent = t('linkedFind');
  }
}
finder.addEventListener('click', () => void look());

// (linked elsewhere meanwhile, in link.html or the toolbar button's menu, or connected to a server: shown)
chrome.storage.onChanged.addListener((changes, area) => { if (area === 'local' && ('tabcat:linked' in changes || S.SETTINGS_KEY in changes)) void render(); });
addEventListener('hashchange', () => { if (location.hash === '#find') void look(); });
await render();
if (location.hash === '#find') void look();
else address.focus();
