'use strict';
/* Начисления и назначения после загрузки документа — сам сервер (решение автора 04.12.2026).
   Скрипт загрузки (tools/zagruzka.py vnesti) кладёт в репозиторий data/operacii/<ключ>.json:
     {"key": "...", "credit": [{"uid","coins","why","place","rows"}], "appoint": [{"land","uid","op"?}]}   (op: 'remove' — снять владение, 05.12.2026)
   Сервер записи раз в 3 минуты смотрит копию репозитория (/srv/janka/repo, её обновляет sinhron.py) и проводит
   новые файлы от имени великого князя тем же кодом, что и кнопки сайта (credit, appoint). Каждый ключ — один раз:
   таблица operacii_sdelano (ключ записывается ДО проведения; повтор невозможен, даже если файл поменяют).
   Файл моложе 2 минут ждёт (чтобы sinhron успел внести CSV и места). Назначение на занятое место — пропускается («taken»). */
const fs = require('fs'), path = require('path');

module.exports = function ({ psql, lit, runAs, CFG }) {
  const DIR = path.join(process.env.JANKA_REPO || '/srv/janka/repo', 'data/operacii');
  psql(`CREATE TABLE IF NOT EXISTS operacii_sdelano (key text PRIMARY KEY, t timestamptz NOT NULL DEFAULT now(), fajl text, rezultat jsonb);`);
  const J = (s) => JSON.parse(String(s).trim() || 'null');

  function knjaz() {   /* великий князь — из «Людей» */
    const k = J(psql(`SELECT array_to_json(kolonki) FROM listy WHERE istochnik=${lit(CFG.pravki)} AND list='Люди';`)) || [];   /* A UID · B Имя · C Почта · F Сословие */
    if (k.length < 6) return null;
    const r = J(psql(`SELECT json_build_array(dannye->>${lit(k[0])}, dannye->>${lit(k[1])}, dannye->>${lit(k[2])}) FROM stroki WHERE istochnik=${lit(CFG.pravki)} AND list='Люди'
      AND removed_at IS NULL AND lower(dannye->>${lit(k[5])}) LIKE 'великий князь%' LIMIT 1;`));
    return r && r[0] ? r : null;
  }

  function odin(f) {
    let d; try { d = JSON.parse(fs.readFileSync(f, 'utf8')); } catch (e) { return; }
    const key = String(d.key || path.basename(f, '.json')).slice(0, 120);
    if (!/^[\w.-]+$/.test(key)) return;
    /* заявить ключ: вставилось — проводим мы; уже есть — проведено раньше */
    const got = psql(`INSERT INTO operacii_sdelano (key, fajl, rezultat) VALUES (${lit(key)}, ${lit(path.basename(f))}, '{"status":"v_rabote"}'::jsonb) ON CONFLICT DO NOTHING RETURNING key;`).trim();
    if (!got) return;
    const K = knjaz(), out = { credit: [], appoint: [] };
    if (!K) { out.err = 'нет великого князя в «Людях»'; }
    else {
      (Array.isArray(d.credit) ? d.credit : []).slice(0, 20).forEach((c) => {
        let o = {}; try { o = JSON.parse(runAs(K[0], { action: 'credit', uid: c.uid, coins: c.coins, why: c.why, place: c.place || '', rows: c.rows || '' }, K[1], K[2])); } catch (e) { o = { err: 'server' }; }
        out.credit.push({ uid: String(c.uid || '').slice(0, 6), coins: c.coins, ok: !!o.ok, err: o.ok ? undefined : o.err });
      });
      (Array.isArray(d.appoint) ? d.appoint : []).slice(0, 200).forEach((a) => {
        let o = {}; try { o = JSON.parse(runAs(K[0], { action: 'appoint', land: a.land, uid: a.uid, ...(a.op === 'remove' ? { op: 'remove' } : {}) }, K[1], K[2])); } catch (e) { o = { err: 'server' }; }
        out.appoint.push({ land: a.land, ok: !!o.ok, err: o.ok ? undefined : o.err });
      });
    }
    out.status = 'gotovo';
    psql(`UPDATE operacii_sdelano SET t = now(), rezultat = ${lit(JSON.stringify(out))}::jsonb WHERE key = ${lit(key)};`);
    console.log(`операции ${key}: начислений ${out.credit.filter((x) => x.ok).length}/${out.credit.length}, назначений ${out.appoint.filter((x) => x.ok).length}/${out.appoint.length}`);
  }

  function obhod() {
    if (CFG.proba) return;
    let files = []; try { files = fs.readdirSync(DIR).filter((x) => x.endsWith('.json')).map((x) => path.join(DIR, x)); } catch (e) { return; }
    const now = Date.now();
    files.filter((f) => { try { return now - fs.statSync(f).mtimeMs > 120e3; } catch (e) { return false; } }).forEach((f) => { try { odin(f); } catch (e) { console.error('операции', path.basename(f), String(e.message).slice(0, 200)); } });
  }

  /* для «Управления»: последние проведённые (только великому князю — проверяет вызывающий) */
  function spisok() { return J(psql(`SELECT coalesce(json_agg(x ORDER BY t DESC), '[]') FROM (SELECT key, t, rezultat FROM operacii_sdelano ORDER BY t DESC LIMIT 30) x;`)) || []; }

  /* сословие человека по UID (для проверки «только великому князю») */
  function rank(uid) {
    const k = J(psql(`SELECT array_to_json(kolonki) FROM listy WHERE istochnik=${lit(CFG.pravki)} AND list='Люди';`)) || [];
    return k.length < 6 ? '' : psql(`SELECT lower(dannye->>${lit(k[5])}) FROM stroki WHERE istochnik=${lit(CFG.pravki)} AND list='Люди' AND removed_at IS NULL AND dannye->>${lit(k[0])}=${lit(uid)} LIMIT 1;`).trim();
  }

  return { obhod, spisok, rank };
};
