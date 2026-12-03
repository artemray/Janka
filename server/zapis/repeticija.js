'use strict';
/* Повтор на живой базе действий автора с репетиции (03.12.2026, 18:40–19:20 CET): они ушли в копию janka_proba.
   node repeticija.js 249 251 …  — номера журнала копии. Запрос повторяется от имени того же человека (как povtor.js);
   правки сами проверяют, что в ячейке всё ещё прежнее значение. Для разбора воспоминания (mem) — сперва то же
   подтверждение воспоминания в хранилище писем и воспоминаний (на репетиции оно тоже ушло в копию). */
const cp = require('child_process');
const G = require('./gas');
const PROBA = G.CFG.db.replace(/\/janka$/, '/janka_proba');
const ids = process.argv.slice(2).map(Number).filter(Boolean);
const rows = JSON.parse(cp.execFileSync('psql', [PROBA, '-XAt', '-c', `SELECT coalesce(json_agg(x ORDER BY id), '[]') FROM (SELECT id, action, uid, zapros FROM zapis_zhurnal WHERE id IN (${ids.join(',') || 0})) x`], { encoding: 'utf8' }).trim());
const L = JSON.parse(G.psql(`SELECT coalesce(json_object_agg(dannye->>'UID', json_build_array(dannye->>'Имя', dannye->>'Почта')), '{}') FROM stroki WHERE istochnik = ${G.lit(G.CFG.pravki)} AND list = 'Люди' AND removed_at IS NULL;`).trim());
rows.forEach((r) => {
  const z = Object.assign({}, r.zapros); delete z.token; delete z.idToken;
  if (r.action === 'mem' && z.act !== 'del') {   /* подтвердить воспоминание (как сделал сайт на репетиции) */
    const s = G.FS.get('stories', String(z.id));
    if (s && s.status !== 'verified') G.FS.put('stories', String(z.id), Object.assign({}, s, { status: 'verified', reviewedAt: { __ts: Date.now() }, reviewedBy: r.uid }), r.uid);
  }
  const p = L[r.uid] || ['', ''], out = G.runAs(r.uid, z, p[0], p[1]);
  let o = {}; try { o = JSON.parse(out); } catch (e) {}
  console.log(`  ${r.id}: ${r.action}${z.recId ? ' ' + z.recId : ''}${z.row ? ' строка ' + z.row : ''} — ${o.ok ? 'ок' + (o.applied != null ? `, внесено ${o.applied}` : '') + (o.status ? ', ' + o.status : '') : 'нет: ' + (o.err || '') + (o.msg ? ' (' + String(o.msg).slice(0, 80) + ')' : '')}`);
});
