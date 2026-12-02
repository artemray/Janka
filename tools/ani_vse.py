#!/usr/bin/env python3
"""Все публикации Е. К. Анищенко на сайте (решение автора 02.12.2026: «Все; на карте точные»).

Раньше (сборка 28.11, work/build_ani.py) документ попадал на сайт, только если в нём есть место с «Точностью» = «одно совпадение»,
а в поиск — только записи таких мест. Теперь:
  - каждый документ с записями получает страницу dokument.html?d=ani-ANI-xxxx и запасную копию data/docs/ani/ANI-xxxx.csv;
    документы без точного места описаны в data/docs/ani/bez-mest.json (tools/dokumenty.py добавляет их к документам мест);
  - data/docs/ani/poisk.csv — все записи; «Место (id)» — только у записей точных мест (как было), у остальных —
    «Публикация» (название у автора), и поиск ведёт на страницу документа;
  - на карту по-прежнему попадают только точные места.

Вход — выгрузка листов таблицы Anishchenko-dlya-Google (1HaI1hm9kB6nncXAhCUa0fTVUf0r9GLrWuTw6nSB0XDQ) в JSON
(значения листа как в Sheets API: первая строка — заголовки):
  python3 tools/ani_vse.py ПАПКА   # в папке: zapisi.json ({h, r}), dokumenty.json, istochniki.json, mesta.json
"""
import json, os, sys, csv, glob, re, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
SRC = sys.argv[1] if len(sys.argv) > 1 else '/tmp/ani'
SHEET = '1HaI1hm9kB6nncXAhCUa0fTVUf0r9GLrWuTw6nSB0XDQ'
J = lambda n: json.load(open(os.path.join(SRC, n), encoding='utf-8'))

Z = J('zapisi.json'); HDR, ZR = Z['h'], Z['r']
D = {r[0]: r + [''] * (17 - len(r)) for r in J('dokumenty.json')[1:] if r}
S = J('istochniki.json'); SH = S[0]; SR = [dict(zip(SH, r + [''] * (len(SH) - len(r)))) for r in S[1:] if r]
M = [r + [''] * (14 - len(r)) for r in J('mesta.json')[1:] if r]

TYPES = {   # тип у автора → (kind, заголовок вкладки ru/be/en)
    'инвентарь': ('inv', 'Инвентарь', 'Інвентар', 'Inventory'),
    'список шляхты': ('list', 'Список шляхты', 'Спіс шляхты', 'List of gentry'),
    'люстрация': ('list', 'Люстрация', 'Люстрацыя', 'Survey'),
    'список прихожан': ('list', 'Список прихожан', 'Спіс парафіян', 'List of parishioners'),
    'список деревень': ('list', 'Список деревень', 'Спіс вёсак', 'List of villages'),
    'ревизская сказка': ('list', 'Ревизская сказка', 'Рэвізская казка', 'Revision list'),
    'список мещан': ('list', 'Список мещан', 'Спіс мяшчан', 'List of townspeople'),
    'выписки из метрик': ('list', 'Выписки из метрик', 'Выпіскі з метрык', 'Extracts from parish registers'),
    'список татар': ('list', 'Список татар', 'Спіс татараў', 'List of Tatars'),
}
DEF = ('list', 'Список', 'Спіс', 'List')

def code_of(r):
    """«НИАБ, ф. 1774, оп. 1, д. 6» из колонок Архив | Фонд | Опись | Дело"""
    a, f, o, d = r[7].strip(), r[8].strip(), r[9].strip(), r[10].strip()
    if not (a and f and d): return ''
    return f'{a}, ф. {f}' + (f', оп. {o}' if o else '') + f', д. {d}'

def desc(r):
    head, code = (r[2] or r[1]).strip(), code_of(r)
    q = f'«{head}».' + (f' {code}.' if code else '')
    return {'ru': f'{q} Список опубликован историком Е. К. Анищенко; здесь — указатель к нему: фамилия, имя и остальное так, как у автора (в русской передаче).',
            'be': f'{q} Спіс апублікаваў гісторык Я. К. Анішчанка; тут — паказальнік да яго: прозвішча, імя і астатняе так, як у аўтара (у рускай перадачы).',
            'en': f'{q} The list was published by the historian Yevgeny Anishchenko; this is an index to it: surname, given name and the rest as given by the author (in Russian transcription).'}

def sources(i, r):
    out = [{'code': x['Архив, шифр'] or 'шифр у автора не указан', 'doc': x['Документ'], 'years': x['Годы'], 'leaves': x['Листы / кадры'],
            'records': x['Записей в индексе'], 'link': x['Сканы онлайн']} for x in SR if x.get('ID документа') == i]
    return out

# записи по документам
by = collections.defaultdict(list)
for r in ZR: by[r[1]].append(dict(zip(HDR, r + [''] * (len(HDR) - len(r)))))

# документы, у которых уже есть места (собраны 28.11), — их запасные копии и страницы не трогаем
have = set()
for f in glob.glob(P('data/villages/*.json')):
    for d in json.load(open(f, encoding='utf-8')).get('docs', []):
        m = re.match(r'ani-(ANI-\d{4})', d.get('key', ''))
        if m: have.add(m.group(1))

# места документа «как у автора» (для страницы документа без точных мест)
asplaces = collections.defaultdict(list)
for r in M:
    if r[2]: asplaces[r[0]].append(r[2])

cols = ['ID', 'Документ', 'Год', 'Населённый пункт', 'Фамилия', 'Имя', 'Семья и прочее', 'Как у автора', 'Лист', 'Проверено']
bez = []
for i in sorted(by):
    if i in have or i not in D: continue
    r = D[i]; R = by[i]
    with open(P(f'data/docs/ani/{i}.csv'), 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh); w.writerow(cols); [w.writerow([x.get(c, '') for c in cols]) for x in R]
    kind, ru, be, en = TYPES.get(r[3].strip(), DEF)
    bez.append({'key': f'ani-{i}', 'type': 'list', 'kind': kind,
                'title': {'ru': f'{ru} (публикация Е. К. Анищенко)', 'be': f'{be} (публікацыя Я. К. Анішчанкі)', 'en': f'{en} (published by Y. Anishchenko)'},
                'tab': {'ru': ru, 'be': be, 'en': en}, 'year': (r[4] or R[0].get('Год') or '').strip(),
                'description': desc(r), 'sources': sources(i, r), 'csv': {'zhiteli': f'data/docs/ani/{i}.csv'},
                'sheet': SHEET, 'sheetTab': 'Записи', 'sheetWhere': f"B = '{i}'", 'srcWhere': f"G = '{i}'", 'sheetShared': 1,
                'filter': {'col': 'Населённый пункт'}, 'asPlaces': asplaces.get(i, []), 'pub': (r[1] or r[2]).strip()})
json.dump(bez, open(P('data/docs/ani/bez-mest.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

# поиск: все записи; место (id) — как было у точных мест
old = collections.defaultdict(list)   # запись может стоять у двух мест (ANI-0055)
for x in csv.DictReader(open(P('data/docs/ani/poisk.csv'), encoding='utf-8')):
    if x.get('Место (id)'): old[x['ID']].append(x['Место (id)'])
pub = {i: (D[i][1] or D[i][2]).strip() for i in D}
pcols = cols + ['Место (id)', 'Публикация']
n_pl = 0
with open(P('data/docs/ani/poisk.csv'), 'w', encoding='utf-8', newline='') as fh:
    w = csv.writer(fh); w.writerow(pcols)
    for r in ZR:
        x = dict(zip(HDR, r + [''] * (len(HDR) - len(r))))
        if x['Документ'] not in D: continue
        for mid in old.get(x['ID']) or ['']:
            n_pl += bool(mid)
            w.writerow([x.get(c, '') for c in cols] + [mid, '' if mid else pub.get(x['Документ'], '')])
print(f'Анищенко: новых страниц документов {len(bez)} ({sum(len(by[b["key"][4:]]) for b in bez)} записей); '
      f'в поиске {len(ZR)} записей, из них с точным местом {n_pl}')
