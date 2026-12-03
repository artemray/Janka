'use strict';
/* Своя весть Возного от имени великого князя (03.12.2026): node vest.js файл.json — в файле массив {ru, be, en, what}.
   Пишется тем же действием «vest», что и с сайта (лист «Вести», вид text); запускается задачей при остановленной службе записи. */
const G = require('./gas'), fs = require('fs');
const list = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const gk = JSON.parse(G.psql(`SELECT coalesce(json_agg(json_build_array(dannye->>'UID', dannye->>'Имя', dannye->>'Почта')), '[]') FROM stroki
  WHERE istochnik = ${G.lit(G.CFG.pravki)} AND list = 'Люди' AND removed_at IS NULL AND EXISTS (SELECT 1 FROM jsonb_each_text(dannye) e WHERE e.key LIKE 'Сословие%' AND e.value = 'великий князь');`).trim())[0];
if (!gk) { console.log('великий князь не найден'); process.exit(1); }
list.forEach((v, i) => {
  let o = {}; try { o = JSON.parse(G.runAs(gk[0], Object.assign({ action: 'vest' }, v), gk[1], gk[2])); } catch (e) { o = { err: String(e.message || e) }; }
  console.log(`весть ${i + 1}: ${o.ok ? 'ок' : 'ошибка ' + (o.err || '')}${v.dedupe ? ` — скрыто повторов: ${o.hidden}` : ` — ${String(v.ru).slice(0, 60)}…`}`);
});
