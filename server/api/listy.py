"""Прослойка «лист» (03.12.2026, этап Э3): листы таблицы «Янка — правки посетителей» из базы в том виде,
в каком их видит Apps Script (getDataRange().getValues().slice(1)): массивы значений по порядку колонок.

Значения — как в таблице: текст (str) или дата (datetime с поясом). Даты в зеркале лежат строкой ISO
«2026-12-03T07:20:00» по времени таблицы (America/Los_Angeles) — здесь они снова становятся датами,
чтобы getTime(), formatDate(…, 'GMT') и сравнения дат совпадали с Apps Script до миллисекунды.

Снимок (Snap) — все листы одного состояния зеркала; пересобирается, когда синхронизация (каждые 5 минут)
приносит новую версию таблицы правок. Расчёты над снимком (группы правок, доходы…) кэшируются в нём же.
"""
import datetime as dt, re, threading
from zoneinfo import ZoneInfo
import psycopg

PRAVKI = '1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g'
TZ = ZoneInfo('America/Los_Angeles')   # часовой пояс таблицы правок
UTC = dt.timezone.utc
ISO = re.compile(r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d{1,6})?$')   # так импорт (openpyxl → isoformat) пишет ячейки-даты
PAD = 40


def cell(v):
    if isinstance(v, str) and ISO.match(v):
        try: return dt.datetime.fromisoformat(v).replace(tzinfo=TZ)
        except ValueError: return v
    return v if v is not None else ''


class Snap:
    def __init__(self, ver, sheets):
        self.ver, self.sheets, self.memo = ver, sheets, {}
        self.lock = threading.Lock()

    def has(self, name): return name in self.sheets

    def rows(self, name):
        """как rows(name) Apps Script; листа нет — пустой список (в Apps Script там, где лист может отсутствовать, стоит проверка)"""
        return self.sheets.get(name, [])

    def m(self, key, fn):
        """кэш расчёта на этот снимок (как MEMO / EG / CHK в Apps Script, но на всё время снимка)"""
        if key not in self.memo:
            v = fn()
            self.memo[key] = v
        return self.memo[key]


_snap = {'v': None}
_lock = threading.Lock()


def version(cur):
    cur.execute("SELECT max(imported_at) FROM listy WHERE istochnik=%s", (PRAVKI,))
    return cur.fetchone()[0]


def load(db):
    with psycopg.connect(db) as con, con.cursor() as cur:
        ver = version(cur)
        s = _snap['v']
        if s is not None and s.ver == ver: return s
        with _lock:
            s = _snap['v']
            if s is not None and s.ver == ver: return s
            cur.execute("SELECT list, kolonki FROM listy WHERE istochnik=%s", (PRAVKI,))
            cols = dict(cur.fetchall())
            sheets = {name: [] for name in cols}
            cur.execute("SELECT list, dannye FROM stroki WHERE istochnik=%s AND removed_at IS NULL ORDER BY list, nomer", (PRAVKI,))
            for name, d in cur.fetchall():
                sheets[name].append([cell(d.get(c, '')) for c in cols[name]] + [''] * PAD)
            s = Snap(ver, sheets)
            _snap['v'] = s
            return s
