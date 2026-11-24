// The explore page (explore.html; its text: explore-text.js): the tabcat servers this browser can find, looked for as
// the page opens. A page can't list the local network, nor learn its own address, so it asks:
//   - tabcat.local (a server says itself so on the network, see the server's mdns.py) and this computer (localhost),
//   - the usual home and office networks: those whose router (.1) answers, every address on them, at tabcat's ports,
//   - the networks added on the page (a campus's, say: kept in this browser), every address on them,
//   - each server found, for the tailnet's others (it asks Tailscale on its computer: /api/explore/tailnet).
// An https page may not ask an http address beyond the local network (mixed content): the extension, if it's here,
// asks those instead (probeServers).
// Each address is asked /api/hello, which a tabcat server answers to any page (its name and version only). The
// browser may first ask the user to let this page reach the local network (Chrome's Local Network Access): the page
// says why before it does. ?hosts=a:1,b:2 asks those only (a link to some, or the tests).
import { LANGS, resolveLang } from './i18n.js';
import { TEXT } from './explore-text.js';
import { iconSvg } from './icons.js';
import { scrollFeel } from './scroll-feel.js';
import * as B from './bridge.js';

const PORTS = [8090, 8080];
// (home routers' usual networks: ipTIME, most others, KT, LG U+, office ones)
const NETWORKS = ['192.168.0', '192.168.1', '192.168.2', '192.168.10', '192.168.100', '192.168.219', '172.30.1', '10.0.0', '10.0.1', '10.1.1', '10.10.0'];
const AT_ONCE = 48;
const EASE_OUT = 'cubic-bezier(.22, 1, .36, 1)';

const $ = (s) => document.querySelector(s);
const pick = $('#doc-lang'), list = $('#ex-list');
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const fill = (s, v = {}) => s.replace(/\{(\w+)\}/g, (_, k) => v[k] ?? '');
const only = new URLSearchParams(location.search).get('hosts')?.split(',').map((h) => h.trim()).filter(Boolean) || null;

// The networks added on the page: "163.180.12.0/24", "163.180.12" (the same), one address, or a name (with its port,
// or tabcat's): each the addresses it holds (at most /22, some 1000)
const NETS_KEY = 'tabcat:exploreNets';
const toInt = (ip) => ip.split('.').reduce((n, x) => n * 256 + +x, 0);
const toIp = (n) => [24, 16, 8, 0].map((b) => Math.floor(n / 2 ** b) % 256).join('.');
const isIp = (s) => /^(\d{1,3})(\.\d{1,3}){3}$/.test(s) && s.split('.').every((x) => +x <= 255);
function hostsOf(net) {
  const raw = net.trim().replace(/^https?:\/\//, '').replace(/\/+$/, '');
  if (/^(\d{1,3}\.){2}\d{1,3}$/.test(raw)) return hostsOf(`${raw}.0/24`);
  const m = raw.match(/^([\d.]+)\/(\d{1,2})$/);
  if (m) {
    const bits = +m[2];
    if (!isIp(m[1]) || bits > 32) return { bad: true };
    if (bits < 22) return { big: true };
    const size = 2 ** (32 - bits), start = Math.floor(toInt(m[1]) / size) * size;
    const ends = bits <= 30 ? 1 : 0; // (the network's own address and its broadcast: no one's)
    return { hosts: Array.from({ length: size - 2 * ends }, (_, i) => toIp(start + ends + i)) };
  }
  if (isIp(raw.split(':')[0]) || /^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*(:\d{1,5})?$/i.test(raw)) return { hosts: [raw] };
  return { bad: true };
}
let nets = [];
try { nets = JSON.parse(localStorage.getItem(NETS_KEY) || '[]').filter((n) => typeof n === 'string' && hostsOf(n).hosts); } catch { /* none kept */ }
const keepNets = () => { try { localStorage.setItem(NETS_KEY, JSON.stringify(nets)); } catch { /* storage unavailable */ } };

const servers = new Map(); // name (or address) -> { name, version, where: [{ url, src }] }
let run = 0, tried = 0, total = 0, busy = false, note = null, ext = null;
const t = () => TEXT[pick.value];

function wanted() {
  const asked = new URLSearchParams(location.search).get('lang');
  if (Object.hasOwn(TEXT, asked)) return asked;
  let setting = 'auto';
  try { setting = localStorage.getItem('tabcat:lang') || 'auto'; } catch { /* storage unavailable */ }
  return resolveLang(setting);
}

// ---------- asking ----------
// (which of the browser's address spaces it's in: asked for so, a page elsewhere (https) may reach it over http)
const spaceOf = (host) => /^(127\.|localhost$|\[::1\]$)/.test(host) ? 'loopback'
  : /^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|100\.)/.test(host) || host.endsWith('.local') ? 'local' : null;
const srcOf = (host) => host === 'tabcat.local' ? 'mdns' : spaceOf(host) === 'loopback' ? 'here' : /^100\./.test(host) || host.endsWith('.ts.net') ? 'tailnet' : 'lan';

async function ask(url, ms = 1500) {
  const space = spaceOf(new URL(url).hostname);
  try {
    const r = await fetch(url, { cache: 'no-store', credentials: 'omit', signal: AbortSignal.timeout(ms), ...(space && { targetAddressSpace: space }) });
    return r.ok ? await r.json() : null;
  } catch { return null; }
}
async function hello(base, ms) {
  const got = await ask(`${base}/api/hello`, ms);
  return got?.tabcat ? got : null;
}
// Something at that address (a router's page, say), or nothing there: answered, or refused at once, it's there; a
// network with no such address takes its time to say so
async function there(ip) {
  const t0 = performance.now();
  try {
    await fetch(`http://${ip}/`, { mode: 'no-cors', cache: 'no-store', credentials: 'omit', signal: AbortSignal.timeout(1500), targetAddressSpace: 'local' });
    return true;
  } catch (e) { return e.name !== 'TimeoutError' && e.name !== 'AbortError' && performance.now() - t0 < 900; }
}
async function together(items, fn) {
  let i = 0;
  await Promise.all(Array.from({ length: Math.min(AT_ONCE, items.length) }, async () => { while (i < items.length) await fn(items[i++]); }));
}
// The browser's Local Network Access permission, where it has one: 'granted', 'prompt', 'denied' (null: none)
async function permission() {
  for (const name of ['local-network-access', 'local-network']) {
    try { return (await navigator.permissions.query({ name })).state; } catch { /* not this name */ }
  }
  return null;
}

function found(info, url, src) {
  const key = (info.name || url).toLowerCase();
  const s = servers.get(key) || { name: info.name || new URL(url).host, version: info.version || '', where: [] };
  if (!s.where.some((w) => w.url === url)) s.where.push({ url, src });
  // (the address to open first: its tailnet HTTPS one, then the local network's, tabcat.local, this computer's)
  const rank = { tailnet: 0, lan: 1, net: 1, added: 1, mdns: 2, here: 3 };
  s.where.sort((a, b) => (a.url.startsWith('https:') ? -1 : 0) - (b.url.startsWith('https:') ? -1 : 0) || rank[a.src] - rank[b.src]);
  const fresh = !servers.has(key);
  servers.set(key, s);
  draw(fresh ? key : null);
}

// (an address the page can't ask itself: http beyond the local network, from an https page)
const viaExtension = (base) => location.protocol === 'https:' && base.startsWith('http:') && !spaceOf(new URL(base).hostname);
async function lookThrough(bases, mine, step) {
  if (!ext?.features?.includes('probeServers')) return false;
  for (let i = 0; i < bases.length && mine === run; i += 256) {
    const part = bases.slice(i, i + 256);
    const got = await B.call('probeServers', { bases: part }).catch(() => []);
    if (mine !== run) return true;
    for (let k = 0; k < part.length; k++) step();
    for (const x of got || []) found(x, x.base, 'net');
  }
  return true;
}

async function look() {
  const mine = ++run;
  servers.clear(); tried = 0; total = 0; busy = true; note = null;
  draw();
  ext ??= await B.connect(800);
  extKnown = true;
  installNote();
  if (mine !== run) return;
  const step = () => { tried++; status(); };
  const bases = (hosts) => hosts.flatMap((h) => (/:\d+$/.test(h) ? [h] : PORTS.map((p) => `${h}:${p}`))).map((h) => (/^https?:\/\//.test(h) ? h : `http://${h}`));
  const check = async (base) => { const got = await hello(base); if (mine !== run) return; step(); if (got) found(got, base, srcOf(new URL(base).hostname)); };
  if (only && !nets.length) {
    const all = bases(only);
    total = all.length;
    await together(all, check);
  } else if (only) {
    const all = bases(only);
    total = all.length;
    await together(all, check);
  } else {
    // (the browser asking the user first: said why, and waited for, before the many asks that follow)
    let state = await permission();
    if (state === 'prompt') { note = 'ask'; status(); await there('192.168.0.1'); state = await permission(); }
    if (mine !== run) return;
    note = state === 'denied' ? 'denied' : null;
    const first = bases(['tabcat.local', 'localhost']);
    total = first.length + NETWORKS.length;
    status();
    const live = [];
    await Promise.all([
      together(first, check),
      together(NETWORKS, async (n) => { if (await there(`${n}.1`)) live.push(n); if (mine === run) step(); }),
    ]);
    if (mine !== run) return;
    const all = bases(live.flatMap((n) => Array.from({ length: 254 }, (_, i) => `${n}.${i + 1}`)));
    total += all.length;
    await together(all, check);
  }
  if (mine !== run) return;
  // the networks added here: those the page can't ask, through the extension (or tried here all the same, without it)
  const added = bases([...new Set(nets.flatMap((n) => hostsOf(n).hosts || []))]);
  const far = added.filter(viaExtension);
  total += added.length;
  status();
  const asked = far.length && await lookThrough(far, mine, () => { tried++; status(); });
  await together(asked ? added.filter((b) => !viaExtension(b)) : added, async (base) => {
    const got = await hello(base); if (mine !== run) return; tried++; status(); if (got) found(got, base, 'net');
  });
  if (mine !== run) return;
  // each server found: the tailnet's others, as it sees them
  await Promise.all([...servers.values()].map(async (s) => {
    const got = await ask(`${s.where[0].url}/api/explore/tailnet`, 8000);
    if (mine !== run) return;
    for (const x of got?.servers || []) if (x?.url && /^https?:\/\//.test(x.url)) found(x, x.url.replace(/\/+$/, ''), 'tailnet');
  }));
  if (mine !== run) return;
  busy = false;
  status();
  draw();
}

// ---------- drawing ----------
function status() {
  const tx = t(), n = servers.size;
  $('#ex-status').classList.toggle('busy', busy);
  $('#ex-status-text').textContent = busy ? fill(tx.looking, { n: tried }) : n ? fill(n === 1 ? tx.found.one : tx.found.other, { n }) : tx.none;
  const bar = $('#ex-progress');
  bar.classList.toggle('done', !busy);
  bar.firstElementChild.style.width = `${total ? Math.min(100, (tried / total) * 100) : 0}%`;
  const box = $('#ex-note');
  const say = note ? tx[note] : !busy && !n ? tx.noneHint : '';
  box.hidden = !say;
  box.textContent = say;
  box.classList.toggle('bad', note === 'denied');
}
const canConnect = () => !!ext?.features?.includes('openConnect');
// no tabcat (or one too old to connect from here): installing it is what's said, above the list
let extKnown = false;
function installNote() {
  const tx = t();
  const box = $('#ex-install');
  // connected to a server already: another is connected to only once that one's disconnected (said, Connect greyed)
  const on = extKnown && ext?.server;
  box.hidden = !extKnown || (canConnect() && !on); // (said once it's known: not before the extension's had a chance to answer)
  box.classList.toggle('connected', !!on);
  if (on) box.textContent = fill(tx.connectedTo, { server: new URL(ext.server).host });
  else box.innerHTML = `${esc(tx.install)} <a href="https://chromewebstore.google.com/detail/tabcat/ojkddimicblompbmfelkfocpgmeflaib" target="_blank" rel="noopener">${esc(tx.installLink)}</a>`;
}
function draw(fresh = null) {
  const tx = t();
  const q = $('#ex-search').value.trim().toLowerCase();
  const cards = [...servers.entries()].map(([key, s], i) => {
    const show = !q || [s.name, ...s.where.map((w) => w.url)].some((x) => x.toLowerCase().includes(q));
    const tags = [...new Set(s.where.map((w) => tx.src[w.src]))];
    const go = s.where[0].url;
    return `<article class="way" data-key="${esc(key)}"${show ? '' : ' hidden'} style="--i:${i}">`
      + `<div class="way-head"><span class="way-icon">${iconSvg('server', 20)}</span><div class="way-body">`
      + `<h2 class="way-title">${esc(s.name)}${s.version ? `<span class="ex-version">${esc(fill(tx.version, { v: s.version }))}</span>` : ''}</h2>`
      + `<ul class="way-tags">${tags.map((g) => `<li>${esc(g)}</li>`).join('')}</ul>`
      + `<ul class="ex-where">${s.where.map((w) => `<li>${esc(w.url)}</li>`).join('')}</ul>`
      // (with tabcat installed, connecting is the one to click: it asks once, in tabcat's own window)
      + `<div class="way-actions">`
      + (canConnect() ? `<button type="button" class="btn primary ex-connect" data-url="${esc(go)}"${ext.server ? ' disabled' : ''}>${esc(tx.connect)}</button>` : '')
      + `<a class="btn${canConnect() ? '' : ' primary'}" href="${esc(go)}/" target="_blank" rel="noopener">${esc(tx.open)}${iconSvg('open', 13)}</a>`
      + '</div></div></div></article>';
  });
  const none = servers.size && cards.every((c) => c.includes(' hidden '));
  list.innerHTML = cards.join('') + (q && none ? `<p class="ex-empty">${esc(fill(tx.noMatch, { q }))}</p>` : '');
  // (new: rises in; the rest drawn as they were)
  for (const el of list.querySelectorAll('.way')) if (el.dataset.key !== fresh) el.style.animation = 'none';
  status();
}
function words() {
  const tx = t();
  document.documentElement.lang = pick.value;
  document.title = `tabcat · ${tx.title}`;
  $('#hero').innerHTML = `<span class="logo" role="img" aria-label=""></span><h1>${esc(tx.hello)}</h1>`
    + `<p class="lead">${tx.lead.map((s) => `<span class="sentence">${esc(s)}</span>`).join(' ')}</p>`;
  $('#ex-search').placeholder = tx.search;
  $('#ex-again').textContent = tx.again;
  $('#ex-nets-label').textContent = tx.nets;
  $('#ex-net-go').textContent = tx.netsGo;
  $('#ex-add-label').textContent = tx.add;
  $('#ex-add-go').textContent = tx.addGo;
  const privacy = $('#privacy-link');
  privacy.textContent = tx.privacy;
  privacy.href = `./privacy?lang=${encodeURIComponent(pick.value)}`;
  drawNets();
  draw();
}
function drawNets() {
  $('#ex-net-list').innerHTML = nets.map((n, i) => `<li>${esc(n)}<button type="button" data-i="${i}" aria-label="${esc(t().netsRemove)}" title="${esc(t().netsRemove)}">${iconSvg('close', 11)}</button></li>`).join('');
}

// ---------- doing ----------
$('#ex-nets').addEventListener('submit', (e) => {
  e.preventDefault();
  const tx = t(), msg = $('#ex-nets-msg'), raw = $('#ex-net').value.trim();
  const got = hostsOf(raw);
  if (!raw || got.bad || got.big) { msg.textContent = got.big ? tx.netsBig : tx.netsBad; msg.className = 'ex-add-msg bad'; return; }
  msg.textContent = fill(tx.netsHint, { n: got.hosts.length }); msg.className = 'ex-add-msg';
  if (!nets.includes(raw)) nets.push(raw);
  keepNets(); drawNets();
  $('#ex-net').value = '';
  look();
});
$('#ex-net-list').addEventListener('click', (e) => {
  const b = e.target.closest('button[data-i]');
  if (!b) return;
  nets.splice(+b.dataset.i, 1);
  keepNets(); drawNets();
});
$('#ex-search').addEventListener('input', () => draw());
$('#ex-again').addEventListener('click', () => look());
list.addEventListener('click', async (e) => {
  const b = e.target.closest('.ex-connect');
  if (b) await B.call('openConnect', { address: b.dataset.url }).catch(() => {});
});
$('#ex-add').addEventListener('submit', async (e) => {
  e.preventDefault();
  const msg = $('#ex-add-msg'), tx = t();
  let base;
  try {
    const raw = $('#ex-address').value.trim();
    const u = new URL(/^https?:\/\//.test(raw) ? raw : `http://${raw}`);
    if (!raw || !/^https?:$/.test(u.protocol)) throw new Error();
    base = u.origin;
  } catch { msg.textContent = tx.addBad; msg.className = 'ex-add-msg bad'; return; }
  msg.textContent = ''; msg.className = 'ex-add-msg';
  const got = await hello(base, 5000);
  if (!got) { msg.textContent = tx.addNone; msg.className = 'ex-add-msg bad'; return; }
  msg.textContent = tx.addOk;
  found(got, base, 'added');
});

pick.append(...Object.entries(LANGS).map(([code, name]) => new Option(name, code)));
pick.value = wanted();
pick.addEventListener('change', () => {
  const url = new URL(location.href);
  url.searchParams.set('lang', pick.value);
  history.replaceState(null, '', url);
  words();
  installNote();
});
words();
scrollFeel(document.documentElement, { inner: true });
look();
