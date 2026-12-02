#!/usr/bin/env python3
"""Шаблон «Список домохозяев 1926 года» (решение автора 01.12.2026: таких списков будет много).

Перепись 1926 г., бланк «Список домохозяев» (№ по пор. · Фамилия, имя и отчество домохозяина · Народность ·
личных листков муж./жен./об. пола · Замечания). Один общий CSV на все деревни — data/docs/sd1926/zhiteli.csv;
на странице деревни — вкладка «Домохозяева 1926» (документ type list, kind list, фильтр по «Месту (id)»).
Записи — как в присланной таблице: ничего не исправляем, «(?)» и пометки вида «(3 исправлено на 4)» остаются.

Запуск (повторный запуск для той же деревни и того же дела заменяет её строки):
  python3 tools/spisok1926.py ФАЙЛ.xlsx --mesto <id деревни> --as "Название как в документе" \
      --delo "НАРБ, ф. 30, оп. 2, д. 6204" --sender "Имя на сайте" --uid <UID> [--sex m|f] [--list "л. 15"]
Печатает число строк и гроши за ручную индексацию (1 за 3). Затем — tools/added.py, как обычно."""
import argparse, csv, json, os, re, sys
import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
CSV = 'data/docs/sd1926/zhiteli.csv'
HEAD = ['ID', 'Год', 'Населённый пункт', 'Место (id)', 'Фамилия', 'Имя', 'Семья и прочее', 'Как у автора', 'Лист', 'Дело']
KEY = 'sd1926'

ap = argparse.ArgumentParser()
ap.add_argument('xlsx'); ap.add_argument('--mesto', required=True); ap.add_argument('--as', dest='as_', required=True)
ap.add_argument('--delo', required=True); ap.add_argument('--sender', required=True); ap.add_argument('--uid', default='')
ap.add_argument('--sex', default='m'); ap.add_argument('--list', default='')
ap.add_argument('--sheet', default='')   # id Google-таблицы списка в папке волости на Диске (правило 02.12.2026); без него — только запасная копия
a = ap.parse_args()

vf = P('data/villages', a.mesto + '.json')
if not os.path.exists(vf): sys.exit(f'нет страницы места {vf}')

# --- чтение: колонки по заголовкам бланка
ws = openpyxl.load_workbook(a.xlsx, data_only=True).active
grid = [[('' if c is None else str(c).strip()) for c in r] for r in ws.iter_rows(values_only=True)]
hi = next(i for i, r in enumerate(grid) if any('Фамилия' in c for c in r))
H = grid[hi]
def col(*keys):
    for j, h in enumerate(H):
        if all(k.lower() in h.lower() for k in keys): return j
    return None
c_no, c_name, c_nar = col('№'), col('Фамилия'), col('Народност')
c_m, c_w, c_t, c_z = col('Мужск'), col('Женск'), col('Об'), col('Замечан')
num = lambda s: re.sub(r'\.0$', '', s)

out = []
for r in grid[hi + 1:]:
    g = lambda j: num(r[j]) if j is not None and j < len(r) else ''
    raw = re.sub(r'\s+', ' ', g(c_name)).strip()
    if not raw: continue
    fam, _, nm = raw.partition(' ')
    rest = [f'№ {g(c_no)}' if g(c_no) else '', g(c_nar),
            ', '.join(x for x in [f'муж. {g(c_m)}' if g(c_m) else '', f'жен. {g(c_w)}' if g(c_w) else '', f'всего {g(c_t)}' if g(c_t) else ''] if x)]
    z = g(c_z)
    if z and z not in ('—', '-', '–'): rest.append(z)
    out.append({'Год': '1926', 'Населённый пункт': a.as_, 'Место (id)': a.mesto, 'Фамилия': fam, 'Имя': nm,
                'Семья и прочее': '; '.join(x for x in rest if x), 'Как у автора': raw, 'Лист': a.list or a.delo, 'Дело': a.delo})

# --- общий CSV: строки этой деревни и этого дела заменяются
old = list(csv.DictReader(open(P(CSV), encoding='utf-8'))) if os.path.exists(P(CSV)) else []
old = [r for r in old if not (r['Место (id)'] == a.mesto and r['Дело'] == a.delo)]
pre = 'SD26-' + re.sub(r'[^a-z0-9]', '', a.mesto)[:10].upper() + '-'
for i, r in enumerate(out, 1): r['ID'] = f'{pre}{i:04d}'
os.makedirs(os.path.dirname(P(CSV)), exist_ok=True)
with open(P(CSV), 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, HEAD); w.writeheader(); w.writerows(old + out)

# --- документ на странице деревни
v = json.load(open(vf, encoding='utf-8'))
people = sum(int(x) for r in out for x in re.findall(r'всего (\d+)', r['Семья и прочее']))
n = len(out)
doc = {
    'key': KEY, 'type': 'list', 'kind': 'list', 'sheet': a.sheet, **({} if a.sheet else {'local': True}),
    'tab': {'ru': 'Домохозяева', 'be': 'Гаспадары', 'en': 'Householders'},
    'tabShort': {'ru': 'дом.', 'be': 'гасп.', 'en': 'hh.'},
    'title': {'ru': 'Список домохозяев (перепись 1926)', 'be': 'Спіс гаспадароў (перапіс 1926)', 'en': 'List of householders (1926 census)'},
    'year': '1926',
    'filter': {'col': 'Место (id)', 'vals': [a.mesto]},
    'cols': [{'ru': 'Фамилия', 'be': 'Прозвішча', 'en': 'Surname'}, {'ru': 'Имя и отчество', 'be': 'Імя і імя па бацьку', 'en': 'Name and patronymic'},
             {'ru': 'Народность и листки (муж., жен., всего)', 'be': 'Народнасць і лісткі (муж., жан., усяго)', 'en': 'Nationality and census sheets (male, female, total)'},
             {'ru': 'Дело', 'be': 'Справа', 'en': 'File'}],
    'description': {
        'ru': f'Всесоюзная перепись населения 1926 года, «Список домохозяев» (в документе — {a.as_}): домохозяин (как в бланке), народность и число личных листков, составленных на членов хозяйства, — мужского, женского и обоего пола. {n} хозяйств, {people} человек по листкам. Индекс набран вручную; записи как в источнике.',
        'be': f'Усесаюзны перапіс насельніцтва 1926 года, «Спіс гаспадароў» (у дакуменце — {a.as_}): гаспадар (як у бланку), народнасць і колькасць асабовых лісткоў, складзеных на членаў гаспадаркі, — мужчынскага, жаночага і абодвух полаў. {n} гаспадарак, {people} чалавек паводле лісткоў. Індэкс набраны ўручную; запісы як у крыніцы.',
        'en': f'1926 All-Union census, “List of householders” ({a.as_} in the document): head of household (as on the form), nationality and the number of personal census sheets filled in for the household — male, female and total. {n} households, {people} people by the sheets. The index was typed by hand; entries are as in the source.'},
    'households': n,
    'csv': {'zhiteli': CSV},
    'sources': [{'code': a.delo, 'doc': f'Перепись 1926 г., список домохозяев: {a.as_}', 'years': '1926', 'leaves': a.list, 'records': f'хозяйств {n}', 'link': ''}],
    'downloads': [{'label': 'CSV', 'href': CSV}],
    'senders': [{k: x for k, x in {'name': a.sender, 'uid': a.uid, 'sex': a.sex,
                 'what': {'ru': 'список домохозяев 1926', 'be': 'спіс гаспадароў 1926', 'en': 'list of householders, 1926'}}.items() if x}],
}
docs = [d for d in v.get('docs', []) if d.get('key') != KEY]
v['docs'] = docs + [doc]
open(vf, 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False, indent=1) + '\n')
print(f'{a.mesto}: {n} хозяйств, {people} человек; ручная индексация — {n} строк → {n // 3} грош.')
