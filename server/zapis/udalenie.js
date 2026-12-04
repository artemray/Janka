/* Удаление аккаунта — action deleteMe (решения автора 02.12.2026 и 04.12.2026).
   Сайт сначала спрашивает «Вы уверены…?» и требует пароль или повторный вход Google; сервер проверяет, что вход был
   не раньше 10 минут назад (auth_time токена), иначе — err 'reauth'.
   Обезличивание, а не удаление: присланные документы, правки, воспоминания, гроши остаются.
   - «Люди»: имя → «Удалённый аккаунт»; почта, сословие, владения, пол, тег — пусто; «Без рейтинга» = да.
   - Строки всех листов таблицы правок с этим UID или почтой: ячейка с почтой → пусто (или «Удалённый аккаунт», если в ней было ещё имя),
     ячейка, равная имени человека, → «Удалённый аккаунт». Новой версией строки; затем то же — во всех прежних версиях (versii):
     почта и имя не должны оставаться и в истории (исключение из «ничего не удаляется» — закон о персональных данных).
   - Письма и воспоминания (хранилище fs_docs и fs_versii): строковые поля с почтой или именем — так же; копия владений dedichy/<uid> — пометка удаления.
   - Журнал запросов: UID → «udalen», почта и имя в запросах и ответах этого человека — убраны; очередь писем: адрес → «•».
   - Вход Firebase — удаляет сервер (робот, Identity Toolkit); не вышло — ответ err 'firebase', сайт удаляет вход сам.
   Ночные копии базы (зашифрованы, 7 ночей) обновятся сами за неделю. */
module.exports = function ({ psql, lit, verifyIdToken, robotToken, curl, CFG, memCache, store, sideEffectOff }) {
  const GONE = 'Удалённый аккаунт';
  const P = CFG.pravki;
  const J = (sql) => JSON.parse(psql(sql).trim() || 'null');

  return function deleteMe(d) {
    const c = verifyIdToken(d && d.token);
    if (!c || !c.email_verified) return { ok: false, err: 'auth' };
    if (!(+c.auth_time > 0 && Date.now() / 1000 - +c.auth_time < 600)) return { ok: false, err: 'reauth' };   /* пароль или Google — только что */
    const uid = String(c.user_id || c.sub), email = String(c.email || '').trim().toLowerCase();
    if (!/^[A-Za-z0-9]{10,40}$/.test(uid)) return { ok: false, err: 'auth' };
    const reE = email ? new RegExp(email.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi') : null;

    /* имена человека: из токена и из «Людей» */
    const kolL = J(`SELECT array_to_json(kolonki) FROM listy WHERE istochnik=${lit(P)} AND list='Люди'`) || [];
    const kU = kolL[0], kN = kolL[1];
    const mine = J(`SELECT coalesce(json_agg(json_build_array(nomer, dannye)), '[]') FROM stroki WHERE istochnik=${lit(P)} AND list='Люди' AND removed_at IS NULL AND dannye->>${lit(kU)} = ${lit(uid)}`) || [];
    const names = new Set([c.name].concat(mine.map(([, x]) => x[kN])).map((x) => String(x || '').trim()).filter((x) => x.length >= 2 && x !== GONE));

    const cell = (v) => {
      if (typeof v !== 'string') return v;
      if (reE && reE.test(v)) { reE.lastIndex = 0; const rest = v.replace(reE, '').replace(/[\s·,;|<>()"']+/g, ' ').trim(); return rest ? GONE : ''; }
      if (names.has(v.trim())) return GONE;
      return v;
    };
    const walk = (x) => (typeof x === 'string' ? cell(x) : Array.isArray(x) ? x.map(walk) : x && typeof x === 'object' ? Object.fromEntries(Object.entries(x).map(([k, v]) => [k, walk(v)])) : x);
    const like = (col) => `(${col}::text LIKE ${lit('%' + uid + '%')}${email ? ` OR lower(${col}::text) LIKE ${lit('%' + email + '%')}` : ''})`;

    /* 1. таблица правок: текущие строки — новой версией (zapis_primenit) */
    const listy = [];
    const kol = J(`SELECT coalesce(json_object_agg(list, kolonki), '{}') FROM listy WHERE istochnik=${lit(P)}`) || {};
    const hit = J(`SELECT coalesce(json_agg(json_build_array(list, nomer, dannye)), '[]') FROM stroki WHERE istochnik=${lit(P)} AND removed_at IS NULL AND ${like('dannye')}`) || [];
    const by = {};
    hit.forEach(([list, n, x]) => {
      let y;
      if (list === 'Люди' && x[kU] === uid) {
        y = Object.assign({}, x); const K = kol['Люди'] || [];
        const set = (i, v) => { if (K[i] != null) y[K[i]] = v; };
        set(1, GONE); set(2, ''); set(5, ''); set(6, ''); set(7, ''); set(8, 'да'); set(9, ''); set(10, '');   /* B имя, C почта, F сословие, G владения, H пол, I без рейтинга, J тег, K тег сменён */
      } else y = walk(x);
      if (JSON.stringify(y) !== JSON.stringify(x)) (by[list] = by[list] || []).push({ n, d: y });
    });
    Object.keys(by).forEach((list) => listy.push({ ist: P, list, kolonki: kol[list], add: [], upd: by[list], del: [] }));
    const zh = { action: 'deleteMe', uid: 'udalen', ms: 0, zapros: {}, otvet: { ok: true }, izmeneno: listy.map((l) => ({ ist: 'правки', list: l.list, upd: l.upd.length })), log: 'удаление аккаунта: обезличивание' };
    psql(`SELECT zapis_primenit(${lit(JSON.stringify({ listy, pochta: [], zh }))}::jsonb);`);

    /* 2. история: прежние версии строк, письма и воспоминания, журнал, очередь писем — одной транзакцией */
    const sql = ['BEGIN;'];
    (J(`SELECT coalesce(json_agg(json_build_array(istochnik, list, nomer, versija, dannye)), '[]') FROM versii WHERE istochnik=${lit(P)} AND ${like('dannye')}`) || [])
      .forEach(([i, l, n, v, x]) => { const y = l === 'Люди' && x[kU] === uid ? Object.assign(walk(x), { [kN]: GONE }) : walk(x); if (JSON.stringify(y) !== JSON.stringify(x)) sql.push(`UPDATE versii SET dannye=${lit(JSON.stringify(y))}::jsonb WHERE istochnik=${lit(i)} AND list=${lit(l)} AND nomer=${+n} AND versija=${+v};`); });
    (J(`SELECT coalesce(json_agg(json_build_array(kol, id, dannye)), '[]') FROM fs_docs WHERE ${like('dannye')}`) || [])
      .forEach(([k, i, x]) => { const y = walk(x); if (JSON.stringify(y) !== JSON.stringify(x)) sql.push(`SELECT fs_zapisat(${lit(k)}, ${lit(i)}, ${lit(JSON.stringify(y))}::jsonb, 'udalen');`); });
    sql.push(`SELECT fs_udalit('dedichy', ${lit(uid)}, 'udalen');`);
    (J(`SELECT coalesce(json_agg(json_build_array(kol, id, versija, dannye)), '[]') FROM fs_versii WHERE ${like('dannye')}`) || [])
      .forEach(([k, i, v, x]) => { const y = walk(x); if (JSON.stringify(y) !== JSON.stringify(x)) sql.push(`UPDATE fs_versii SET dannye=${lit(JSON.stringify(y))}::jsonb WHERE kol=${lit(k)} AND id=${lit(i)} AND versija=${+v};`); });
    sql.push(`UPDATE fs_docs SET kto='udalen' WHERE kto=${lit(uid)};`, `UPDATE fs_versii SET kto='udalen' WHERE kto=${lit(uid)};`);
    (J(`SELECT coalesce(json_agg(json_build_array(id, zapros, otvet)), '[]') FROM zapis_zhurnal WHERE uid=${lit(uid)}${email ? ` OR lower(zapros::text) LIKE ${lit('%' + email + '%')}` : ''}`) || [])
      .forEach(([i, a, b]) => sql.push(`UPDATE zapis_zhurnal SET uid=CASE WHEN uid=${lit(uid)} THEN 'udalen' ELSE uid END, zapros=${lit(JSON.stringify(walk(a)))}::jsonb, otvet=${lit(JSON.stringify(walk(b)))}::jsonb WHERE id=${+i};`));
    if (email) sql.push(`UPDATE pochta_ochered SET komu='•' WHERE lower(komu)=${lit(email)};`);
    sql.push('COMMIT;');
    psql(sql.join('\n'));
    try { memCache.clear(); store.clear(); } catch (e) {}

    /* 3. вход Firebase */
    if (sideEffectOff) return { ok: false, err: 'firebase' };
    try {
      const r = curl(`https://identitytoolkit.googleapis.com/v1/projects/${CFG.project}/accounts:delete`, { method: 'post', contentType: 'application/json',
        headers: { Authorization: 'Bearer ' + robotToken(), 'X-Goog-User-Project': CFG.project }, payload: JSON.stringify({ localId: uid }), muteHttpExceptions: true });
      if (r.getResponseCode() === 200) return { ok: true };
    } catch (e) {}
    return { ok: false, err: 'firebase' };
  };
};
