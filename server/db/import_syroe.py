#!/usr/bin/env python3
"""Импорт «сырого» зеркала в базу «Янки» без потерь (03.12.2026).

Источники:
  1) последняя ночная копия Google-таблиц  /srv/janka/backup/tablicy/<дата>/*.xlsx  — все листы;
  2) CSV из репозитория сайта (/srv/janka/repo/data/**.csv) — там есть данные, которых нет в Google (local).
Каждый лист: первая непустая строка — заголовки; строки данных кладутся как есть (текстом).
Строка изменилась — прежнее состояние уходит в «versii»; исчезла — removed_at (не удаляется).
В конце — сверка: число строк в базе = числу строк в файлах, по каждому листу; отчёт в «importy».
"""
import csv, glob, hashlib, json, os, sys, datetime as dt
import openpyxl, psycopg

DB = open('/etc/janka/db.env').read().split('=', 1)[1].strip() if os.path.exists('/etc/janka/db.env') else os.environ.get('DATABASE_URL', '')
NOW = dt.datetime.now(dt.timezone.utc)


def txt(v):
    if v is None: return ''
    if isinstance(v, float) and v.is_integer(): v = int(v)
    if isinstance(v, (dt.datetime, dt.date)): return v.isoformat()
    return str(v)


def sheets_xlsx(path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    for ws in wb.worksheets:
        rows = ws.iter_rows(values_only=True)
        head = None
        for r in rows:
            if r and any(c not in (None, '') for c in r):
                head = [txt(c).strip() for c in r]; break
        if head is None: continue
        while head and head[-1] == '': head.pop()
        data = []
        for r in rows:
            vals = [txt(c) for c in (r or ())][:len(head)]
            if not any(v.strip() for v in vals): continue
            data.append(vals + [''] * (len(head) - len(vals)))
        yield ws.title, head, data, wb.properties.title or ''


def sheets_csv(path):
    with open(path, encoding='utf-8', newline='') as f:
        rd = list(csv.reader(f))
    if not rd: return
    head = [h.strip() for h in rd[0]]
    data = [r[:len(head)] + [''] * (len(head) - len(r)) for r in rd[1:] if any(c.strip() for c in r)]
    yield '', head, data, ''


def cols_unique(head):
    seen, out = {}, []
    for i, h in enumerate(head):
        h = h or f'_{i + 1}'
        if h in seen: seen[h] += 1; h = f'{h} ({seen[h]})'
        else: seen[h] = 1
        out.append(h)
    return out


def load(cur, src, vid, name, sheets):
    cur.execute("INSERT INTO istochniki (id, vid, nazvanie, imported_at) VALUES (%s,%s,%s,%s) "
                "ON CONFLICT (id) DO UPDATE SET nazvanie = EXCLUDED.nazvanie, imported_at = EXCLUDED.imported_at",
                (src, vid, name, NOW))
    rep = {}
    for lst, head, data, _ in sheets:
        head = cols_unique(head)
        idc = next((i for i, h in enumerate(head) if h.upper() == 'ID'), None)
        cur.execute("INSERT INTO listy VALUES (%s,%s,%s,%s,%s) ON CONFLICT (istochnik, list) DO UPDATE "
                    "SET kolonki = EXCLUDED.kolonki, strok = EXCLUDED.strok, imported_at = EXCLUDED.imported_at",
                    (src, lst, head, len(data), NOW))
        cur.execute("SELECT nomer, hash, versija, rid, dannye, removed_at FROM stroki WHERE istochnik=%s AND list=%s", (src, lst))
        old = {r[0]: r for r in cur.fetchall()}
        new = chg = 0
        for n, vals in enumerate(data, 1):
            d = dict(zip(head, vals))
            h = hashlib.sha1(json.dumps(vals, ensure_ascii=False).encode()).hexdigest()
            rid = vals[idc].strip() if idc is not None and vals[idc].strip() else None
            o = old.pop(n, None)
            if o is None:
                cur.execute("INSERT INTO stroki VALUES (%s,%s,%s,%s,%s,%s,1,%s,NULL)", (src, lst, n, rid, json.dumps(d, ensure_ascii=False), h, NOW)); new += 1
            elif o[1] != h or o[5] is not None:
                cur.execute("INSERT INTO versii VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING", (src, lst, n, o[2], o[3], json.dumps(o[4], ensure_ascii=False), NOW))
                cur.execute("UPDATE stroki SET rid=%s, dannye=%s, hash=%s, versija=versija+1, changed_at=%s, removed_at=NULL WHERE istochnik=%s AND list=%s AND nomer=%s",
                            (rid, json.dumps(d, ensure_ascii=False), h, NOW, src, lst, n)); chg += 1
        gone = [n for n, o in old.items() if o[5] is None]
        if gone:
            cur.execute("UPDATE stroki SET removed_at=%s WHERE istochnik=%s AND list=%s AND nomer = ANY(%s)", (NOW, src, lst, gone))
        cur.execute("SELECT count(*) FROM stroki WHERE istochnik=%s AND list=%s AND removed_at IS NULL", (src, lst))
        indb = cur.fetchone()[0]
        rep[lst or '-'] = {'v_fajle': len(data), 'v_baze': indb, 'novyh': new, 'izmeneno': chg, 'ischezlo': len(gone)}
    return rep


def main():
    kop = sorted(glob.glob('/srv/janka/backup/tablicy/*/'))[-1]
    with psycopg.connect(DB) as con, con.cursor() as cur:
        cur.execute(open(os.path.join(os.path.dirname(__file__), 'schema.sql')).read())
        cur.execute("INSERT INTO importy (kopija) VALUES (%s) RETURNING id", (kop,)); imp = cur.fetchone()[0]
        con.commit()
        otchet, bad = {}, []
        rabota = os.path.exists('/etc/janka/zapis-rezhim') and open('/etc/janka/zapis-rezhim').read().strip() == 'rabota'
        for f in ([] if rabota else sorted(glob.glob(kop + '*.xlsx'))):   # после переключения главная копия — база: Google-таблицы (архив) не переимпортируются
            sid = os.path.basename(f)[:-5]
            try:
                otchet[sid] = load(cur, sid, 'google', '', sheets_xlsx(f)); con.commit()
            except Exception as e:
                con.rollback(); bad.append(f'{sid}: {e}')
        repo = '/srv/janka/repo'
        for f in sorted(glob.glob(repo + '/data/**/*.csv', recursive=True)):
            rel = os.path.relpath(f, repo)
            try:
                otchet[rel] = load(cur, rel, 'repo', '', sheets_csv(f)); con.commit()
            except Exception as e:
                con.rollback(); bad.append(f'{rel}: {e}')
        mism = [(s, l, r) for s, ls in otchet.items() for l, r in ls.items() if r['v_fajle'] != r['v_baze']]
        itog = {
            'istochnikov': len(otchet), 'listov': sum(len(v) for v in otchet.values()),
            'strok_v_fajlah': sum(r['v_fajle'] for v in otchet.values() for r in v.values()),
            'strok_v_baze': sum(r['v_baze'] for v in otchet.values() for r in v.values()),
            'novyh': sum(r['novyh'] for v in otchet.values() for r in v.values()),
            'izmeneno': sum(r['izmeneno'] for v in otchet.values() for r in v.values()),
            'ischezlo': sum(r['ischezlo'] for v in otchet.values() for r in v.values()),
            'oshibki': bad, 'ne_sxoditsja': mism[:50],
        }
        cur.execute("UPDATE importy SET konec=now(), otchet=%s WHERE id=%s", (json.dumps({'itog': itog, 'po_listam': otchet}, ensure_ascii=False), imp))
        con.commit()
        print(json.dumps(itog, ensure_ascii=False, indent=1))
        sys.exit(1 if bad or mism else 0)


if __name__ == '__main__':
    main()
