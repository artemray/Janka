#!/usr/bin/env python3
"""Лист с несколькими деревнями → отдельный .xlsx на каждую деревню (04.12.2026).

Для списков домохозяев 1926 («Поселенный список домохозяев») и списков хозяйств 1925, когда в одном листе
подряд идут несколько деревень: строка-заголовок деревни («д. Себяки», «погост Спасское»), затем шапка бланка
(«№ …», вторая строка шапки — подграфы), затем строки с номером. Колонки переименовываются в названия,
которые узнаёт tools/spisok1926.py; колонка с листами («лист 75об», «л.44») без заголовка — «Лист».
Колонки без заголовка и без листов (рабочие пометки индексатора) отбрасываются.

  python3 tools/razdely.py ФАЙЛ.xlsx --list "Домохозяева" --out /tmp/razdely
      без --mesto: печатает деревни листа и число строк;
  ... --mesto "д. Себяки=sibiaki" --mesto "погост Спасское=spaskaje-pahost"
      пишет /tmp/razdely/<id>-<лист>.xlsx и печатает «id | как в документе | строк | файл».
Дальше — tools/zagruzka.py vnesti <файл> --vid sd1926|sx1925 --mesto <id> --as "<как в документе>" …"""
import argparse, os, re
import openpyxl

ap = argparse.ArgumentParser()
ap.add_argument('xlsx'); ap.add_argument('--list', required=True); ap.add_argument('--out', default='/tmp/razdely')
ap.add_argument('--mesto', action='append', default=[])
a = ap.parse_args()

CANON = [  # (ключевые слова в шапке, имя для spisok1926.py)
    (('фио',), 'Фамилия, имя, отчество'), (('фамилия',), 'Фамилия, имя, отчество'),
    (('народност',), 'Народность'), (('национальн',), 'Национальность'),
    (('муж',), 'Мужского'), (('жен',), 'Женского'), (('об.пол',), 'Обоего'), (('обоего',), 'Обоего'),
    (('замечан',), 'Замечания'),
    (('в пользовании землю',), 'Имеет ли землю'), (('черезполос',), 'Пользуется землёй'), (('посев',), 'Имеет ли посев'),
    (('всего душ',), 'Всего душ'), (('грамотных',), 'грамотных'), (('отсутствующ',), 'отсутствующих'),
    (('рабочих лошадей',), 'Рабочих лошадей'), (('жеребят',), 'Жеребят'), (('рабочих волов',), 'Рабочих волов'),
    (('коров',), 'Коров'), (('телок',), 'Телок и бычков'), (('свиней',), 'Свиней'), (('овец',), 'Овец'),
    (('конных',), 'Конных'), (('ручных',), 'Ручных'), (('веялок',), 'Веялок'),
    (('кроме собствен',), 'Промыслы'), (('число занятых',), 'Занятых лиц'),
    (('№',), '№'),
]
LIST_RE = re.compile(r'^(лист|л\.)\s*\d', re.I)

ws = openpyxl.load_workbook(a.xlsx, data_only=True)[a.list]
G = [[('' if c is None else str(c).strip()) for c in r] for r in ws.iter_rows(values_only=True)]
W = max(len(r) for r in G)
G = [r + [''] * (W - len(r)) for r in G]
isnum = lambda r: re.fullmatch(r'\d+(\.0)?', r[0] or '') is not None

# разделы: шапка «№…» и строки после неё до следующей шапки; имя деревни — последняя строка с текстом только в A перед шапкой
secs = []
for i, r in enumerate(G):
    if r[0].startswith('№'):
        j = i - 1
        while j >= 0 and not (G[j][0] and not any(G[j][1:])): j -= 1
        secs.append({'head': i, 'as': G[j][0] if j >= 0 else '', 'rows': []})
    elif secs and isnum(r):
        secs[-1]['rows'].append(r)

M = dict(x.split('=', 1) for x in a.mesto)
os.makedirs(a.out, exist_ok=True)
for s in secs:
    h1, h2 = G[s['head']], G[s['head'] + 1]
    names = []
    for j in range(W):
        t = (h1[j] + ' ' + h2[j]).lower()
        nm = next((n for ks, n in CANON if all(k in t for k in ks)), '')
        if not t.strip() and sum(1 for r in s['rows'] if LIST_RE.match(r[j])) > len(s['rows']) / 2: nm = 'Лист'
        names.append(nm)
    # подграфы второй строки (муж./жен./об. пола) — важнее общей шапки над ними
    for j in range(W):
        t2 = h2[j].lower()
        for ks, n in CANON:
            if t2 and all(k in t2 for k in ks): names[j] = n; break
    if a.mesto:
        mid = M.get(s['as'])
        if not mid: continue
        wb = openpyxl.Workbook(); w = wb.active
        keep = [j for j, n in enumerate(names) if n]
        w.append([names[j] for j in keep])
        for r in s['rows']: w.append([r[j] for j in keep])
        f = os.path.join(a.out, f"{mid}-{re.sub(r'[^A-Za-zА-Яа-я0-9]+', '', a.list)}.xlsx"); wb.save(f)
        print(f"{mid} | {s['as']} | {len(s['rows'])} | {f}")
    else:
        print(f"{s['as']} | {len(s['rows'])} строк | колонки: {', '.join(n for n in names if n)}")
