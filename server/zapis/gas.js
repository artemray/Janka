'use strict';
/* Запуск Apps Script «Янки» (tools/pravki-apps-script.gs) на своём сервере, без переписывания (03.12.2026).
   Файл скрипта исполняется как есть, каждый запрос — в чистом окружении (как одно выполнение в Google:
   глобальные MEMO, EG, CHK, DOCS начинаются заново). Под него — замены служб Google:
     SpreadsheetApp  → листы в базе (istochniki / listy / stroki; изменение — новая версия строки, прежняя — в versii);
     CacheService    → память процесса (те же сроки и предел 100 КБ на значение);
     LockService     → запросы исполняются строго по одному; запись в базу — одной транзакцией под блокировкой базы;
     MailApp         → очередь писем в базе (pochta_ochered), отправляет почтовый сервис;
     UrlFetchApp     → curl; файлы сайта (jankaby.com/…) — из копии репозитория на сервере;
                       проверка токена входа (accounts:lookup) — подписью Google на месте;
     ScriptApp.getOAuthToken → токен робота janka-server; Utilities, ContentService, Logger — как в Google.
   Режим «проба» (JANKA_REZHIM=proba): база-копия, письма не уходят, запись в Firestore и Firebase Auth не идёт. */
const fs = require('fs'), path = require('path'), vm = require('vm'), crypto = require('crypto'), cp = require('child_process');

const CFG = {
  db: process.env.DATABASE_URL || (fs.existsSync('/etc/janka/db.env') ? fs.readFileSync('/etc/janka/db.env', 'utf8').split('=').slice(1).join('=').trim() : ''),
  gs: process.env.JANKA_GS || path.join(__dirname, 'pravki-apps-script.gs'),
  repo: process.env.JANKA_REPO || '/srv/janka/repo',
  sa: process.env.JANKA_SA || '/etc/janka/sa.json',
  proba: process.env.JANKA_REZHIM === 'proba' || process.env.JANKA_REZHIM === 'pauza',
  fs: process.env.JANKA_FS === 'baza',   /* письма, воспоминания, dedichy — из своей базы (fs.js), а не из Firestore */
  pravki: '1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g',
  project: 'janka-9fc86',
};

/* ---------- база: psql синхронно (скрипт Google синхронный) ---------- */
function psql(sql) {
  return cp.execFileSync('psql', [CFG.db, '-X', '-q', '-At', '-v', 'ON_ERROR_STOP=1'], { input: sql, encoding: 'utf8', maxBuffer: 1 << 30 });
}
function lit(s) {   /* строка SQL в долларовых кавычках с меткой, которой нет в тексте */
  s = String(s); let t; do { t = 'j' + crypto.randomBytes(6).toString('hex'); } while (s.includes('$' + t + '$'));
  return '$' + t + '$' + s + '$' + t + '$';
}

/* ---------- время ----------
   Две зоны, как в Google: таблица правок живёт по времени America/Los_Angeles (в нём зеркало хранит даты строкой,
   в нём же скрипт пишет новые даты), а сам скрипт — по поясу проекта Apps Script (Центральная Европа, язык nl):
   от него зависит только String(дата) — процесс запущен с TZ=Europe/Amsterdam, подпись пояса — по-нидерландски. */
const SHEET_TZ = process.env.JANKA_SHEET_TZ || 'America/Los_Angeles';
const ISO = /^(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)(?:\.(\d{1,6}))?$/;
const isDate = (v) => Object.prototype.toString.call(v) === '[object Date]';
const p2 = (n, w = 2) => String(n).padStart(w, '0');
const zfmt = {};
function wall(ms, tz) {   /* части времени в поясе tz */
  const f = zfmt[tz] || (zfmt[tz] = new Intl.DateTimeFormat('en-US', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' }));
  const o = {}; f.formatToParts(new Date(ms)).forEach((p) => { o[p.type] = +p.value; }); o.hour %= 24; return o;
}
function offsetMs(ms, tz) { const w = wall(ms, tz); return Date.UTC(w.year, w.month - 1, w.day, w.hour, w.minute, w.second) - Math.floor(ms / 1000) * 1000; }
function zonedMs(y, mo, d, h, mi, s, msec, tz) {   /* стенное время пояса → миллисекунды */
  const guess = Date.UTC(y, mo, d, h, mi, s, msec); let t = guess - offsetMs(guess, tz); t = guess - offsetMs(t, tz); return t;
}
const MS_CACHE = new Map();   /* строка даты → мс: перевод поясов дорогой, а даты в листах повторяются от запроса к запросу */
function cellMs(s) {
  if (typeof s !== 'string' || s.length < 19 || s[10] !== 'T') return null;
  const hit = MS_CACHE.get(s); if (hit !== undefined) return hit;
  const v = cellMs0(s); if (MS_CACHE.size > 500000) MS_CACHE.clear(); MS_CACHE.set(s, v); return v;
}
function cellMs0(s) {
  const m = ISO.exec(s); if (!m) return null;
  const ms = m[7] ? Math.round(+('0.' + m[7]) * 1000) : 0;
  return zonedMs(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +m[6], ms, SHEET_TZ);
}
function dateCell(d) {
  const t = d.getTime(); if (isNaN(t)) return '';
  const w = wall(t, SHEET_TZ), msec = ((t % 1000) + 1000) % 1000;
  const s = `${p2(w.year, 4)}-${p2(w.month)}-${p2(w.day)}T${p2(w.hour)}:${p2(w.minute)}:${p2(w.second)}`;
  return msec ? s + '.' + p2(msec, 3) : s;
}
function displayDate(ms) { const w = wall(ms, SHEET_TZ); return `${w.month}/${w.day}/${w.year} ${w.hour}:${p2(w.minute)}:${p2(w.second)}`; }
/* String(дата) как в Apps Script: «Fri Jan 02 2026 09:00:00 GMT+0100 (Midden-Europese standaardtijd)» */
const TZ_NAME = new Intl.DateTimeFormat('nl', { timeZoneName: 'long' });
function gasDateString() {
  const t = this.getTime(); if (isNaN(t)) return 'Invalid Date';
  const base = Date.prototype.toString.call(new Date(t)).replace(/ \(.*\)$/, '');
  const nm = (TZ_NAME.formatToParts(new Date(t)).find((p) => p.type === 'timeZoneName') || {}).value || '';
  return base + (nm ? ' (' + nm + ')' : '');
}

/* ---------- листы ---------- */
const store = new Map();   // источник → { ver, listy: Map(имя → данные листа) }
const autoName = (k, i) => k === '_' + (i + 1);
function dispOf(kol) {
  return kol.map((k, i) => { if (autoName(k, i)) return ''; const m = /^(.*) \((\d+)\)$/.exec(k); return m && kol.slice(0, i).includes(m[1]) ? m[1] : k; });
}
let VERS = { t: 0, v: null };
function versions(fresh) {   /* версии листов в базе; чаще раза в 2 с не спрашиваем (пишет в базу только этот процесс) */
  if (!fresh && VERS.v && Date.now() - VERS.t < 2000) return VERS.v;
  VERS = { t: Date.now(), v: versions0() }; return VERS.v;
}
function versions0() {
  const out = psql("SELECT coalesce(json_object_agg(istochnik, v), '{}') FROM (SELECT istochnik, max(imported_at)::text v FROM listy GROUP BY istochnik) x;").trim();
  return JSON.parse(out || '{}');
}
function loadSource(ist) {
  const sql = `SELECT coalesce(json_object_agg(l.list, json_build_object('k', l.kolonki,
      'max', (SELECT coalesce(max(nomer), 0) FROM stroki s WHERE s.istochnik = l.istochnik AND s.list = l.list),
      'r', (SELECT coalesce(json_agg(json_build_array(nomer, dannye) ORDER BY nomer), '[]') FROM stroki s WHERE s.istochnik = l.istochnik AND s.list = l.list AND removed_at IS NULL))), '{}')
    FROM listy l WHERE l.istochnik = ${lit(ist)};`;
  const j = JSON.parse(psql(sql).trim() || '{}'), listy = new Map();
  Object.keys(j).forEach((name) => {
    const x = j[name], kol = x.k.slice();
    listy.set(name, { ist, name, kol, disp: dispOf(kol), max: x.max, rows: x.r.map(([n, d]) => ({ n, v: kol.map((k) => (d[k] == null ? '' : String(d[k]))) })) });
  });
  return listy;
}
function source(ist, ver) {
  let s = store.get(ist);
  if (!s || (ver !== undefined && s.ver !== ver)) { s = { ver, listy: loadSource(ist) }; store.set(ist, s); }
  return s;
}

/* один запрос: что изменено (для записи в базу одной транзакцией) */
class Req {
  constructor(D, vers) { this.D = D; this.vers = vers; this.touched = new Map(); this.pochta = []; this.log = []; this.uid = ''; }
  sheetData(ist, name) { return source(ist, this.vers[ist]).listy.get(name) || null; }
  mark(data, row, kind) {
    let t = this.touched.get(data); if (!t) { t = { add: new Set(), upd: new Set(), del: new Set(), kol: false }; this.touched.set(data, t); }
    if (kind === 'kol') t.kol = true;
    else if (kind === 'add') t.add.add(row);
    else if (kind === 'del') { if (t.add.has(row)) t.add.delete(row); else { t.upd.delete(row); t.del.add(row.n); } }
    else if (!t.add.has(row)) t.upd.add(row);
  }
  changes() {
    const listy = [];
    this.touched.forEach((t, d) => {
      const obj = (row) => { const o = {}; d.kol.forEach((k, i) => { o[k] = row.v[i] == null ? '' : row.v[i]; }); return o; };
      listy.push({ ist: d.ist, list: d.name, kolonki: d.kol, add: [...t.add].map((r) => ({ n: r.n, d: obj(r) })), upd: [...t.upd].map((r) => ({ n: r.n, d: obj(r) })), del: [...t.del] });
    });
    return listy;
  }
}

function toCell(v) {
  if (v == null) return '';
  if (isDate(v)) return dateCell(v);
  if (typeof v === 'boolean') return v ? 'TRUE' : 'FALSE';
  if (typeof v === 'number') return isFinite(v) ? String(v) : '#NUM!';
  const s = String(v);
  return s[0] === "'" ? s.slice(1) : s;   /* апостроф в начале — «записать как текст», в ячейку не попадает */
}

class Range {
  constructor(sh, r, c, nr, nc) { this.sh = sh; this.r = r; this.c = c; this.nr = nr; this.nc = nc; }
  getRow() { return this.r; } getColumn() { return this.c; } getNumRows() { return this.nr; } getNumColumns() { return this.nc; }
  raw(i, j) { return this.sh._get(this.r + i, this.c + j); }
  getValues() {
    const D = this.sh.req.D, out = [];
    for (let i = 0; i < this.nr; i++) { const row = []; for (let j = 0; j < this.nc; j++) { const v = this.raw(i, j), ms = this.r + i > 1 ? cellMs(v) : null; row.push(ms != null ? new D(ms) : v); } out.push(row); }
    return out;
  }
  getDisplayValues() {
    const out = [];
    for (let i = 0; i < this.nr; i++) { const row = []; for (let j = 0; j < this.nc; j++) { const v = this.raw(i, j), ms = this.r + i > 1 ? cellMs(v) : null; row.push(ms != null ? displayDate(ms) : v); } out.push(row); }
    return out;
  }
  getValue() { return this.getValues()[0][0]; }
  getDisplayValue() { return this.getDisplayValues()[0][0]; }
  setValues(vals) {
    if (!Array.isArray(vals) || vals.length !== this.nr || vals.some((x) => !Array.isArray(x) || x.length !== this.nc))
      throw new Error(`The number of rows or columns in the data does not match the range (${this.nr}×${this.nc})`);
    for (let i = 0; i < this.nr; i++) for (let j = 0; j < this.nc; j++) this.sh._set(this.r + i, this.c + j, vals[i][j]);
    return this;
  }
  setValue(v) { for (let i = 0; i < this.nr; i++) for (let j = 0; j < this.nc; j++) this.sh._set(this.r + i, this.c + j, v); return this; }
  createTextFinder(text) {
    const self = this, f = { entire: false, cs: false, used: false,
      matchEntireCell(b) { f.entire = !!b; return f; }, matchCase(b) { f.cs = !!b; return f; },
      findNext() {
        if (f.used) return null; f.used = true;   /* скрипт зовёт один раз */
        const want = f.cs ? String(text) : String(text).toLowerCase(), dv = self.getDisplayValues();
        for (let i = 0; i < self.nr; i++) for (let j = 0; j < self.nc; j++) {
          const v = f.cs ? dv[i][j] : dv[i][j].toLowerCase();
          if (f.entire ? v === want : v.includes(want)) return new Range(self.sh, self.r + i, self.c + j, 1, 1);
        }
        return null;
      } };
    return f;
  }
}

class Sheet {
  constructor(data, req) { this.d = data; this.req = req; }
  getName() { return this.d.name; }
  getLastRow() { return this.d.rows.length ? this.d.rows.length + 1 : (this.d.disp.some(Boolean) ? 1 : 0); }
  getLastColumn() { let n = this.d.kol.length; while (n > 0 && !this.d.disp[n - 1] && !this.d.rows.some((r) => r.v[n - 1])) n--; return n; }
  getMaxRows() { return Math.max(this.getLastRow(), 1000); } getMaxColumns() { return Math.max(this.d.kol.length, 26); }
  getDataRange() { return new Range(this, 1, 1, Math.max(this.getLastRow(), 1), Math.max(this.getLastColumn(), 1)); }
  getRange(r, c, nr, nc) {
    if (typeof r === 'string') throw new Error('A1-адреса не поддержаны');
    r = +r; c = +c; nr = nr == null ? 1 : +nr; nc = nc == null ? 1 : +nc;
    if (!(r >= 1 && c >= 1 && nr >= 1 && nc >= 1)) throw new Error('The coordinates of the range are outside the dimensions of the sheet.');
    return new Range(this, r, c, nr, nc);
  }
  appendRow(vals) { const r = this.getLastRow() + 1; this.getRange(r, 1, 1, vals.length).setValues([vals]); return this; }
  deleteRow(r) {
    if (r === 1) { this.d.kol = this.d.kol.map((k, i) => '_' + (i + 1)); this.d.disp = dispOf(this.d.kol); this.req.mark(this.d, null, 'kol'); return; }
    const row = this.d.rows[r - 2]; if (!row) return;
    this.d.rows.splice(r - 2, 1); this.req.mark(this.d, row, 'del');
  }
  setFrozenRows() { return this; } setFrozenColumns() { return this; }
  _get(r, c) {
    if (r === 1) return this.d.disp[c - 1] || '';
    const row = this.d.rows[r - 2]; return row ? (row.v[c - 1] == null ? '' : row.v[c - 1]) : '';
  }
  _width(c) {
    const d = this.d; let grew = false;
    while (d.kol.length < c) { d.kol.push('_' + (d.kol.length + 1)); d.disp.push(''); grew = true; }
    if (grew) this.req.mark(d, null, 'kol');
  }
  _set(r, c, v) {
    const d = this.d, s = toCell(v); this._width(c);
    if (r === 1) {   /* заголовок: имя колонки в базе — уникальное */
      let name = s || '_' + c, k = 2; while (d.kol.some((x, i) => x === name && i !== c - 1)) name = s + ' (' + k++ + ')';
      if (d.kol[c - 1] !== name) {
        const old = d.kol[c - 1]; d.kol[c - 1] = name; d.disp = dispOf(d.kol); this.req.mark(d, null, 'kol');
        d.rows.forEach((row) => this.req.mark(d, row, 'upd'));   /* ключ колонки в строках сменился */
        void old;
      }
      return;
    }
    while (d.rows.length < r - 1) { const row = { n: ++d.max, v: d.kol.map(() => '') }; d.rows.push(row); this.req.mark(d, row, 'add'); }
    const row = d.rows[r - 2];
    while (row.v.length < d.kol.length) row.v.push('');
    if (row.v[c - 1] === s) return;
    row.v[c - 1] = s; this.req.mark(d, row, 'upd');
  }
}

class Spreadsheet {
  constructor(id, req) { this.id = id; this.req = req; }
  getId() { return this.id; }
  getUrl() { return `https://docs.google.com/spreadsheets/d/${this.id}/edit`; }
  getSheetByName(name) { const d = this.req.sheetData(this.id, String(name)); return d ? new Sheet(d, this.req) : null; }
  getSheets() { return [...source(this.id, this.req.vers[this.id]).listy.values()].map((d) => new Sheet(d, this.req)); }
  insertSheet(name) {
    name = String(name); const s = source(this.id, this.req.vers[this.id]);
    if (s.listy.has(name)) throw new Error(`A sheet with the name "${name}" already exists.`);
    const d = { ist: this.id, name, kol: [], disp: [], max: 0, rows: [] }; s.listy.set(name, d); this.req.mark(d, null, 'kol');
    return new Sheet(d, this.req);
  }
}

/* ---------- сеть ---------- */
const SITE = /^https:\/\/(?:jankaby\.com|www\.jankaby\.com|artemray\.github\.io\/Janka)\/([^?#]*)/;
function siteFile(m) {
  let rel; try { rel = decodeURIComponent(m[1]); } catch (e) { return resp(404, 'bad path'); }
  const p = path.resolve(CFG.repo, rel);
  if (!p.startsWith(path.resolve(CFG.repo) + path.sep) || !fs.existsSync(p) || !fs.statSync(p).isFile()) return resp(404, 'Not Found');
  return resp(200, fs.readFileSync(p, 'utf8'));
}
function resp(code, text, headers) {
  return { getResponseCode: () => code, getContentText: () => text, getContent: () => [...Buffer.from(text)], getHeaders: () => headers || {}, getAllHeaders: () => headers || {} };
}
function curl(url, p) {
  p = p || {};
  const method = String(p.method || (p.payload != null ? 'post' : 'get')).toUpperCase();
  const args = ['-sS', '-X', method, '--max-time', '60', '-w', '\n%{http_code}'];
  const h = Object.assign({}, p.headers || {}); if (p.contentType) h['Content-Type'] = p.contentType;
  Object.keys(h).forEach((k) => args.push('-H', k + ': ' + h[k]));
  let input;
  if (p.payload != null) { input = typeof p.payload === 'string' ? p.payload : Object.keys(p.payload).map((k) => encodeURIComponent(k) + '=' + encodeURIComponent(p.payload[k])).join('&'); args.push('--data-binary', '@-'); }
  args.push(url);
  let out; try { out = cp.execFileSync('curl', args, { input: input || '', encoding: 'utf8', maxBuffer: 1 << 28 }); }
  catch (e) { if (p.muteHttpExceptions) return resp(0, String(e.message).slice(0, 300)); throw new Error('Exception: ' + String(e.message).slice(0, 200)); }
  const i = out.lastIndexOf('\n'), code = +out.slice(i + 1), text = out.slice(0, i);
  if (code >= 400 && !p.muteHttpExceptions) throw new Error(`Request failed for ${url.split('?')[0]} returned code ${code}. Truncated server response: ${text.slice(0, 200)}`);
  return resp(code, text);
}
/* в пробе — ничего не менять в Firestore и Firebase Auth */
function sideEffect(url, p) {
  const m = String((p && p.method) || 'get').toLowerCase();
  if (/firestore\.googleapis\.com/.test(url)) return m === 'patch' || m === 'delete' || (m === 'post' && !/:runQuery/.test(url));
  if (/identitytoolkit\.googleapis\.com/.test(url)) return !/accounts:lookup/.test(url);
  return m !== 'get';
}

/* проверка ID-токена Firebase (вместо accounts:lookup с ключом сайта): подпись Google, проект, срок */
let certs = { t: 0, keys: {} };
function firebaseCerts(kid) {
  const fresh = Date.now() - certs.t < 3600e3 && Object.keys(certs.keys).length;
  if (fresh && (!kid || certs.keys[kid] || Date.now() - certs.t < 60e3)) return certs.keys;   /* новый ключ Google — перечитать сразу (04.12.2026) */
  const r = curl('https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com', { muteHttpExceptions: true });
  if (r.getResponseCode() === 200) certs = { t: Date.now(), keys: JSON.parse(r.getContentText()) };
  return certs.keys;
}
const b64u = (s) => Buffer.from(String(s).replace(/-/g, '+').replace(/_/g, '/'), 'base64');
function verifyIdToken(tok) {
  const parts = String(tok || '').split('.'); if (parts.length !== 3) return null;
  let h, c; try { h = JSON.parse(b64u(parts[0])); c = JSON.parse(b64u(parts[1])); } catch (e) { return null; }
  const cert = h.alg === 'RS256' && firebaseCerts(h.kid)[h.kid]; if (!cert) return null;
  const ok = crypto.createVerify('RSA-SHA256').update(parts[0] + '.' + parts[1]).verify(cert, b64u(parts[2]));
  const now = Date.now() / 1000;
  if (!ok || c.aud !== CFG.project || c.iss !== 'https://securetoken.google.com/' + CFG.project || !c.sub || c.exp < now || c.iat > now + 300) return null;
  return c;
}
/* проба: вход от имени любого человека для проверки записи — только в базе-копии и только с ключом пробы с сервера */
const PROBA_KEY = CFG.proba ? (process.env.JANKA_PROBA_KEY || (fs.existsSync('/etc/janka/proba.key') ? fs.readFileSync('/etc/janka/proba.key', 'utf8').trim() : '')) : '';
/* повтор запроса из журнала (povtor.js, только внутри процесса, не по сети): разовый ключ на одного человека */
const POVTOR = new Map();
function lookup(req, payload) {
  let tok = ''; try { tok = JSON.parse(payload).idToken; } catch (e) {}
  const pv = /^povtor:([A-Za-z0-9]{6,40}):([0-9a-f]{32})$/.exec(String(tok || ''));
  if (pv && POVTOR.get(pv[2]) === pv[1]) {
    req.uid = pv[1];
    return resp(200, JSON.stringify({ users: [{ localId: pv[1], email: POVTOR.get(pv[2] + ':email') || '', emailVerified: true, displayName: POVTOR.get(pv[2] + ':name') || '' }] }));
  }
  const pm = /^proba:([A-Za-z0-9]{6,40}):(.+)$/.exec(String(tok || ''));
  if (pm && PROBA_KEY.length >= 16 && pm[2] === PROBA_KEY) {
    req.uid = pm[1];
    return resp(200, JSON.stringify({ users: [{ localId: pm[1], email: pm[1].toLowerCase() + '@proba.invalid', emailVerified: true, displayName: 'Проба ' + pm[1].slice(0, 6) }] }));
  }
  const c = verifyIdToken(tok); if (!c) return resp(400, '{"error":{"message":"INVALID_ID_TOKEN"}}');
  req.uid = c.user_id || c.sub;
  return resp(200, JSON.stringify({ users: [{ localId: c.user_id || c.sub, email: c.email || '', emailVerified: !!c.email_verified, displayName: c.name || '' }] }));
}

/* токен робота janka-server для Firestore и Firebase Auth (вместо ScriptApp.getOAuthToken) */
let oauth = { t: 0, tok: '' };
function robotToken() {
  if (Date.now() < oauth.t && oauth.tok) return oauth.tok;
  const k = JSON.parse(fs.readFileSync(CFG.sa, 'utf8')), now = Math.floor(Date.now() / 1000);
  const enc = (o) => Buffer.from(JSON.stringify(o)).toString('base64url');
  const body = enc({ alg: 'RS256', typ: 'JWT' }) + '.' + enc({ iss: k.client_email, aud: 'https://oauth2.googleapis.com/token', iat: now, exp: now + 3600,
    scope: 'https://www.googleapis.com/auth/cloud-platform https://www.googleapis.com/auth/datastore https://www.googleapis.com/auth/firebase https://www.googleapis.com/auth/identitytoolkit https://www.googleapis.com/auth/userinfo.email' });
  const jwt = body + '.' + crypto.createSign('RSA-SHA256').update(body).sign(k.private_key).toString('base64url');
  const r = curl('https://oauth2.googleapis.com/token', { method: 'post', contentType: 'application/x-www-form-urlencoded', payload: 'grant_type=urn%3Aietf%3Aparams%3Aoauth%3Agrant-type%3Ajwt-bearer&assertion=' + jwt });
  oauth = { t: Date.now() + 3000e3, tok: JSON.parse(r.getContentText()).access_token };
  return oauth.tok;
}

/* вход для писем и воспоминаний — тот же токен Firebase; в пробе ещё «proba:<UID>:<ключ>» (подтверждённая почта) */
const FS = require('./fs')(psql, lit, (t) => {
  const pm = /^proba:([A-Za-z0-9]{6,40}):(.+)$/.exec(String(t || ''));
  if (pm) return CFG.proba && PROBA_KEY.length >= 16 && pm[2] === PROBA_KEY ? { user_id: pm[1], sub: pm[1], email_verified: true, name: 'Проба ' + pm[1].slice(0, 6) } : null;
  return verifyIdToken(t);
});

/* ---------- CacheService: память процесса ---------- */
const memCache = new Map();
const cacheSvc = {
  get(k) { const x = memCache.get(String(k)); if (!x) return null; if (x.exp < Date.now()) { memCache.delete(String(k)); return null; } return x.v; },
  put(k, v, ttl) {
    v = String(v); if (Buffer.byteLength(v) > 100 * 1024) throw new Error('Argument too large: value');
    ttl = Math.min(Math.max(+ttl || 600, 1), 21600); memCache.set(String(k), { v, exp: Date.now() + ttl * 1000 });
  },
  remove(k) { memCache.delete(String(k)); },
  getAll(keys) { const o = {}; (keys || []).forEach((k) => { const v = cacheSvc.get(k); if (v !== null) o[k] = v; }); return o; },
  putAll(obj, ttl) { Object.keys(obj || {}).forEach((k) => cacheSvc.put(k, obj[k], ttl)); },
  removeAll(keys) { (keys || []).forEach((k) => cacheSvc.remove(k)); },
};

/* ---------- Utilities.formatDate (шаблоны Java SimpleDateFormat, которые нужны скрипту) ---------- */
const FD_CACHE = new Map();   /* одна и та же дата в одном поясе и шаблоне — один раз («Управление» форматирует ~12 000 дат) */
function formatDate(d, tz, fmt) {
  if (!isDate(d) || isNaN(d.getTime())) throw new Error('Invalid argument: date');
  const key = d.getTime() + '|' + tz + '|' + fmt, hit = FD_CACHE.get(key); if (hit !== undefined) return hit;
  const v = formatDate0(d, tz, fmt); if (FD_CACHE.size > 300000) FD_CACHE.clear(); FD_CACHE.set(key, v); return v;
}
function formatDate0(d, tz, fmt) {
  tz = tz === 'GMT' || tz === 'UTC' ? 'UTC' : String(tz);
  if (tz === 'UTC' && fmt === 'yyyy-MM-dd') return `${p2(d.getUTCFullYear(), 4)}-${p2(d.getUTCMonth() + 1)}-${p2(d.getUTCDate())}`;   /* частый случай — без Intl */
  const parts = {}; new Intl.DateTimeFormat('en-US', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' })
    .formatToParts(d).forEach((p) => { parts[p.type] = p.value; });
  const loc = Date.UTC(+parts.year, +parts.month - 1, +parts.day, +parts.hour % 24, +parts.minute, +parts.second), off = Math.round((loc - Math.floor(d.getTime() / 1000) * 1000) / 60000);
  const X = (n) => (off === 0 ? 'Z' : (off > 0 ? '+' : '-') + p2(Math.floor(Math.abs(off) / 60)) + (n >= 3 ? ':' : '') + (n >= 2 ? p2(Math.abs(off) % 60) : ''));
  const map = { yyyy: parts.year, yy: parts.year.slice(2), MM: parts.month, M: String(+parts.month), dd: parts.day, d: String(+parts.day), HH: p2(+parts.hour % 24), H: String(+parts.hour % 24),
    mm: parts.minute, ss: parts.second, SSS: p2(d.getMilliseconds(), 3) };
  let out = '', i = 0;
  while (i < fmt.length) {
    const ch = fmt[i];
    if (ch === "'") { const j = fmt.indexOf("'", i + 1); if (j === i + 1) { out += "'"; i += 2; continue; } out += fmt.slice(i + 1, j < 0 ? fmt.length : j); i = j < 0 ? fmt.length : j + 1; continue; }
    if (/[A-Za-z]/.test(ch)) { let j = i; while (fmt[j] === ch) j++; const tok = fmt.slice(i, j);
      if (ch === 'X') out += X(tok.length); else if (map[tok] != null) out += map[tok]; else throw new Error('formatDate: шаблон ' + tok + ' не поддержан');
      i = j; continue; }
    out += ch; i++;
  }
  return out;
}
const DIG = { MD5: 'md5', SHA_1: 'sha1', SHA_256: 'sha256', SHA_384: 'sha384', SHA_512: 'sha512' };
const signed = (buf) => [...buf].map((b) => (b > 127 ? b - 256 : b));
const utilities = {
  formatDate, getUuid: () => crypto.randomUUID(), DigestAlgorithm: DIG, Charset: { UTF_8: 'utf8' },
  computeDigest(alg, s) { return signed(crypto.createHash(alg).update(typeof s === 'string' ? Buffer.from(s, 'utf8') : Buffer.from(s.map((b) => b & 255))).digest()); },
  base64Encode(x) { return (typeof x === 'string' ? Buffer.from(x, 'utf8') : Buffer.from(x.map((b) => b & 255))).toString('base64'); },
  sleep(ms) { Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms); },
};

/* ---------- один запрос ---------- */
const GS = new vm.Script(fs.readFileSync(CFG.gs, 'utf8') + '\n;this.__doPost = doPost;', { filename: 'pravki-apps-script.gs' });

function services(req) {
  const fetch = (url, p) => {
    url = String(url); p = p || {};
    const m = SITE.exec(url); if (m) return siteFile(m);
    if (/^https:\/\/identitytoolkit\.googleapis\.com\/v1\/accounts:lookup\?key=/.test(url)) return lookup(req, p.payload);
    if (CFG.fs && /^https:\/\/firestore\.googleapis\.com\//.test(url)) {   /* Firestore → своя база (те же правила) */
      const b = /^Bearer (.+)$/.exec((p.headers || {}).Authorization || ''), x = FS.rest(url, p, !!(b && oauth.tok && b[1] === oauth.tok));
      if (x.code >= 400 && !p.muteHttpExceptions) throw new Error(`Request failed for ${url.split('?')[0]} returned code ${x.code}`);
      return resp(x.code, x.text);
    }
    if (CFG.proba && sideEffect(url, p)) { req.log.push('проба: пропущен запрос ' + String(p.method || 'post').toUpperCase() + ' ' + url.split('?')[0]); return resp(200, '{}'); }
    return curl(url, p);
  };
  const con = { log: (...a) => req.log.push(a.map(String).join(' ')), info: (...a) => con.log(...a), warn: (...a) => con.log('warn:', ...a), error: (...a) => con.log('error:', ...a) };
  const lock = { waitLock() {}, tryLock() { return true; }, releaseLock() {}, hasLock() { return true; } };
  return {
    console: con, Logger: { log: (...a) => con.log(...a) },
    SpreadsheetApp: { getActive: () => new Spreadsheet(CFG.pravki, req), getActiveSpreadsheet: () => new Spreadsheet(CFG.pravki, req),
      openById(id) { id = String(id); if (!(id in req.vers)) throw new Error('Unexpected error while getting the method or property openById on object SpreadsheetApp.'); return new Spreadsheet(id, req); } },
    CacheService: { getScriptCache: () => cacheSvc, getUserCache: () => cacheSvc, getDocumentCache: () => cacheSvc },
    LockService: { getScriptLock: () => lock, getDocumentLock: () => lock, getUserLock: () => lock },
    MailApp: { sendEmail(a, b, c) { const o = typeof a === 'object' ? a : { to: a, subject: b, body: c }; req.pochta.push({ komu: String(o.to), ot: String(o.name || ''), tema: String(o.subject || ''), tekst: String(o.body || '') }); },
      getRemainingDailyQuota: () => 100 },
    UrlFetchApp: { fetch, fetchAll: (list) => list.map((x) => fetch(x.url, x)) },
    ScriptApp: { getOAuthToken: robotToken },
    Utilities: utilities,
    ContentService: { MimeType: { JSON: 'application/json', TEXT: 'text/plain' }, createTextOutput: (s) => { const o = { s: String(s), getContent: () => o.s, setMimeType: () => o }; return o; } },
  };
}

const PRIVATE = /^(token|idToken)$/;
/* журнал чтения: пачкой раз в 5 с отдельным процессом psql (не держит запросы) */
let ZH = [], zhTimer = null;
function zhBuffer(zh) {
  ZH.push(zh); if (zhTimer) return;
  zhTimer = setTimeout(() => {
    const batch = ZH; ZH = []; zhTimer = null;
    const vals = batch.map((z) => `(${lit(z.action)}, ${lit(z.uid)}, ${+z.ms || 0}, ${lit(JSON.stringify(z.zapros))}::jsonb, ${lit(JSON.stringify(z.otvet))}::jsonb, ${lit(z.log)}, 'gotovo')`).join(',\n');
    const p = cp.spawn('psql', [CFG.db, '-X', '-q'], { stdio: ['pipe', 'ignore', 'inherit'] });
    p.stdin.end(`INSERT INTO zapis_zhurnal (action, uid, ms, zapros, otvet, zhurnal, status) VALUES ${vals};`);
  }, 5000);
}
const PAUZA = () => { try { return fs.readFileSync('/etc/janka/zapis-rezhim', 'utf8').trim() === 'pauza'; } catch (e) { return false; } };
let DELETE_ME = null, OPER = null;
function run(body) {
  if (PAUZA()) return JSON.stringify({ ok: false, err: 'server', msg: 'Идёт переезд сайта на свой сервер — около 15 минут. Попробуйте чуть позже: ничего не потеряется.' });
  /* удаление аккаунта — своим кодом (udalenie.js, 04.12.2026): обезличивание и в истории, вход Firebase */
  let d0 = null; try { d0 = JSON.parse(body); } catch (e) {}
  if (d0 && d0.action === 'deleteMe') {
    DELETE_ME = DELETE_ME || require('./udalenie')({ psql, lit, verifyIdToken, robotToken, curl, CFG, memCache, store, sideEffectOff: CFG.proba });
    try { return JSON.stringify(DELETE_ME(d0)); } catch (e) { console.error('deleteMe:', String(e && e.message || e).slice(0, 200).replace(/\S+@\S+/g, '•@•')); return JSON.stringify({ ok: false, err: 'server' }); }
  }
  if (d0 && d0.action === 'operacii') {   /* что сервер провёл сам после загрузок (operacii.js) — только великому князю */
    const c = verifyIdToken(d0.token), uid = c && (c.user_id || c.sub);
    OPER = OPER || require('./operacii')({ psql, lit, runAs, CFG });
    if (!uid || !/^великий князь/.test(OPER.rank(uid))) return JSON.stringify({ ok: false, err: 'forbidden' });
    return JSON.stringify({ ok: true, list: OPER.spisok() });
  }
  const t0 = Date.now(), vers = versions(), ctx = vm.createContext({});
  const D = vm.runInContext('Date', ctx), req = new Req(D, vers);
  D.prototype.toString = gasDateString;
  Object.assign(ctx, services(req));
  let text, d = {};
  try { d = JSON.parse(body); } catch (e) {}
  if (d && d.token) {   /* кто прислал — для журнала (скрипт сам проверяет вход и может взять его из кэша) */
    const pm = /^proba:([A-Za-z0-9]{6,40}):(.+)$/.exec(String(d.token));
    const pv = /^povtor:([A-Za-z0-9]{6,40}):([0-9a-f]{32})$/.exec(String(d.token));
    if (pv) { if (POVTOR.get(pv[2]) === pv[1]) req.uid = pv[1]; }
    else if (pm) { if (PROBA_KEY.length >= 16 && pm[2] === PROBA_KEY) req.uid = pm[1]; }
    else { const c = verifyIdToken(d.token); if (c) req.uid = c.user_id || c.sub; }
  }
  /* журнал: запрос сохраняется ДО обработки (без токена, с проверенным UID) — при сбое его можно обработать заново */
  const zapros = {}; Object.keys(d && typeof d === 'object' ? d : {}).forEach((k) => { zapros[k] = PRIVATE.test(k) ? '•' : d[k]; });
  if (!d || typeof d !== 'object') zapros.raw = String(body).slice(0, 2000);
  const READ = /^(owners|person|vesti|okrecs|rating|queue|appointInfo|admin|sverka)$/.test(String((d && d.action) || ''));
  let zid = '';
  if (!READ) try { zid = psql(`INSERT INTO zapis_zhurnal (action, uid, zapros, status) VALUES (${lit(String((d && d.action) || 'edit'))}, ${lit(req.uid)}, ${lit(JSON.stringify(zapros))}::jsonb, 'prinjat') RETURNING id;`).trim(); }
  catch (e) { console.error('журнал', e.message); return JSON.stringify({ ok: false, err: 'server', msg: 'журнал недоступен' }); }
  try { GS.runInContext(ctx, { timeout: 300000 }); text = ctx.__doPost({ postData: { contents: body, type: 'text/plain', length: body.length }, parameter: {}, parameters: {} }).getContent(); }
  catch (e) { text = JSON.stringify({ ok: false, err: 'server', msg: String(e && e.message || e).slice(0, 300) }); req.log.push('error: ' + (e && e.stack || e)); }
  const listy = req.changes();
  let otvet; try { otvet = JSON.parse(text); } catch (e) { otvet = { raw: text.slice(0, 1000) }; }
  const wrote = listy.length || req.pochta.length;
  const zh = { id: zid, action: String((d && d.action) || 'edit'), uid: req.uid, ms: Date.now() - t0, zapros,
    otvet: wrote ? (text.length < 300000 ? otvet : { ok: otvet.ok, err: otvet.err, dlina: text.length }) : { ok: otvet.ok, err: otvet.err },
    izmeneno: listy.map((l) => ({ ist: l.ist === CFG.pravki ? 'правки' : l.ist, list: l.list, add: l.add.length, upd: l.upd.length, del: l.del.length })), log: req.log.join('\n').slice(0, 20000) };
  if (READ && !wrote) { zhBuffer(zh); return text; }   /* чтение без записи — в журнал пачкой, не задерживая ответ */
  try {
    psql(`SELECT zapis_primenit(${lit(JSON.stringify({ listy, pochta: req.pochta, zh }))}::jsonb);`);
    if (listy.length) { const v = versions(true); listy.forEach((l) => { const s = store.get(l.ist); if (s) s.ver = v[l.ist]; }); }
  } catch (e) {
    listy.forEach((l) => store.delete(l.ist));   /* запись не прошла — память к базе: перечитать */
    console.error('zapis_primenit', e.message);
    try { psql(`UPDATE zapis_zhurnal SET status = 'oshibka_zapisi', zhurnal = ${lit(String(e.message).slice(0, 2000))} WHERE id = ${+zid || 0};`); } catch (e2) {}
    return JSON.stringify({ ok: false, err: 'server', msg: 'запись в базу не удалась' });
  }
  return text;
}

/* повторить запрос от имени uid (имя и почта — из «Людей», как их отдал бы вход) */
function runAs(uid, zapros, name, email) {
  const n = crypto.randomBytes(16).toString('hex'); POVTOR.set(n, uid); POVTOR.set(n + ':name', name || ''); POVTOR.set(n + ':email', email || '');
  try { return run(JSON.stringify(Object.assign({}, zapros, { token: `povtor:${uid}:${n}` }))); }
  finally { POVTOR.delete(n); POVTOR.delete(n + ':name'); POVTOR.delete(n + ':email'); }
}

/* начисления и назначения после загрузок — сам сервер (operacii.js, 04.12.2026): обход раз в 3 минуты, в этом же процессе (один писатель) */
function operaciiObhod() { OPER = OPER || require('./operacii')({ psql, lit, runAs, CFG }); OPER.obhod(); }

module.exports = { run, runAs, FS, CFG, formatDate, verifyIdToken, psql, lit, store, memCache, operaciiObhod };
