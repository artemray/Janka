"""Платные таблицы (решение автора 05.12.2026): выдача файла Excel или txt для ИИ по одному разделу.

POST /api/tablica  {token, t: <id из data/tablicy.json>, fmt: 'xlsx' | 'txt'}  → файл
Можно: великому князю, приславшим (to), держателям места (can_apply) и авторам/держателям мест документа (doc_trusted),
и тем, кто купил (лист «Доступ»: 't:<id>' или набор храма 't:vse:p:<храм>'). Покупку проводит запись (Apps Script, kupitTablicu).

Строки: храм или документ с Google-таблицей — из базы (stroki этой таблицы: строки с тем же началом ID, а для храма без ID — лист раздела);
иначе — CSV сайта (/srv/janka/repo) с внесёнными правками поверх (okrecs → vals). Приватные колонки не выдаются.
"""
import csv, io, re
from openpyxl import Workbook
import zapis as ZP

HIDE = {'Примечание', 'Искомые фамилии', 'Примечания индексатора', 'Рабочая пометка'}
SECRX = {'kreshchenija': r'крещ|рожд|хрыш', 'braki': r'брак|шлюб', 'pogrebenija': r'погреб|смерт|умер|пахав', 'obyski': r'обыск', 'prisoedinenija': r'присоед'}


def registry(): return ZP.site_json('data/tablicy.json', {}) or {}


def may(Z, uid, tid, e, items):
    if Z.rank(uid) == ZP.GK or uid in (e.get('to') or []): return 'free'
    if e.get('place') and Z.can_apply(uid, e['place']): return 'free'
    if e.get('k') == 'd' and Z.doc_trusted(uid, tid[2:]): return 'free'
    if 't:' + tid in items or (e.get('b') and 't:vse:' + e['b'] in items): return 'kupleno'
    return ''


def csv_rows(e):
    try:
        with open(f"{ZP.REPO}/{e['csv']}", encoding='utf-8') as f: rd = csv.DictReader(f); return list(rd.fieldnames or []), list(rd)
    except Exception: return [], []


def db_rows(con, e, cols):
    """строки из базы: Google-таблица храма/документа (главная копия; там же строки, добавленные на сайте)"""
    with con.cursor() as cur:
        if e.get('pre'):
            cur.execute("SELECT dannye FROM stroki WHERE istochnik = %s AND removed_at IS NULL AND rid LIKE %s ORDER BY list, nomer",
                        (e['sheet'], e['pre'].replace('%', r'\%').replace('_', r'\_') + '%'))
        else:
            cur.execute("SELECT list FROM listy WHERE istochnik = %s", (e['sheet'],))
            rx = SECRX.get(e.get('sec') or '', '^$')
            ls = [r[0] for r in cur.fetchall() if re.search(rx, r[0], re.I)]
            if not ls: return None
            cur.execute("SELECT dannye FROM stroki WHERE istochnik = %s AND list = %s AND removed_at IS NULL ORDER BY nomer", (e['sheet'], ls[0]))
        rs = [r[0] for r in cur.fetchall()]
    if e.get('year'): rs = [r for r in rs if 'Год' not in r or str(r.get('Год')) == e['year']]
    return rs or None


def build(con, Z, e):
    cols, rows = csv_rows(e)
    src = None
    if e.get('sheet'):
        try: src = db_rows(con, e, cols)
        except Exception: src = None
    if src is not None and len(src) >= len(rows):
        if not cols: cols = list(src[0].keys())
        rows = src
    else:
        if e.get('year') and rows and 'Год' in rows[0]: rows = [r for r in rows if str(r.get('Год')) == e['year']]
        fix = Z.okrecs().get('vals') or {}
        for r in rows:
            v = fix.get(str(r.get('ID') or ''))
            if v:
                for c, x in v.items():
                    if c in r: r[c] = x
    cols = [c for c in cols if c and c not in HIDE]
    return cols, [[str(r.get(c, '') or '') for c in cols] for r in rows]


def title(e, lang='ru'):
    t, s = (e.get('t') or {}).get(lang) or '', (e.get('s') or {}).get(lang) or ''
    return f'{t} — {s}' if s and s not in t else t


def fail(err): return {'ok': False, 'err': err}


def get(con, d, Z):
    import vhod as VH
    u = VH.check_user(d.get('token'))
    if not u: return fail('auth')
    tid = ZP.S(d.get('t'))[:160]; fmt = 'txt' if d.get('fmt') == 'txt' else 'xlsx'
    e = registry().get(tid)
    if not e: return fail('data')
    w = Z.wallet(u['localId'])
    if not may(Z, u['localId'], tid, e, w['items']): return fail('pay')
    cols, rows = build(con, Z, e)
    name = re.sub(r'[^\w.-]+', '-', tid.replace(':', '-')).strip('-')
    head = f"# {title(e)}\n\nИсточник: сайт «Янка | Janka» (jankaby.com), {len(rows)} строк. «(?)» — неуверенное чтение. Записи — как в источнике.\n\n"
    if fmt == 'txt':
        b = io.StringIO(); wr = csv.writer(b, lineterminator='\n'); wr.writerow(cols); wr.writerows(rows)
        return {'file': (head + b.getvalue()).encode('utf-8'), 'name': name + '-dlya-ii.txt', 'type': 'text/plain; charset=utf-8'}
    wb = Workbook(write_only=True)
    ws = wb.create_sheet('О файле'); ws.append([title(e)]); ws.append([f'Сайт «Янка | Janka», jankaby.com · {len(rows)} строк']); ws.append(['«(?)» — неуверенное чтение. Записи — как в источнике.'])
    ws = wb.create_sheet('Записи'); ws.append(cols)
    for r in rows: ws.append(r)
    b = io.BytesIO(); wb.save(b)
    return {'file': b.getvalue(), 'name': name + '.xlsx', 'type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'}
