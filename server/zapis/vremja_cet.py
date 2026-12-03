#!/usr/bin/env python3
"""Переключение (03.12.2026, слово автора «весь сайт по CET»): даты таблицы правок в базе переводятся из времени Google-таблицы
(America/Los_Angeles) в центральноевропейское (Europe/Belgrade) — один раз, при переходе сервера записи в рабочий режим.
Каждая изменённая строка — новая версия (прежняя — в versii). Дальше сервер записи пишет даты сразу по CET (JANKA_SHEET_TZ).
Только ячейки-даты (строка вида 2026-12-03T10:20:00[.123]); даты, записанные текстом, не трогаются."""
import datetime as dt, json, os, re, sys
from zoneinfo import ZoneInfo
import psycopg

DONE = '/srv/janka/vremja-cet.done'
if os.path.exists(DONE): print('даты уже переведены в CET (' + open(DONE).read().strip() + ')'); sys.exit(0)
DB = open('/etc/janka/db.env').read().split('=', 1)[1].strip()
PRAVKI = '1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g'
LA, CET = ZoneInfo('America/Los_Angeles'), ZoneInfo('Europe/Belgrade')
ISO = re.compile(r'^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(\.\d{1,6})?$')


def conv(v):
    m = ISO.match(v) if isinstance(v, str) else None
    if not m: return v
    t = dt.datetime.fromisoformat(m.group(1)).replace(tzinfo=LA)
    if m.group(2): t = t.replace(microsecond=int(round(float('0' + m.group(2)) * 1e6)) % 1000000)
    c = t.astimezone(CET)
    s = c.strftime('%Y-%m-%dT%H:%M:%S')
    ms = c.microsecond // 1000
    return s + ('.%03d' % ms if ms else '')


now = dt.datetime.now(dt.timezone.utc)
n_rows = n_cells = 0
with psycopg.connect(DB) as con, con.cursor() as cur:
    cur.execute("SELECT pg_advisory_xact_lock(770431)")
    cur.execute("SELECT list, nomer, versija, rid, dannye FROM stroki WHERE istochnik=%s AND removed_at IS NULL", (PRAVKI,))
    for lst, nomer, ver, rid, d in cur.fetchall():
        nd = {k: conv(v) for k, v in d.items()}
        diff = sum(1 for k in d if nd[k] != d[k])
        if not diff: continue
        cur.execute("INSERT INTO versii VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING", (PRAVKI, lst, nomer, ver, rid, json.dumps(d, ensure_ascii=False), now))
        cur.execute("UPDATE stroki SET dannye=%s, hash=md5(%s), versija=versija+1, changed_at=%s WHERE istochnik=%s AND list=%s AND nomer=%s",
                    (json.dumps(nd, ensure_ascii=False), json.dumps(nd, ensure_ascii=False), now, PRAVKI, lst, nomer))
        n_rows += 1; n_cells += diff
    cur.execute("UPDATE listy SET imported_at=%s WHERE istochnik=%s", (now, PRAVKI))
    con.commit()
open(DONE, 'w').write(now.isoformat())
print(f'даты таблицы правок переведены в CET: строк {n_rows}, ячеек {n_cells}')
