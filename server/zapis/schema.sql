-- Запись «Янки» на своём сервере (03.12.2026): тот же Apps Script (tools/pravki-apps-script.gs) в Node.js.
-- Листы — те же таблицы зеркала (istochniki / listy / stroki / versii, server/db/schema.sql):
-- таблица правок — istochnik = id Google-таблицы правок; таблицы храмов и мест — их id.
-- Ничего не удаляется: изменённая строка — новая версия (прежняя — в versii), удалённая — removed_at.

CREATE TABLE IF NOT EXISTS zapis_zhurnal (       -- журнал всех запросов к скрипту
  id        bigserial PRIMARY KEY,
  t         timestamptz NOT NULL DEFAULT now(),
  action    text,
  uid       text,
  ms        int,
  zapros    jsonb,                                -- запрос без токена
  otvet     jsonb,                                -- ответ (у чтения — только ok/err)
  izmeneno  jsonb,                                -- какие листы и строки записаны
  zhurnal   text,                                 -- console.warn / error скрипта
  status    text                                  -- prinjat (сохранён до обработки) | gotovo | oshibka_zapisi
);
ALTER TABLE zapis_zhurnal ADD COLUMN IF NOT EXISTS status text;
CREATE INDEX IF NOT EXISTS zapis_zhurnal_t ON zapis_zhurnal (t);

CREATE TABLE IF NOT EXISTS pochta_ochered (      -- письма MailApp.sendEmail: отправляет почтовый сервис
  id          bigserial PRIMARY KEY,
  t           timestamptz NOT NULL DEFAULT now(),
  komu        text NOT NULL,
  ot_imeni    text,
  tema        text,
  tekst       text,
  otpravleno  timestamptz,
  oshibka     text
);

-- Записать изменения одного запроса одной транзакцией (под блокировкой в базе: запись идёт строго по очереди).
-- j = {listy: [{ist, list, kolonki, add: [{n, d}], upd: [{n, d}], del: [n]}], pochta: [{komu, ot, tema, tekst}], zhurnal: {...}}
CREATE OR REPLACE FUNCTION zapis_primenit(j jsonb) RETURNS bigint LANGUAGE plpgsql AS $f$
DECLARE l jsonb; x jsonb; idc text; zid bigint; ts timestamptz := clock_timestamp();
BEGIN
  PERFORM pg_advisory_xact_lock(770431);
  FOR l IN SELECT * FROM jsonb_array_elements(coalesce(j->'listy', '[]')) LOOP
    INSERT INTO istochniki (id, vid, nazvanie, imported_at) VALUES (l->>'ist', 'server', '', ts) ON CONFLICT (id) DO NOTHING;
    INSERT INTO listy (istochnik, list, kolonki, strok, imported_at)
      VALUES (l->>'ist', l->>'list', ARRAY(SELECT jsonb_array_elements_text(l->'kolonki')), 0, ts)
      ON CONFLICT (istochnik, list) DO UPDATE SET kolonki = EXCLUDED.kolonki, imported_at = ts;
    SELECT k INTO idc FROM jsonb_array_elements_text(l->'kolonki') k WHERE upper(k) = 'ID' LIMIT 1;
    FOR x IN SELECT * FROM jsonb_array_elements(coalesce(l->'upd', '[]')) LOOP
      INSERT INTO versii (istochnik, list, nomer, versija, rid, dannye, zameneno_at)
        SELECT istochnik, list, nomer, versija, rid, dannye, ts FROM stroki
        WHERE istochnik = l->>'ist' AND list = l->>'list' AND nomer = (x->>'n')::int ON CONFLICT DO NOTHING;
      UPDATE stroki SET dannye = x->'d', hash = md5((x->'d')::text), versija = versija + 1, changed_at = ts,
             rid = nullif(trim(x->'d'->>idc), '')
        WHERE istochnik = l->>'ist' AND list = l->>'list' AND nomer = (x->>'n')::int;
    END LOOP;
    FOR x IN SELECT * FROM jsonb_array_elements(coalesce(l->'add', '[]')) LOOP
      INSERT INTO stroki (istochnik, list, nomer, rid, dannye, hash, versija, changed_at, removed_at)
        VALUES (l->>'ist', l->>'list', (x->>'n')::int, nullif(trim(x->'d'->>idc), ''), x->'d', md5((x->'d')::text), 1, ts, NULL);
    END LOOP;
    UPDATE stroki SET removed_at = ts WHERE istochnik = l->>'ist' AND list = l->>'list'
      AND nomer IN (SELECT (v)::int FROM jsonb_array_elements_text(coalesce(l->'del', '[]')) v);
    UPDATE listy SET strok = (SELECT count(*) FROM stroki s WHERE s.istochnik = l->>'ist' AND s.list = l->>'list' AND removed_at IS NULL)
      WHERE istochnik = l->>'ist' AND list = l->>'list';
  END LOOP;
  INSERT INTO pochta_ochered (komu, ot_imeni, tema, tekst)
    SELECT p->>'komu', p->>'ot', p->>'tema', p->>'tekst' FROM jsonb_array_elements(coalesce(j->'pochta', '[]')) p;
  zid := (j->'zh'->>'id')::bigint;
  UPDATE zapis_zhurnal SET ms = (j->'zh'->>'ms')::int, otvet = j->'zh'->'otvet', izmeneno = j->'zh'->'izmeneno', zhurnal = j->'zh'->>'log', status = 'gotovo'
    WHERE id = zid;
  IF NOT FOUND THEN
    INSERT INTO zapis_zhurnal (t, action, uid, ms, zapros, otvet, izmeneno, zhurnal, status)
      VALUES (ts, j->'zh'->>'action', j->'zh'->>'uid', (j->'zh'->>'ms')::int, j->'zh'->'zapros', j->'zh'->'otvet', j->'zh'->'izmeneno', j->'zh'->>'log', 'gotovo')
      RETURNING id INTO zid;
  END IF;
  RETURN zid;
END $f$;
ALTER TABLE pochta_ochered ADD COLUMN IF NOT EXISTS popytok int NOT NULL DEFAULT 0;   -- сколько раз пробовали отправить
ALTER TABLE pochta_ochered ADD COLUMN IF NOT EXISTS id_servisa text;                   -- номер письма у почтового сервиса (Brevo messageId)

-- Письма, воспоминания, права дедичей — вместо Firestore (fs.js). Ничего не удаляется: изменение — новая версия, удаление — пометка.
CREATE TABLE IF NOT EXISTS fs_docs (
  kol      text NOT NULL,                         -- коллекция: letters, stories, dedichy, admins
  id       text NOT NULL,
  dannye   jsonb NOT NULL,                        -- поля документа; время — {"__ts": мс}
  versija  int NOT NULL DEFAULT 1,
  sozdan   timestamptz NOT NULL DEFAULT now(),
  izmenen  timestamptz NOT NULL DEFAULT now(),
  kto      text,                                  -- UID того, кто записал последним (или «перенос», «apps-script»)
  udalen   timestamptz,
  PRIMARY KEY (kol, id)
);
CREATE INDEX IF NOT EXISTS fs_docs_dannye ON fs_docs USING gin (dannye jsonb_path_ops);
CREATE TABLE IF NOT EXISTS fs_versii (
  kol text NOT NULL, id text NOT NULL, versija int NOT NULL, dannye jsonb NOT NULL, kto text, udalen timestamptz,
  zameneno timestamptz NOT NULL DEFAULT now(), PRIMARY KEY (kol, id, versija)
);
CREATE OR REPLACE FUNCTION fs_zapisat(k text, i text, d jsonb, w text) RETURNS void LANGUAGE plpgsql AS $f$
BEGIN
  PERFORM pg_advisory_xact_lock(770432);
  INSERT INTO fs_versii (kol, id, versija, dannye, kto, udalen) SELECT kol, id, versija, dannye, kto, udalen FROM fs_docs WHERE kol = k AND id = i
    ON CONFLICT DO NOTHING;
  INSERT INTO fs_docs (kol, id, dannye, kto) VALUES (k, i, d, w)
    ON CONFLICT (kol, id) DO UPDATE SET dannye = EXCLUDED.dannye, versija = fs_docs.versija + 1, izmenen = now(), kto = EXCLUDED.kto, udalen = NULL
    WHERE fs_docs.dannye IS DISTINCT FROM EXCLUDED.dannye OR fs_docs.udalen IS NOT NULL;
END $f$;
CREATE OR REPLACE FUNCTION fs_udalit(k text, i text, w text) RETURNS void LANGUAGE plpgsql AS $f$
BEGIN
  PERFORM pg_advisory_xact_lock(770432);
  INSERT INTO fs_versii (kol, id, versija, dannye, kto, udalen) SELECT kol, id, versija, dannye, kto, udalen FROM fs_docs WHERE kol = k AND id = i AND udalen IS NULL
    ON CONFLICT DO NOTHING;
  UPDATE fs_docs SET udalen = now(), versija = versija + 1, kto = w WHERE kol = k AND id = i AND udalen IS NULL;
END $f$;

-- Вложения писем (06.12.2026): Excel, Word, сжатые картинки. Содержимое — в базе (попадает в ночные копии).
-- Ничего не удаляется. Видят — загрузивший и участники письма, к которому файл приложен (server/api/vlozhenija.py).
CREATE TABLE IF NOT EXISTS vlozhenija (
  id      text PRIMARY KEY,
  uid     text NOT NULL,                          -- кто загрузил
  imja    text NOT NULL,                          -- имя файла
  tip     text NOT NULL,                          -- MIME
  razmer  int  NOT NULL,
  sha     text NOT NULL,
  dannye  bytea NOT NULL,
  sozdan  timestamptz NOT NULL DEFAULT now(),
  udalen  timestamptz
);
CREATE INDEX IF NOT EXISTS vlozhenija_uid ON vlozhenija (uid, sozdan);
