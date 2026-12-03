-- База «Янки», слой 1: сырое зеркало без потерь (03.12.2026).
-- Каждая строка каждого листа каждой таблицы — как есть: все колонки, текстом, в порядке листа.
-- Ничего не удаляется: при новом импорте строка, которая изменилась, получает новую версию,
-- исчезнувшая — пометку removed_at. Сайт пока читает Google; эта база — копия и основа для API.

CREATE TABLE IF NOT EXISTS istochniki (          -- откуда взяты строки: Google-таблица или файл репозитория
  id          text PRIMARY KEY,                   -- id Google-таблицы или путь файла в репозитории
  vid         text NOT NULL,                      -- 'google' | 'repo'
  nazvanie    text,
  imported_at timestamptz
);

CREATE TABLE IF NOT EXISTS listy (               -- лист таблицы (или CSV-файл репозитория)
  istochnik   text NOT NULL REFERENCES istochniki(id),
  list        text NOT NULL,
  kolonki     text[] NOT NULL,                    -- заголовки в порядке листа
  strok       int NOT NULL,
  imported_at timestamptz NOT NULL,
  PRIMARY KEY (istochnik, list)
);

CREATE TABLE IF NOT EXISTS stroki (              -- текущее содержимое строки
  istochnik   text NOT NULL,
  list        text NOT NULL,
  nomer       int  NOT NULL,                      -- номер строки данных в листе (1 = первая после заголовка)
  rid         text,                               -- постоянный ID записи (колонка «ID»), если есть
  dannye      jsonb NOT NULL,                     -- {колонка: значение}
  hash        text NOT NULL,
  versija     int  NOT NULL DEFAULT 1,
  changed_at  timestamptz NOT NULL,
  removed_at  timestamptz,
  PRIMARY KEY (istochnik, list, nomer)
);
CREATE INDEX IF NOT EXISTS stroki_rid ON stroki (rid) WHERE rid IS NOT NULL;

CREATE TABLE IF NOT EXISTS versii (              -- все прежние состояния строк — ничего не теряется
  istochnik   text NOT NULL,
  list        text NOT NULL,
  nomer       int  NOT NULL,
  versija     int  NOT NULL,
  rid         text,
  dannye      jsonb NOT NULL,
  zameneno_at timestamptz NOT NULL,
  PRIMARY KEY (istochnik, list, nomer, versija)
);

CREATE TABLE IF NOT EXISTS importy (             -- журнал импортов и сверок
  id          bigserial PRIMARY KEY,
  nachalo     timestamptz NOT NULL DEFAULT now(),
  konec       timestamptz,
  kopija      text,                               -- папка копии, из которой импорт
  otchet      jsonb
);
