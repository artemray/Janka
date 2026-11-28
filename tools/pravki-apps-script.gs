/* Приём правок с сайта «Янка | Janka» в таблицу «Янка — правки посетителей».
   Скрипт привязан к этой таблице (Расширения → Apps Script). Публикация: Начать развёртывание →
   Новое развёртывание → Веб-приложение; «Выполнять как: я», «Доступ: все». Адрес …/exec — в assets/js/firebase-config.js (JANKA_EDITS).
   Основные таблицы приходов скрипт не трогает: он только дописывает строки на лист «Правки».
   Принимаются правки только от вошедших на сайт с подтверждённой почтой (проверка через Firebase). */
const API_KEY = 'AIzaSyCVMWVxnbK3tp2t93Sx1rJW3I_VGOvt8Po';   // ключ Firebase сайта (не секретный)
const PER_HOUR = 40;                                          // не больше 40 правок в час от одного человека

function doPost(e) {
  try {
    const d = JSON.parse(e.postData.contents);
    const u = checkUser(d.token);
    if (!u) return out({ ok: false, err: 'auth' });
    const cache = CacheService.getScriptCache(), k = 'n_' + u.localId, n = +(cache.get(k) || 0);
    if (n >= PER_HOUR) return out({ ok: false, err: 'limit' });
    cache.put(k, String(n + 1), 3600);
    const s = (v, m) => String(v == null ? '' : v).slice(0, m);
    const ch = (Array.isArray(d.changes) ? d.changes : []).slice(0, 30);
    const comment = s(d.comment, 2000);
    if (comment.length < 5 || !s(d.recId, 60)) return out({ ok: false, err: 'data' });
    const base = [new Date(), 'новая', s(d.page, 300), s(d.recId, 60), s(d.sheet, 100), s(d.sheetId, 100)];
    const tail = [comment, d.anon ? '' : s(u.displayName || d.name, 80), u.localId, s(d.lang, 5), ''];
    const rows = (ch.length ? ch : [{}]).map((c) => base.concat([s(c.col, 100), s(c.old, 1000), s(c.new, 1000)], tail));
    const lock = LockService.getScriptLock(); lock.waitLock(10000);
    const sh = SpreadsheetApp.getActive().getSheetByName('Правки');
    sh.getRange(sh.getLastRow() + 1, 1, rows.length, rows[0].length).setValues(rows.map((r) => r.map((v) => (typeof v === 'string' && /^[=+\-@]/.test(v) ? "'" + v : v))));
    lock.releaseLock();
    return out({ ok: true });
  } catch (err) { return out({ ok: false, err: 'server' }); }
}

function checkUser(token) {
  if (!token) return null;
  const r = UrlFetchApp.fetch('https://identitytoolkit.googleapis.com/v1/accounts:lookup?key=' + API_KEY, {
    method: 'post', contentType: 'application/json', payload: JSON.stringify({ idToken: token }),
    headers: { Referer: 'https://artemray.github.io/' }, muteHttpExceptions: true });
  if (r.getResponseCode() !== 200) return null;
  const u = (JSON.parse(r.getContentText()).users || [])[0];
  return u && u.emailVerified ? u : null;
}
function out(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
