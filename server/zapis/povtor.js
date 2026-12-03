'use strict';
/* Повтор запросов из журнала записи (03.12.2026): запрос сохранён до обработки, а обработать его не удалось
   (сбой сервера — статус «prinjat» без ответа, или «oshibka_zapisi»). Запускается задачей при остановленной службе записи
   (чтобы писал один процесс):  node povtor.js            — показать, что можно повторить
                                node povtor.js vse         — повторить всё такое
                                node povtor.js 123 456     — повторить эти номера журнала
   Запрос повторяется от имени того же человека (UID из журнала; имя и почта — из «Людей»). Старая строка журнала
   получает статус «povtoren:<новый номер>». Чтение (me, queue, admin …) не повторяется — только запросы с записью. */
const G = require('./gas');
const READ = new Set(['owners', 'person', 'vesti', 'okrecs', 'rating', 'queue', 'appointInfo', 'admin', 'sverka']);
const lit = G.lit;
const rows = JSON.parse(G.psql(`SELECT coalesce(json_agg(x ORDER BY id), '[]') FROM (SELECT id, t, action, uid, zapros, status FROM zapis_zhurnal
  WHERE (status = 'oshibka_zapisi' OR (status = 'prinjat' AND t < now() - interval '2 minutes'))) x;`).trim());
const args = process.argv.slice(2), want = !args.length || args[0] === 'vse' ? null : new Set(args.map(Number));
const todo = rows.filter((r) => !READ.has(r.action) && r.uid && (!want || want.has(r.id)));
console.log(`в журнале без ответа: ${rows.length}, из них с записью: ${rows.filter((r) => !READ.has(r.action)).length}${args.length ? `, повторяю: ${todo.length}` : ''}`);
if (!args.length) { todo.forEach((r) => console.log(`  ${r.id} ${r.t} ${r.action} ${r.uid.slice(0, 6)}…`)); process.exit(0); }
const L = JSON.parse(G.psql(`SELECT coalesce(json_object_agg(dannye->>'UID', json_build_array(dannye->>'Имя', dannye->>'Почта')), '{}') FROM stroki
  WHERE istochnik = ${lit(G.CFG.pravki)} AND list = 'Люди' AND removed_at IS NULL;`).trim());
todo.forEach((r) => {
  const z = Object.assign({}, r.zapros); delete z.token; delete z.idToken;
  const p = L[r.uid] || ['', ''], out = G.runAs(r.uid, z, p[0], p[1]);
  const nid = G.psql('SELECT max(id) FROM zapis_zhurnal;').trim();
  G.psql(`UPDATE zapis_zhurnal SET status = ${lit('povtoren:' + nid)} WHERE id = ${+r.id};`);
  let o = {}; try { o = JSON.parse(out); } catch (e) {}
  console.log(`  ${r.id} → ${nid}: ${r.action} — ${o.ok ? 'ок' : 'ошибка ' + (o.err || '')}`);
});
