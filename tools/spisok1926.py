#!/usr/bin/env python3
"""Шаблон «Список домохозяев 1926 года» (решение автора 01.12.2026: таких списков будет много)
и «Список хозяйств на 1 января 1925 года» (--form 1925; 02.12.2026).

Перепись 1926 г., бланк «Список домохозяев» (№ по пор. · Фамилия, имя и отчество домохозяина · Народность ·
личных листков муж./жен./об. пола · Замечания). Один общий CSV на все деревни — data/docs/sd1926/zhiteli.csv;
на странице деревни — вкладка «Домохозяева 1926» (документ type list, kind list, фильтр по «Месту (id)»).
Записи — как в присланной таблице: ничего не исправляем, «(?)» и пометки вида «(3 исправлено на 4)» остаются.

С 02.12.2026 (правило автора: у каждого документа своя Google-таблица) каждый список — отдельный документ:
ключ sd1926-<id места> / sx1925-<id места>, CSV data/docs/sd1926/<id>.csv / data/docs/sx1925/<id>.csv.
Первый список (Дуброва Котовского с/с) остаётся под ключом sd1926 в общем zhiteli.csv (--key sd1926 --csv data/docs/sd1926/zhiteli.csv).
Бланк 1925: № · ФИО · национальность · земля (да/нет) · черезполосно/отрубом/хутором · посев · всего душ · грамотных ·
отсутствующих · скот (раб. лошади, жеребята, волы, коровы, телки и бычки, свиньи, овцы) · молотилки (конные, ручные) · веялки;
у хуторов бывает только до «Всего душ». Прочерки в числах не выводятся.

Запуск (повторный запуск для той же деревни и того же дела заменяет её строки):
  python3 tools/spisok1926.py ФАЙЛ.xlsx --mesto <id деревни> --as "Название как в документе" \
      --delo "НАРБ, ф. 30, оп. 2, д. 6204" --sender "Имя на сайте" --uid <UID> [--sex m|f] [--list "л. 15"] [--form 1925]
  (--delo можно не давать, если шифр неизвестен: тогда в «Дело» — «шифр не указан»)
Печатает число строк и гроши за ручную индексацию (1 за 3). Затем — tools/added.py, как обычно."""
import argparse, csv, json, os, re, sys
import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
HEAD = ['ID', 'Год', 'Населённый пункт', 'Место (id)', 'Фамилия', 'Имя', 'Семья и прочее', 'Как у автора', 'Лист', 'Дело']

ap = argparse.ArgumentParser()
ap.add_argument('xlsx'); ap.add_argument('--mesto', required=True); ap.add_argument('--as', dest='as_', required=True)
ap.add_argument('--delo', default=''); ap.add_argument('--sender', required=True); ap.add_argument('--uid', default='')
ap.add_argument('--sex', default='m'); ap.add_argument('--list', default='')
ap.add_argument('--sheet', default='')   # id Google-таблицы списка в папке волости на Диске (правило 02.12.2026); без него — только запасная копия
ap.add_argument('--form', default='1926', choices=['1926', '1925'])
ap.add_argument('--key', default=''); ap.add_argument('--csv', default='')
a = ap.parse_args()
Y = a.form
BASE = 'sd1926' if Y == '1926' else 'sx1925'
KEY = a.key or f'{BASE}-{a.mesto}'
CSV = a.csv or f'data/docs/{BASE}/{a.mesto}.csv'
DELO = a.delo or 'шифр не указан'

vf = P('data/villages', a.mesto + '.json')
if not os.path.exists(vf): sys.exit(f'нет страницы места {vf}')

# --- чтение: колонки по заголовкам бланка
ws = openpyxl.load_workbook(a.xlsx, data_only=True).active
grid = [[('' if c is None else str(c).strip()) for c in r] for r in ws.iter_rows(values_only=True)]
hi = next(i for i, r in enumerate(grid) if any('фамилия' in c.lower() for c in r))   # бывает и «ФАМИЛИЯ» (04.12.2026)
H = grid[hi]
def col(*keys):
    for j, h in enumerate(H):
        if all(k.lower() in h.lower() for k in keys): return j
    return None
c_no, c_name = col('№'), col('Фамилия')
c_nar = col('Народност') if col('Народност') is not None else col('Национальн')
c_m, c_w, c_t, c_z = col('Мужск'), col('Женск'), col('Об'), col('Замечан')
c_l = col('Лист')   # лист у каждой строки (04.12.2026); иначе --list на весь список
if c_z is None and Y == '1925': c_z = col('промысл')   # бланк 1925, гр. 22: промыслы, ремёсла (04.12.2026)
num = lambda s: re.sub(r'\.0$', '', s)
# бланк 1925: (заголовок, как писать в «Семья и прочее»)
F25 = [(('землю',), 'землю: {}'), (('Пользуется',), '{}'), (('посев',), 'посев: {}'), (('Всего душ',), 'душ {}'),
       (('грамотных',), 'грамотных {}'), (('отсутствующ',), 'отсутствующих {}'), (('Рабочих лошадей',), 'раб. лошадей {}'),
       (('Жеребят',), 'жеребят {}'), (('Рабочих волов',), 'раб. волов {}'), (('Коров',), 'коров {}'), (('Телок',), 'телок и бычков {}'),
       (('Свиней',), 'свиней {}'), (('Овец',), 'овец {}'), (('Конных',), 'молотилок конных {}'), (('Ручных',), 'молотилок ручных {}'),
       (('Веялок',), 'веялок {}'), (('Занятых',), 'занятых лиц {}')]   # «число занятых лиц» при промысле (04.12.2026)
C25 = [(col(*k), f) for k, f in F25] if Y == '1925' else []
DASH = ('—', '-', '–', '', 'графа не заполнена')   # пометка индексатора, не текст источника

out = []
for r in grid[hi + 1:]:
    g = lambda j: num(re.sub(r'[\u200b\ufeff]', '', r[j])).strip() if j is not None and j < len(r) else ''
    raw = re.sub(r'\s+', ' ', g(c_name)).strip()
    if not raw or raw.lower().startswith('итого'): continue
    fam, _, nm = raw.partition(' ')
    if Y == '1926':
        rest = [f'№ {g(c_no)}' if g(c_no) else '', g(c_nar),
                ', '.join(x for x in [f'муж. {g(c_m)}' if g(c_m) else '', f'жен. {g(c_w)}' if g(c_w) else '', f'всего {g(c_t)}' if g(c_t) else ''] if x)]
    else:
        rest = [f'№ {g(c_no)}' if g(c_no) else '', g(c_nar)] + [f.format(g(j)) for j, f in C25 if j is not None and g(j) not in DASH]
    z = g(c_z)
    if z and z not in DASH: rest.append(z)
    out.append({'Год': Y, 'Населённый пункт': a.as_, 'Место (id)': a.mesto, 'Фамилия': fam, 'Имя': nm,
                'Семья и прочее': '; '.join(x for x in rest if x), 'Как у автора': raw, 'Лист': g(c_l) or a.list or a.delo, 'Дело': DELO})

# --- общий CSV: строки этой деревни и этого дела заменяются
old = list(csv.DictReader(open(P(CSV), encoding='utf-8'))) if os.path.exists(P(CSV)) else []
old = [r for r in old if not (r['Место (id)'] == a.mesto and r['Дело'] == DELO)]
pre = ('SD26-' if Y == '1926' else 'SX25-') + re.sub(r'[^a-z0-9]', '', a.mesto)[:10].upper() + '-'
for i, r in enumerate(out, 1): r['ID'] = f'{pre}{i:04d}'
os.makedirs(os.path.dirname(P(CSV)), exist_ok=True)
with open(P(CSV), 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, HEAD); w.writeheader(); w.writerows(old + out)

# --- документ на странице деревни
v = json.load(open(vf, encoding='utf-8'))
people = sum(int(x) for r in out for x in re.findall(r'(?:всего|душ) (\d+)', r['Семья и прочее']))
n = len(out)
if Y == '1926':
    T = {'tab': {'ru': 'Домохозяева', 'be': 'Гаспадары', 'en': 'Householders'}, 'tabShort': {'ru': 'дом.', 'be': 'гасп.', 'en': 'hh.'},
         'title': {'ru': 'Список домохозяев (перепись 1926)', 'be': 'Спіс гаспадароў (перапіс 1926)', 'en': 'List of householders (1926 census)'},
         'col3': {'ru': 'Народность и листки (муж., жен., всего)', 'be': 'Народнасць і лісткі (муж., жан., усяго)', 'en': 'Nationality and census sheets (male, female, total)'},
         'description': {
        'ru': f'Всесоюзная перепись населения 1926 года, «Список домохозяев» (в документе — {a.as_}): домохозяин (как в бланке), народность и число личных листков, составленных на членов хозяйства, — мужского, женского и обоего пола. {n} хозяйств, {people} человек по листкам. Индекс набран вручную; записи как в источнике.',
        'be': f'Усесаюзны перапіс насельніцтва 1926 года, «Спіс гаспадароў» (у дакуменце — {a.as_}): гаспадар (як у бланку), народнасць і колькасць асабовых лісткоў, складзеных на членаў гаспадаркі, — мужчынскага, жаночага і абодвух полаў. {n} гаспадарак, {people} чалавек паводле лісткоў. Індэкс набраны ўручную; запісы як у крыніцы.',
        'en': f'1926 All-Union census, “List of householders” ({a.as_} in the document): head of household (as on the form), nationality and the number of personal census sheets filled in for the household — male, female and total. {n} households, {people} people by the sheets. The index was typed by hand; entries are as in the source.'},
         'src': f'Перепись 1926 г., список домохозяев: {a.as_}',
         'what': {'ru': 'список домохозяев 1926', 'be': 'спіс гаспадароў 1926', 'en': 'list of householders, 1926'}}
else:
    J = ' '.join(r['Семья и прочее'] for r in out)
    has = lambda *w: any(x in J for x in w)
    xr = [x for x, ok in [('грамотных и отсутствующих', has('грамотных', 'отсутствующих')), ('голов скота', has('лошадей', 'коров', 'свиней', 'овец', 'жеребят', 'волов', 'телок')), ('молотилок и веялок', has('молотилок', 'веялок'))] if ok]
    xb = {'грамотных и отсутствующих': 'пісьменных і адсутных', 'голов скота': 'галоў жывёлы', 'молотилок и веялок': 'малатарняў і веялак'}
    xe = {'грамотных и отсутствующих': 'literate and absent persons', 'голов скота': 'livestock', 'молотилок и веялок': 'threshers and winnowers'}
    X = {'ru': ''.join(', ' + x for x in xr), 'be': ''.join(', ' + xb[x] for x in xr), 'en': ''.join(', ' + xe[x] for x in xr)}
    T = {'tab': {'ru': 'Хозяйства', 'be': 'Гаспадаркі', 'en': 'Households'}, 'tabShort': {'ru': 'хоз.', 'be': 'гасп.', 'en': 'hh.'},
         'title': {'ru': 'Список хозяйств на 1 января 1925 г.', 'be': 'Спіс гаспадарак на 1 студзеня 1925 г.', 'en': 'List of households as of 1 January 1925'},
         'col3': {'ru': 'Национальность, земля, душ, скот', 'be': 'Нацыянальнасць, зямля, душ, жывёла', 'en': 'Nationality, land, persons, livestock'},
         'description': {
        'ru': f'«Список хозяйств на 1 января 1925 года с краткими сведениями о них» (в документе — {a.as_}): домохозяин (как в списке), национальность, есть ли земля и посев, как пользуется землёй (черезполосно, отрубом, хутором), всего душ{X['ru']}. {n} хозяйств, {people} душ. Индекс набран вручную; записи как в источнике.',
        'be': f'«Спіс гаспадарак на 1 студзеня 1925 года з кароткімі звесткамі пра іх» (у дакуменце — {a.as_}): гаспадар (як у спісе), нацыянальнасць, ці ёсць зямля і пасеў, як карыстаецца зямлёй (церазпалосна, адрубам, хутарам), усяго душ{X['be']}. {n} гаспадарак, {people} душ. Індэкс набраны ўручную; запісы як у крыніцы.',
        'en': f'“List of households as of 1 January 1925 with brief information on them” ({a.as_} in the document): head of household (as in the list), nationality, whether the household has land and a field crop, how the land is held (in strips, as an otrub or a khutor), total persons{X['en']}. {n} households, {people} persons. The index was typed by hand; entries are as in the source.'},
         'src': f'Список хозяйств на 1 января 1925 г.: {a.as_}',
         'what': {'ru': 'список хозяйств 1925', 'be': 'спіс гаспадарак 1925', 'en': 'list of households, 1925'}}
doc = {
    'key': KEY, 'type': 'list', 'kind': 'list', 'sheet': a.sheet, **({} if a.sheet else {'local': True}),
    'tab': T['tab'], 'tabShort': T['tabShort'], 'title': T['title'], 'year': Y,
    'filter': {'col': 'Место (id)', 'vals': [a.mesto]},
    'cols': [{'ru': 'Фамилия', 'be': 'Прозвішча', 'en': 'Surname'}, {'ru': 'Имя и отчество', 'be': 'Імя і імя па бацьку', 'en': 'Name and patronymic'},
             T['col3'], {'ru': 'Лист', 'be': 'Ліст', 'en': 'Page'} if (a.list or c_l is not None) else {'ru': 'Дело', 'be': 'Справа', 'en': 'File'}],
    'description': T['description'],
    'households': n,
    'csv': {'zhiteli': CSV},
    'sources': [{'code': DELO, 'doc': T['src'], 'years': Y, 'leaves': a.list or ', '.join(dict.fromkeys(r['Лист'] for r in out if c_l is not None and r['Лист'])), 'records': f'хозяйств {n}', 'link': ''}],
    'downloads': [{'label': 'CSV', 'href': CSV}],
    'senders': [{k: x for k, x in {'name': a.sender, 'uid': a.uid, 'sex': a.sex, 'what': T['what']}.items() if x}],
}
docs = [d for d in v.get('docs', []) if d.get('key') != KEY]
v['docs'] = docs + [doc]
open(vf, 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False, indent=1) + '\n')
print(f'{KEY}: {n} хозяйств, {people} человек; ручная индексация — {n} строк → {n // 3} грош.')
