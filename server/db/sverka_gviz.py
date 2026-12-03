#!/usr/bin/env python3
"""Сверка «сервер = Google» перед включением (03.12.2026): для каждого листа каждой Google-таблицы сайта
сравнивает ответ API (/api/list) с ответом gviz Google — заголовки, число строк, каждую ячейку.
Отчёт — /srv/janka/sverka.json и коротко в вывод. Сайт переводим на сервер, только если расхождений нет
(или они объяснены и безвредны).
"""
import csv, io, json, time, urllib.parse, urllib.request
import psycopg
import import_syroe as I

def fetch(url):
    with urllib.request.urlopen(url, timeout=120) as r: return r.read().decode('utf-8')

def rows(text):
    return list(csv.reader(io.StringIO(text)))

out, bad, ok = {}, 0, 0
with psycopg.connect(I.DB) as con, con.cursor() as cur:
    cur.execute("SELECT l.istochnik, l.list FROM listy l JOIN istochniki i ON i.id=l.istochnik WHERE i.vid='google' ORDER BY 1,2")
    lists = cur.fetchall()
for sid, lst in lists:
    q = urllib.parse.urlencode({'id': sid, 'list': lst})
    try:
        a = rows(fetch(f'http://127.0.0.1:8100/api/list?{q}'))
        g = rows(fetch(f'https://docs.google.com/spreadsheets/d/{sid}/gviz/tq?tqx=out:csv&headers=1&sheet={urllib.parse.quote(lst)}'))
        time.sleep(0.3)
    except Exception as e:
        out[f'{sid} / {lst}'] = f'ошибка: {e}'; bad += 1; continue
    # gviz отбрасывает пустые хвостовые колонки и иногда пустые строки — сравниваем по заголовкам gviz
    ga = {h: i for i, h in enumerate(a[0])} if a else {}
    diff, nrow = [], 0
    gd = [r for r in g[1:] if any(c.strip() for c in r)]
    ad = a[1:]
    if len(gd) != len(ad): diff.append(f'строк: Google {len(gd)}, сервер {len(ad)}')
    miss = [h for h in (g[0] if g else []) if h and h not in ga]
    if miss: diff.append(f'нет колонок на сервере: {miss[:5]}')
    cells = 0
    for gr, ar in zip(gd, ad):
        for j, h in enumerate(g[0]):
            if h in ga and j < len(gr) and ga[h] < len(ar) and gr[j].strip() != ar[ga[h]].strip():
                cells += 1
                if len(diff) < 6: diff.append(f'«{h}»: Google «{gr[j][:40]}» ≠ сервер «{ar[ga[h]][:40]}»')
    if cells: diff.append(f'различных ячеек: {cells}')
    if diff: out[f'{sid} / {lst}'] = diff; bad += 1
    else: ok += 1
json.dump({'sovpalo': ok, 'rashozhdenija': bad, 'podrobno': out}, open('/srv/janka/sverka.json', 'w'), ensure_ascii=False, indent=1)
print(f'листов совпало: {ok}, с расхождениями: {bad}')
for k, v in list(out.items())[:25]: print(' ', k, '—', v if isinstance(v, str) else '; '.join(v[:3]))
