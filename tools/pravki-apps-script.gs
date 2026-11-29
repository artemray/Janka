/* Сервер сайта «Янка | Janka» при таблице «Янка — правки посетителей»: правки, кошельки, доступ.
   Скрипт привязан к этой таблице (Extensions → Apps Script). Обновление кода: вставить, Save, затем
   Deploy → Manage deployments → ✎ (Edit) → Version: New version → Deploy (адрес …/exec не меняется).
   Основные таблицы приходов скрипт не трогает. Всё — только для вошедших на сайт с подтверждённой почтой.

   Сословия (лист «Люди», колонка F): «князь» (составитель) и «шляхтич» назначаются вручную. Владения дедича — колонка G («p:<приход>, v:<место>»).
   Правки князя (везде) и шляхтича (только там, где он дедич) скрипт вносит в таблицу записи сразу
   (лист, строка по ID, колонка по названию; только если в ячейке всё ещё «Было»), статус «внесено». Если внести
   нельзя (нет такого ID/колонки, значение уже другое) — правка остаётся «новой» с пояснением, как у всех.
   Остальные — «крестьянин», их правки идут на разбор.
   Листы: «Правки» (приём правок), «Операции» (ручные начисления/списания в грошах: деньги, материалы, работа),
   «Доступ» (покупки: «всё» до даты или «p:<храм>» / «v:<место>» навсегда), «Цены», «Люди» (кто заходил).
   Деньги сайта: 1 злотый = 30 грошей, 1 таллер = 8 злотых = 240 грошей.
   Баланс = внесённые правки × «за правку» + сумма «Операций» − сумма «Доступа». */
const API_KEY = 'AIzaSyCVMWVxnbK3tp2t93Sx1rJW3I_VGOvt8Po';   // ключ Firebase сайта (не секретный)
const PER_HOUR = 40;                                          // не больше 40 правок в час от одного человека

function doPost(e) {
  try {
    const d = JSON.parse(e.postData.contents);
    if (d.action === 'owners') return out(owners());                       // кто дедич какой деревни или храма — открыто, без входа
    const u = checkUser(d.token);
    if (!u) return out({ ok: false, err: 'auth' });
    const act = d.action || 'edit';
    if (act === 'edit') return out(addEdit(d, u));
    if (act === 'me') { seen(u); return out(me(u)); }
    if (act === 'buy') return out(buy(d, u));
    if (act === 'notify') return out(notify(d, u));
    if (act === 'admin' || act === 'setRank' || act === 'credit' || act === 'setLands') {          // «Управление» — только князь
      if (rank(u.localId) !== 'князь') return out({ ok: false, err: 'forbidden' });
      if (act === 'setRank') return out(setRank(d));
      if (act === 'credit') return out(credit(d, u));
      if (act === 'setLands') return out(setLands(d));
      return out(admin());
    }
    return out({ ok: false, err: 'action' });
  } catch (err) { return out({ ok: false, err: 'server' }); }
}

const ss = () => SpreadsheetApp.getActive();
const rows = (name) => { const sh = ss().getSheetByName(name); const v = sh.getDataRange().getValues(); return v.slice(1); };
const s = (v, m) => String(v == null ? '' : v).slice(0, m);
const safe = (r) => r.map((v) => (typeof v === 'string' && /^[=+\-@]/.test(v) ? "'" + v : v));
function append(name, list) { const sh = ss().getSheetByName(name); sh.getRange(sh.getLastRow() + 1, 1, list.length, list[0].length).setValues(list.map(safe)); }
const who = (u) => [u.displayName || '', u.email || ''].filter(Boolean).join(' · ');

function addEdit(d, u) {
  const cache = CacheService.getScriptCache(), k = 'n_' + u.localId, n = +(cache.get(k) || 0);
  const target = s(d.target, 120) || pageTarget(d.page);
  const trusted = canApply(u.localId, target);
  if (!trusted && n >= PER_HOUR) return { ok: false, err: 'limit' };
  cache.put(k, String(n + 1), 3600);
  const ch = (Array.isArray(d.changes) ? d.changes : []).slice(0, 30);
  const comment = s(d.comment, 2000);
  if ((!trusted && comment.length < 5) || !s(d.recId, 60)) return { ok: false, err: 'data' };
  const base = [new Date(), 'новая', s(d.page, 300), s(d.recId, 60), s(d.sheet, 100), s(d.sheetId, 100)];
  const who_ = d.anon ? '' : s(u.displayName || d.name, 80);
  let applied = 0;
  const list = (ch.length ? ch : [{}]).map((c) => {
    const r = base.concat([s(c.col, 100), s(c.old, 1000), s(c.new, 1000)], [comment, who_, u.localId, s(d.lang, 5), '']);
    if (trusted && c.col) {
      const res = applyEdit(d.sheetId, d.sheet, d.recId, c.col, c.old, c.new);
      if (res === true) { r[1] = 'внесено'; r[13] = 'внесено сразу (' + rank(u.localId) + ')'; applied++; }
      else r[13] = 'не внесено сразу: ' + res;
    }
    return r;
  });
  const lock = LockService.getScriptLock(); lock.waitLock(10000);
  append('Правки', list);
  lock.releaseLock();
  return { ok: true, applied, queued: list.length - applied };
}

/* сословие: князь / шляхтич — из листа «Люди» (колонка F; старые «составитель» / «доверенный» тоже понимаются); иначе крестьянин */
function rank(uid) {
  const c = CacheService.getScriptCache(), hit = c.get('r_' + uid); if (hit !== null) return hit;
  const r = rows('Люди').find((x) => String(x[0]) === uid);
  const v = r ? String(r[5] || '').trim() : '';
  let out_ = v === 'князь' || v === 'составитель' ? 'князь' : v === 'шляхтич' || v === 'доверенный' ? 'шляхтич' : '';
  if (!out_) out_ = 'крестьянин';
  c.put('r_' + uid, out_, 300);
  return out_;
}
const role = (uid) => { const r = rank(uid); return r === 'князь' || r === 'шляхтич' ? r : ''; };
/* владения дедича: колонка G листа «Люди» — «p:<приход>, v:<место>» через запятую; у места один владелец */
function lands(uid) { const r = rows('Люди').find((x) => String(x[0]) === uid); return r ? String(r[6] || '').split(',').map((x) => x.trim()).filter(Boolean) : []; }
function pageTarget(page) { const m = /[?&]([pv])=([a-z0-9-]+)/.exec(String(page || '')); return m ? m[1] + ':' + m[2] : ''; }
/* править сразу: князь — везде; шляхтич — только там, где он дедич */
function canApply(uid, target) { const r = rank(uid); return r === 'князь' || (r === 'шляхтич' && !!target && lands(uid).indexOf(target) >= 0); }
function owners() {
  const c = CacheService.getScriptCache(), hit = c.get('owners2'); if (hit) return JSON.parse(hit);
  const o = {}, people = {}, acc = {};
  rows('Правки').forEach((r) => { if (String(r[1]).trim() === 'внесено') acc[String(r[11])] = (acc[String(r[11])] || 0) + 1; });
  rows('Люди').forEach((r) => { const st = String(r[5]).trim(); if (st !== 'шляхтич' && st !== 'князь') return;
    const uid = String(r[0]), ls = String(r[6] || '').split(',').map((x) => x.trim()).filter(Boolean);
    if (!ls.length) return;
    ls.forEach((t) => { o[t] = uid; });
    people[uid] = { name: String(r[1] || '').slice(0, 80), rank: st === 'составитель' ? 'князь' : st, lands: ls, accepted: acc[uid] || 0,
      since: r[3] instanceof Date ? Utilities.formatDate(r[3], 'GMT', 'yyyy-MM-dd') : '' };
  });
  const res = { ok: true, owners: o, people }; c.put('owners2', JSON.stringify(res), 300); return res;
}
function setLands(d) {
  const uid = s(d.uid, 60), want = (Array.isArray(d.lands) ? d.lands : []).map((x) => s(x, 120)).filter((x) => /^[pv]:[a-z0-9-]+$/.test(x));
  const sh = ss().getSheetByName('Люди'), v = sh.getRange(1, 1, Math.max(sh.getLastRow(), 1), 7).getValues();
  const i = v.findIndex((x) => String(x[0]) === uid);
  if (i < 1) return { ok: false, err: 'nouser' };
  for (let j = 1; j < v.length; j++) {                                    // у места один дедич
    if (j === i) continue;
    const busy = String(v[j][6] || '').split(',').map((x) => x.trim()).filter((x) => want.indexOf(x) >= 0);
    if (busy.length) return { ok: false, err: 'taken', who: String(v[j][1] || v[j][2]), what: busy };
  }
  sh.getRange(i + 1, 7).setValue(want.join(', '));
  CacheService.getScriptCache().remove('owners2');
  return admin();
}

/* письмо на сайте (Firestore, коллекция letters) → уведомление получателю на почту; адреса друг другу не раскрываются */
function notify(d, u) {
  const cache = CacheService.getScriptCache(), k = 'm_' + u.localId, n = +(cache.get(k) || 0);
  if (n >= 20) return { ok: false, err: 'limit' };
  cache.put(k, String(n + 1), 3600);
  const r = rows('Люди').find((x) => String(x[0]) === s(d.to, 60));
  if (!r || !r[2]) return { ok: false, err: 'nouser' };
  const from = s(u.displayName || 'участник сайта', 80);
  MailApp.sendEmail({ to: String(r[2]), name: 'Янка | Janka',
    subject: 'Письмо на сайте «Янка» от ' + from,
    body: 'Здравствуйте!\n\n' + from + ' написал(а) вам на сайте «Янка | Janka»' + (d.where ? ' (' + s(d.where, 150) + ')' : '') + '.\n\nПрочитать и ответить: https://artemray.github.io/Janka/akkaunt.html#letters\n\nЭто письмо отправлено автоматически; отвечать на него не нужно.' });
  return { ok: true };
}

/* ---------- «Управление» (admin.html), только для князя ---------- */
function admin() {
  const p = prices(), now = new Date();
  const E = rows('Правки'), O = rows('Операции'), A = rows('Доступ');
  const per = {};
  const get = (uid) => (per[uid] = per[uid] || { accepted: 0, pending: 0, rejected: 0, ops: 0, spent: 0 });
  E.forEach((r) => { const st = String(r[1]).trim(), x = get(String(r[11]));
    if (st === 'внесено') x.accepted++; else if (st === 'отклонено') x.rejected++; else x.pending++; });
  O.forEach((r) => { get(String(r[1])).ops += parseInt(r[3], 10) || 0; });
  A.forEach((r) => { get(String(r[1])).spent += parseInt(r[5], 10) || 0; });
  const fd = (v) => (v instanceof Date ? Utilities.formatDate(v, 'GMT', 'yyyy-MM-dd') : String(v || ''));
  const people = rows('Люди').filter((r) => r[0]).map((r) => { const x = get(String(r[0]));
    const st = String(r[5] || '').trim();
    return { uid: String(r[0]), name: String(r[1]), email: String(r[2]), first: fd(r[3]), last: fd(r[4]),
      rank: st === 'князь' || st === 'составитель' ? 'князь' : st === 'шляхтич' || st === 'доверенный' ? 'шляхтич' : 'крестьянин',
      lands: String(r[6] || '').split(',').map((t) => t.trim()).filter(Boolean),
      accepted: x.accepted, pending: x.pending, rejected: x.rejected, balance: x.accepted * p.edit + x.ops - x.spent };
  }).sort((a, b) => (b.last > a.last ? 1 : -1));
  const cnt = { 'новая': 0, 'внести': 0, 'сомнительно': 0, 'внесено': 0, 'отклонено': 0 };
  E.forEach((r) => { const st = String(r[1]).trim() || 'новая'; cnt[st] = (cnt[st] || 0) + 1; });
  const recent = E.slice(-40).reverse().map((r) => ({ date: fd(r[0]), status: String(r[1]), page: String(r[2]), recId: String(r[3]), sheet: String(r[4]),
    table: String(r[5]), col: String(r[6]), old: String(r[7]), now: String(r[8]), why: String(r[9]), who: String(r[10]), note: String(r[13] || '') }));
  return { ok: true, people, edits: cnt, recent, prices: p, editsUrl: SpreadsheetApp.getActive().getUrl() };
}
function setRank(d) {
  const uid = s(d.uid, 60), r = d.rank === 'шляхтич' ? 'шляхтич' : '';
  const sh = ss().getSheetByName('Люди'), v = sh.getRange(1, 1, Math.max(sh.getLastRow(), 1), 6).getValues();
  const i = v.findIndex((x) => String(x[0]) === uid);
  if (i < 1) return { ok: false, err: 'nouser' };
  if (String(v[i][5]).trim() === 'князь') return { ok: false, err: 'prince' };
  sh.getRange(i + 1, 6).setValue(r);
  CacheService.getScriptCache().remove('r_' + uid);
  return admin();
}
function credit(d, u) {
  const uid = s(d.uid, 60), coins = parseInt(d.coins, 10), why = s(d.why, 300);
  if (!uid || !coins || Math.abs(coins) > 100000 || why.length < 2) return { ok: false, err: 'data' };
  const r = rows('Люди').find((x) => String(x[0]) === uid);
  if (!r) return { ok: false, err: 'nouser' };
  append('Операции', [[new Date(), uid, [r[1], r[2]].filter(String).join(' · '), coins, why, u.displayName || 'князь']]);
  return admin();
}

/* внести одну правку в таблицу записи: лист → строка с этим ID → колонка «Поле»; только если там всё ещё «Было» */
function applyEdit(url, sheetName, recId, col, oldV, newV) {
  const m = /\/d\/([\w-]{20,})/.exec(String(url || '')) || /^([\w-]{20,})$/.exec(String(url || ''));
  if (!m) return 'нет ссылки на таблицу';
  let book; try { book = SpreadsheetApp.openById(m[1]); } catch (e) { return 'таблица не открылась'; }
  const sh = book.getSheetByName(String(sheetName || ''));
  if (!sh) return 'нет листа «' + sheetName + '»';
  const head = sh.getRange(1, 1, 1, sh.getLastColumn()).getDisplayValues()[0].map((h) => String(h).trim());
  const idCol = head.indexOf('ID') + 1, fCol = head.indexOf(String(col).trim()) + 1;
  if (!idCol) return 'на листе нет колонки ID';
  if (!fCol) return 'на листе нет колонки «' + col + '»';
  const cell = sh.getRange(2, idCol, Math.max(sh.getLastRow() - 1, 1), 1).createTextFinder(String(recId)).matchEntireCell(true).findNext();
  if (!cell) return 'нет записи ' + recId;
  const target = sh.getRange(cell.getRow(), fCol);
  if (String(target.getDisplayValue()).trim() !== String(oldV || '').trim()) return 'в ячейке уже другое значение';
  target.setValue(/^[=+\-@]/.test(String(newV)) ? "'" + newV : String(newV));
  return true;
}

function prices() {
  const p = { month: 30, item: 60, edit: 1 };
  rows('Цены').forEach((r) => { const k = String(r[0]).trim(), v = Math.max(0, parseInt(r[1], 10) || 0);
    if (k === 'месяц') p.month = v; else if (k === 'храм или место') p.item = v; else if (k === 'за правку') p.edit = v; });
  return p;
}

function wallet(uid) {
  const p = prices();
  const ed = { new: 0, accepted: 0, doubt: 0, rejected: 0 };
  rows('Правки').forEach((r) => { if (String(r[11]) !== uid) return; const st = String(r[1]).trim();
    if (st === 'внесено') ed.accepted++; else if (st === 'отклонено') ed.rejected++; else if (st === 'сомнительно') ed.doubt++; else ed.new++; });
  const ops = rows('Операции').filter((r) => String(r[1]) === uid).map((r) => ({ date: r[0], coins: parseInt(r[3], 10) || 0, why: String(r[4]) }));
  const acc = rows('Доступ').filter((r) => String(r[1]) === uid).map((r) => ({ date: r[0], what: String(r[3]), until: r[4] || null, coins: parseInt(r[5], 10) || 0 }));
  const earned = ed.accepted * p.edit, opsSum = ops.reduce((a, o) => a + o.coins, 0), spent = acc.reduce((a, o) => a + o.coins, 0);
  const now = new Date();
  let allUntil = null; const items = [];
  acc.forEach((a) => { if (a.what === 'всё') { const t = a.until ? new Date(a.until) : null; if (t && t > now && (!allUntil || t > allUntil)) allUntil = t; }
    else if (!a.until || new Date(a.until) > now) items.push(a.what); });
  return { p, ed, ops, acc, earned, balance: earned + opsSum - spent, allUntil, items };
}

function me(u) {
  const w = wallet(u.localId);
  const hist = w.ops.map((o) => ({ date: o.date, coins: o.coins, why: o.why }))
    .concat(w.acc.map((a) => ({ date: a.date, coins: -a.coins, why: a.what === 'всё' ? 'buy:month' : 'buy:' + a.what })))
    .sort((a, b) => new Date(b.date) - new Date(a.date)).slice(0, 30)
    .map((h) => ({ date: Utilities.formatDate(new Date(h.date), 'GMT', 'yyyy-MM-dd'), coins: h.coins, why: h.why }));
  return { ok: true, role: role(u.localId), rank: rank(u.localId), lands: lands(u.localId), balance: w.balance, earned: w.earned, edits: w.ed, prices: w.p, all: w.allUntil ? Utilities.formatDate(w.allUntil, 'GMT', 'yyyy-MM-dd') : null, items: w.items, hist };
}

function buy(d, u) {
  const what = s(d.what, 120);
  if (!(what === 'month' || /^[pv]:[a-z0-9-]+$/.test(what))) return { ok: false, err: 'data' };
  const lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    const w = wallet(u.localId), price = what === 'month' ? w.p.month : w.p.item;
    if (what !== 'month' && (w.items.indexOf(what) >= 0)) return { ok: false, err: 'have' };
    if (w.balance < price) return { ok: false, err: 'money' };
    let until = '';
    if (what === 'month') { const from = w.allUntil && w.allUntil > new Date() ? w.allUntil : new Date(); until = new Date(from.getTime() + 30 * 864e5); }
    append('Доступ', [[new Date(), u.localId, who(u), what === 'month' ? 'всё' : what, until, price]]);
  } finally { lock.releaseLock(); }
  return me(u);
}

function seen(u) {
  const sh = ss().getSheetByName('Люди'), v = sh.getRange(1, 1, Math.max(sh.getLastRow(), 1), 1).getValues();
  const i = v.findIndex((r) => String(r[0]) === u.localId);
  if (i > 0) sh.getRange(i + 1, 2, 1, 4).setValues([[u.displayName || '', u.email || '', sh.getRange(i + 1, 4).getValue(), new Date()]]);
  else append('Люди', [[u.localId, u.displayName || '', u.email || '', new Date(), new Date()]]);
}

function checkUser(token) {
  if (!token) return null;
  const cache = CacheService.getScriptCache(), key = 'u_' + Utilities.base64Encode(Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, token));
  const hit = cache.get(key); if (hit) return JSON.parse(hit);
  const r = UrlFetchApp.fetch('https://identitytoolkit.googleapis.com/v1/accounts:lookup?key=' + API_KEY, {
    method: 'post', contentType: 'application/json', payload: JSON.stringify({ idToken: token }),
    headers: { Referer: 'https://artemray.github.io/' }, muteHttpExceptions: true });
  if (r.getResponseCode() !== 200) return null;
  const u = (JSON.parse(r.getContentText()).users || [])[0];
  if (!(u && u.emailVerified)) return null;
  const small = { localId: u.localId, displayName: u.displayName || '', email: u.email || '', emailVerified: true };
  cache.put(key, JSON.stringify(small), 1800);
  return small;
}
function out(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
