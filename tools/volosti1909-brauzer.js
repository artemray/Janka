/* Волости 1909 г.: сбор списков и сопоставление с точками карты — В БРАУЗЕРЕ (Claude in Chrome, вкладка radzima.net под входом автора).
   Сеть оболочки закрыта, поэтому списки не скачиваются в рабочую папку; сырые списки остаются только в браузере
   (localStorage radzima.net, ключ janka_v1909_<губ>) и никуда не выкладываются. Наружу выходит только результат — номера строк
   osm-mesta.tsv по волостям (ENC), его переносят в work/volosti1909/enc.txt и разбирают tools/volosti1909.py.
   Порядок (04.12.2026, Минская губ.):
   1) SBOR(['bobruyskiy', …]) — уездные страницы /ru/uezd/<уезд>-1909.html → волости → списки мест (пауза 2,5 с; ~20 мин на губернию).
   2) await DANNYE() — osm-mesta.tsv, volosti.json, villages.json, places.json с raw.githubusercontent.com (CORS открыт).
   3) INDEKS(); VMAP_(UZ) — сопоставление волостей сайта по названию; RUN() — расстановка; TEST() — проверка на местах сайта.
   4) ENC_() и выдача кусками: ENC.slice(a,b).match(/[\s\S]{1,900}/g) (строка длиннее ~1000 знаков обрезается); сверка — HASH(). */
const sl = (ms) => new Promise((r) => setTimeout(r, ms));
const P = async (u) => new DOMParser().parseFromString(await (await fetch(u)).text(), 'text/html');
function SBOR(UEZDY, gub) {
  window.J = { done: 0, err: [], vol: [], out: {}, state: 'run' };
  (async () => {
    for (const u of UEZDY) { const d = await P(`/ru/uezd/${u}-1909.html`);
      [...d.querySelectorAll('a')].filter((a) => /\/ru\/volost\/.*-1909\.html$/.test(a.getAttribute('href') || '')).forEach((a) => J.vol.push([u, a.textContent.trim(), a.getAttribute('href')])); await sl(2000); }
    for (const [u, v, h] of J.vol) {
      try { const d = await P(h); J.out[h] = [...new Set([...d.querySelectorAll('a')].filter((a) => /\/ru\/miejsce\//.test(a.getAttribute('href') || '') && !/#comm/.test(a.getAttribute('href')))
        .map((a) => a.textContent.replace(/\s+/g, ' ').replace(/[ .]+$/, '').trim()))]; } catch (e) { J.err.push(h); }
      J.done++; await sl(2500); }
    J.state = 'ok'; try { localStorage.setItem('janka_v1909_' + gub, JSON.stringify({ vol: J.vol, out: J.out })); } catch (e) {}
  })();
}
async function DANNYE() {
  const R = 'https://raw.githubusercontent.com/artemray/Janka/main/data/';
  const [tsv, vol, vil, pl] = await Promise.all([fetch(R + 'spravochnik/osm-mesta.tsv').then((r) => r.text()), fetch(R + 'spravochnik/volosti.json').then((r) => r.json()),
    fetch(R + 'villages.json').then((r) => r.json()), fetch(R + 'places.json').then((r) => r.json())]);
  window.D = { tsv, vol, vil, pl };
}
/* ключ названия: бел./рус. буквы, аканье, мягкие знаки, удвоения, порядок слов; «~» — без Большие/Малые/Старые/Новые и номеров; (…) — второе название */
const BE = { 'і': 'и', 'ў': 'в', 'э': 'е', 'ё': 'е', "'": '', '’': '', 'ʼ': '' };
const DROP = /(^|\s)(большие|большая|большой|большое|малые|малая|малый|малое|малыя|вялікія|вялікая|вялікі|вялікае|малы|малае|старые|старая|старый|старое|новые|новая|новый|новое|старыя|стары|новыя|новы|новае|великие|великое|великий|великая|\d+|\d+ \d+|i|ii|iii|iv|и|ии|иии|иv|первые|вторые|первая|вторая)(?=\s|$)/g;
function skel(s) { s = s.toLowerCase().replace(/\(.*?\)/g, ' ').replace(/[іўэё'’ʼ]/g, (c) => BE[c]); s = s.replace(/[^а-я0-9a-z ]/g, ' ').replace(/\s+/g, ' ').trim();
  return s.replace(/[ьъ]/g, '').replace(/й/g, 'и').replace(/[ао]/g, 'а').replace(/[еяиы]/g, 'е').replace(/(.)\1+/g, '$1').replace(/дз/g, 'д').replace(/[цч]/g, 'т'); }
const srt = (s) => skel(s).split(' ').filter(Boolean).sort().join(' ');
function keys(name) { const out = new Set(); const n = name.toLowerCase().replace(/[іўэё'’ʼ]/g, (c) => BE[c]).replace(/-/g, ' '); const np = n.replace(/\(.*?\)/g, ' '); out.add(srt(np));
  let m = np, prev; do { prev = m; m = m.replace(DROP, ' '); } while (m !== prev); if (m.trim() !== np.trim() && m.trim()) out.add('~' + srt(m));
  const par = name.match(/\((.*?)\)/); if (par) out.add(srt(par[1])); return [...out].filter((k) => k.replace(/[~ ]/g, '')); }
function INDEKS() {
  const L = D.tsv.split('\n'), H = L[0].split('\t'), ci = (c) => H.indexOf(c);
  const NC = ['name', 'name:ru', 'name:be', 'name:be-tarask', 'old_name', 'old_name:ru', 'old_name:be', 'alt_name', 'alt_name:ru', 'alt_name:be'].map(ci);
  window.O = []; window.IDX = new Map();
  for (let i = 1; i < L.length; i++) { const r = L[i].split('\t'); if (r.length < 5) continue; const o = { i, id: r[0], lat: +r[1], lng: +r[2], place: r[3] }; const ks = new Set();
    for (const c of NC) for (const v of (r[c] || '').split(';')) if (v.trim()) keys(v.trim()).forEach((k) => ks.add(k));
    O.push(o); for (const k of ks) { if (!IDX.has(k)) IDX.set(k, []); IDX.get(k).push(o); } }
}
/* UZ: {'<уезд radzima>': '<id уезда сайта>'}; волость — по русскому названию в пределах уезда */
function VMAP_(UZ) { const nv = (s) => s.toLowerCase().replace(/ё/g, 'е').replace(/ волость$/, '').replace(/[^а-я]/g, ''); const VID = {};
  for (const [k, x] of Object.entries(D.vol)) if (k !== '_') VID[x.uezd + '|' + nv(x.ru)] = k;
  window.VMAP = {}; const miss = []; for (const [u, v, h] of J.vol) { const id = VID[UZ[u] + '|' + nv(v)]; if (id) VMAP[h] = id; else miss.push(u + '|' + v); } return miss; }
const km = (a, b, c, d) => { const r = Math.PI / 180; return 6371 * Math.hypot((d - b) * r * Math.cos((a + c) / 2 * r), (c - a) * r); };
const med = (a) => { a = [...a].sort((x, y) => x - y); return a[a.length >> 1]; };
const cands = (n) => { const m = new Map(); for (const k of keys(n)) { for (const o of IDX.get(k) || []) m.set(o.i, o); if (k[0] !== '~') for (const o of IDX.get('~' + k) || []) if (!m.has(o.i)) m.set(o.i, o); } return [...m.values()]; };
/* центр волости — медиана точек с единственным совпадением названия; запись → ближайшая к центру точка (≤ R км);
   по соседям — деревни/хутора без записи, ≥3 соседа в пределах сетки, ближайший ≤ NBK км, волость большинства из NB */
function RUN(R = 30, NB = 6, NBK = 4) {
  const items = {}, center = {};
  for (const [u, v, h] of J.vol) { const vid = VMAP[h]; items[vid] = J.out[h].map((s) => { const i = s.lastIndexOf(', '); const n = i > 0 ? s.slice(0, i) : s; return { n, t: i > 0 ? s.slice(i + 2) : '', c: cands(n) }; });
    let pts = items[vid].filter((x) => x.c.length === 1).map((x) => x.c[0]); if (pts.length < 3) pts = items[vid].filter((x) => x.c.length && x.c.length <= 3).flatMap((x) => x.c); if (!pts.length) continue;
    let la = med(pts.map((p) => p.lat)), lo = med(pts.map((p) => p.lng)); const near = pts.filter((p) => km(la, lo, p.lat, p.lng) < R);
    if (near.length >= 2) { la = med(near.map((p) => p.lat)); lo = med(near.map((p) => p.lng)); } center[vid] = [la, lo]; }
  const take = new Map(), nf = [];
  for (const [vid, its] of Object.entries(items)) { const c0 = center[vid]; for (const x of its) { if (!c0 || !x.c.length) { nf.push([vid, x.n, x.t]); continue; }
    let best = null, bd = 1e9; for (const o of x.c) { const d = km(c0[0], c0[1], o.lat, o.lng); if (d < bd) { bd = d; best = o; } }
    if (bd > R) { nf.push([vid, x.n, x.t]); continue; } const p = take.get(best.i); if (!p || bd < p.d) take.set(best.i, { vid, n: x.n, t: x.t, d: bd }); } }
  const G = new Map(); for (const [i, v] of take) { const o = O[i - 1]; const g = Math.floor(o.lat * 20) + ':' + Math.floor(o.lng * 12); if (!G.has(g)) G.set(g, []); G.get(g).push([o, v.vid]); }
  const nb = new Map(); for (const o of O) { if (take.has(o.i) || !['village', 'hamlet', 'isolated_dwelling', 'farm'].includes(o.place)) continue;
    const gi = Math.floor(o.lat * 20), gj = Math.floor(o.lng * 12); let near = []; for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) near = near.concat(G.get((gi + a) + ':' + (gj + b)) || []);
    near = near.map(([p, v]) => [km(o.lat, o.lng, p.lat, p.lng), v]).sort((x, y) => x[0] - y[0]).slice(0, NB); if (near.length < 3 || near[0][0] > NBK) continue;
    const cnt = {}; near.forEach(([d, v]) => { cnt[v] = (cnt[v] || 0) + 1; }); const [bv, bc] = Object.entries(cnt).sort((x, y) => y[1] - x[1])[0]; nb.set(o.i, { vid: bv, votes: bc + '/' + near.length }); }
  window.RES = { take, nf, nb, center }; return { sure: take.size, nf: nf.length, nb: nb.size };
}
/* ENC: «волость:номера строк по списку|по соседям», номера — разности по возрастанию в base36 */
function ENC_() { const by = {}; for (const [i, v] of RES.take) (by[v.vid] ??= { s: [], n: [] }).s.push(i); for (const [i, v] of RES.nb) (by[v.vid] ??= { s: [], n: [] }).n.push(i);
  const enc = (a) => { a.sort((x, y) => x - y); let p = 0; return a.map((x) => { const d = (x - p).toString(36); p = x; return d; }).join(','); };
  window.ENC = Object.entries(by).map(([v, x]) => v + ':' + enc(x.s) + '|' + enc(x.n)).join('\n'); return ENC.length; }
const HASH = async (s) => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)))].slice(0, 6).map((x) => x.toString(16).padStart(2, '0')).join('');
