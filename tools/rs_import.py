#!/usr/bin/env python3
"""Шаблон РС: ревизская сказка из Excel отправителя (колонки «Год ревизии · Семья, № 9-й/10-й ревизии · Имение · Местечко · Фамилия ·
Имя, Отчество · Вид родства · Лета последней ревизии · Лета в <год> · Когда выбыл · Причина · страница») → запасная копия по шаблону РС
(data/docs/<key>/zhiteli.csv, itogi.csv, familii.csv; downloads/<key>-dlya-ii.txt) и документ <key>-<год> на страницах мест.

Места — в конфиге tools/rs/<key>.json: «как в сказке» (колонка «Местечко») → место сайта; новое место заводится со своей
точкой OSM (узел из data/spravochnik/osm-mesta.tsv) или без точки, и вносится в волость (data/spravochnik/volosti.json).
Записи — как в файле: ничего не исправляем, только обрезаем пробелы по краям. «Пол» — по родству, иначе по имени.

Запуск: python3 tools/rs_import.py ФАЙЛ.xlsx tools/rs/<key>.json --sender "Имя" --uid UID --sex f --sheet <id Google-таблицы или пусто>
  [--vid rs|inv|perepis] — инвентари и переписи «по стандарту РС» (02.12.2026): те же колонки, на сайте вкладка «инв.»/«список».
Обязательны только колонки «Фамилия» и «Имя» (и «Местечко»/«Населённый пункт», если мест в конфиге больше одного); остальных может не быть.
Обычно запускается через tools/zagruzka.py. Печатает число уникальных строк и гроши (ручная индексация, 1 за 3)."""
import argparse, csv, collections, fnmatch, json, os, re, sys
import openpyxl

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(R, *a)
ap = argparse.ArgumentParser()
ap.add_argument('xlsx'); ap.add_argument('cfg'); ap.add_argument('--sender', required=True); ap.add_argument('--uid', default='')
ap.add_argument('--sex', default='m'); ap.add_argument('--sheet', default=''); ap.add_argument('--list', default='')
ap.add_argument('--vid', default='rs', choices=['rs', 'inv', 'perepis'])
ap.add_argument('--merge', action='store_true', help='добавить год к уже внесённым годам документа (общий zhiteli.csv, 04.12.2026)')
ap.add_argument('--mesta-ok', action='store_true', help='места проверены (замечания tools/mesta_proverka.py приняты)')
ap.add_argument('--also', action='append', default=[])   # ещё отправители «Имя|uid|f» — в senders документа (04.12.2026: Возный показывал одного)
ap.add_argument('--ai', action='store_true')   # ИИ-индексация — без «Проверено»; ручная — «да» (правило автора 30.11.2026)
a = ap.parse_args()
C = json.load(open(a.cfg, encoding='utf-8'))
KEY, YEAR, PFX = C['key'], C['year'], C['prefix']
DK = f'{KEY}-{YEAR}'

def latBe(s):   # как latBe в assets/js/common.js
    SOFT, VOW = 'еёіюяь', 'аеёіоуыэюяў'; IOT = {'е': 'e', 'ё': 'o', 'ю': 'u', 'я': 'a'}; SOFTC = {'н': 'ń', 'с': 'ś', 'з': 'ź', 'ц': 'ć'}
    BASE = dict(zip('абвгґджзійкмнопрстуўфцчшыэ', ['a', 'b', 'v', 'h', 'g', 'd', 'ž', 'z', 'i', 'j', 'k', 'm', 'n', 'o', 'p', 'r', 's', 't', 'u', 'ŭ', 'f', 'c', 'č', 'š', 'y', 'e'])); BASE['х'] = 'ch'
    out = ''
    for i, ch in enumerate(s):
        lo = ch.lower(); up = ch != lo; prev = s[i - 1].lower() if i else ' '; nxt = (s[i + 1] if i + 1 < len(s) else ' ').lower()
        if lo in IOT: r = ('j' + IOT[lo]) if (prev in VOW or not prev.isalpha() or prev in "ь'’ў") else IOT[lo] if prev == 'л' else 'i' + IOT[lo]
        elif lo == 'і' and i and (prev in VOW or prev in "'’"): r = 'ji'
        elif lo == 'л': r = 'l' if nxt in SOFT else 'ł'
        elif lo in "ь'’": r = ''
        elif lo in SOFTC and nxt == 'ь': r = SOFTC[lo]
        else: r = BASE.get(lo, ch)
        if up and r: r = r[0].upper() + r[1:]
        out += r
    return out

# --- места
osm = {}
for o in csv.DictReader(open(P('data/spravochnik/osm-mesta.tsv'), encoding='utf-8'), delimiter='\t'): osm[o['osm_id']] = o
U = json.load(open(P('data/spravochnik/uezdy.json'), encoding='utf-8'))
VOLS = json.load(open(P('data/spravochnik/volosti.json'), encoding='utf-8'))
GUB = {'vilejski': ('Виленская губерния', 'Віленская губерня', 'Vilna governorate'), 'dzisnienski': ('Виленская губерния', 'Віленская губерня', 'Vilna governorate')}
def reg_of(p):   # волость места: своя (p['volost']) или общая документа
    w = VOLS[p.get('volost', C['volost'])]; u = U[w['uezd']]; g = GUB.get(w['uezd'], ('', '', ''))
    return {l: ', '.join(x for x in [w[l], u[l], g[i]] if x) for i, l in enumerate(('ru', 'be', 'en'))}
def place_of(src):
    s = (src or '').strip()
    for p in C['places']:
        for pat in p['as']:
            if s == pat or ('*' in pat and fnmatch.fnmatchcase(s, pat)): return p
    sys.exit(f'нет места для «{src}» в {a.cfg}')

# --- чтение
WB = openpyxl.load_workbook(a.xlsx, data_only=True)
ws = WB[a.list] if a.list else (WB['РС1858 под паролем'] if 'РС1858 под паролем' in WB.sheetnames else WB.worksheets[0])
grid = list(ws.iter_rows(values_only=True))
H = [str(h or '').strip() for h in grid[0]]
NONE = len(H) + 5   # нет такой колонки — пустая ячейка
def col(*alts, need=False):   # alts — варианты: строка или кортеж слов, все должны быть в заголовке
    for keys in alts:
        keys = (keys,) if isinstance(keys, str) else keys
        for j, h in enumerate(H):
            if all(k.lower() in h.lower() for k in keys): return j
    if need: sys.exit('нет колонки ' + ' / '.join(map(str, alts)) + ' — заголовки: ' + ' | '.join(H))
    return NONE
one_place = len(C['places']) == 1
cY, c9, c10, cEst, cPl, cFam, cName, cRel, cPrev, cNow, cOutY, cWhy, cPg = (col('Год ревизии', 'Год'), col('9-й', 'Прежн'), col('10-й', 'Двор', 'Семья'), col('Имение'),
    col('Местечко', 'Населённый пункт', 'Населенный пункт', 'Деревня', need=not one_place), col('Фамилия', need=True),
    col('Имя', need=True), col('родства', 'Родство', 'Отношение'), col('последней', 'Лет прежн'), col('Лета в', 'Лет ныне', 'Возраст', 'Лет'), col('Когда выбыл', 'Выбыл'), col('Причина'),
    col('страница', 'Лист', 'Стр'))
cRaw = col('Как написано')   # необязательная колонка: исходный текст клетки (свободная сводка → шаблон РС)
cHoz = col('Хозяйство')   # необязательная: земля, повинности, чинш — подсказка у двора (инвентари, 04.12.2026)
S = lambda v: '' if v is None else re.sub(r'\.0$', '', str(v)).strip()
FEM = {'свояченица', 'воспитанница', 'золовка', 'вдова', 'дочь', 'жена', 'сестра', 'мать', 'племянница', 'братовая', 'дядина', 'дидина', 'вдова', 'тетка', 'тётка', 'теща', 'тёща', 'внучка', 'незаконнорожденная', 'родственница', 'мачеха', 'падчерица', 'невестка', 'сноха'}
MAS = {'воспитанник', 'свояк', 'сын', 'брат', 'племянник', 'приемыш', 'приёмыш', 'дядя', 'зять', 'шурин', 'братанец', 'пасынок', 'отчим', 'отец', 'сват', 'внук', 'незаконнорожденный', 'начастник'}
MALE_A = {'Кузьма', 'Фома', 'Никита', 'Илья', 'Лука', 'Савва', 'Сава', 'Мина', 'Гришка', 'Данила', 'Михайла', 'Кузма', 'Иёна', 'Иона', 'Захария', 'Иеремия', 'Евзебия'}
def sex(rel, name):
    for w in reversed(re.findall(r'[а-яё]+', rel.lower())):
        if w in FEM: return 'Ж'
        if w in MAS: return 'М'
    n = (name.split() or [''])[0]
    if n in MALE_A or 'глава' in rel.lower(): return 'М'   # глава двора — мужчина (вдова — по «Виду родства»)
    return 'Ж' if re.search(r'[ая]$', n) and not re.search(r'(ка|ла|ша)$', n) else 'М'

out, uniq, places_used = [], set(), collections.OrderedDict()
for r in grid[1:]:
    r = list(r) + [None] * (NONE + 2 - len(r))
    cells = [S(r[j]) for j in (cY, c9, c10, cEst, cPl, cFam, cName, cRel, cPrev, cNow, cOutY, cWhy, cPg)]
    if sum(1 for x in cells if x) < 2: continue
    if all(x in ('', 'х') for x in cells[3:10]): continue   # строка-заглушка «х» (пропущенная семья)
    uniq.add(tuple(cells))
    p = place_of(S(r[cPl]))
    est, pl = S(r[cEst]), S(r[cPl])
    cat = ' · '.join(x for x in [est if est and est != 'Мядель' else '', pl] if x and x != 'х') or 'деревня не указана'
    nm = S(r[cName]).split(None, 1)
    prev, now = S(r[cPrev]), S(r[cNow])
    born = ''
    if re.fullmatch(r'\d+', now): born = str(YEAR - int(now))
    elif re.fullmatch(r'\d+', prev) and C.get('prevYear'): born = str(int(C['prevYear']) - int(prev))
    outv = ' '.join(x for x in [S(r[cOutY]), S(r[cWhy])] if x and x != '-')
    places_used.setdefault(p['id'], p)
    out.append({'Ревизия': str(YEAR), 'Год': str(YEAR), 'Населённый пункт': p['ru'], 'Категория': cat, 'Двор': S(r[c10]), 'Прежн. №': S(r[c9]),
                'Фамилия (как в сказке)': S(r[cFam]), 'Фамилия (норм.)': S(r[cFam]), 'Имя': nm[0] if nm else '', 'Отчество': nm[1] if len(nm) > 1 else '',
                'Родство': S(r[cRel]), 'Пол': sex(S(r[cRel]), S(r[cName])), 'Лет прежн.': prev, 'Выбыл': outv, 'Лет ныне': now, 'Год рожд. (расч.)': born,
                'Польск.': '', 'Как написано': S(r[cRaw]) if cRaw < len(H) else '', 'Хозяйство': S(r[cHoz]) if cHoz < len(H) else '', 'Лист': (('с. ' if 'стр' in H[cPg].lower() else '') + S(r[cPg])) if cPg < len(H) and S(r[cPg]) else '', 'Проверено': '' if a.ai else 'да'})
HEAD = ['ID', 'Ревизия', 'Год', '№', 'Населённый пункт', 'Категория', 'Двор', 'Прежн. №', 'Фамилия (как в сказке)', 'Фамилия (норм.)', 'Имя', 'Отчество',
        'Родство', 'Пол', 'Лет прежн.', 'Выбыл', 'Лет ныне', 'Год рожд. (расч.)', 'Польск.', 'Лист'] + (['Хозяйство'] if any(x['Хозяйство'] for x in out) else []) + ['Проверено'] + (['Как написано'] if any(x['Как написано'] for x in out) else [])
num = collections.Counter()
for i, x in enumerate(out, 1):
    x['ID'] = f'{PFX}-R{YEAR}-{i:04d}'; num[x['Населённый пункт']] += 1; x['№'] = str(num[x['Населённый пункт']])
D = P('data/docs', KEY); os.makedirs(D, exist_ok=True)
def wcsv(path, head, rows):
    with open(path, 'w', encoding='utf-8', newline='') as f: w = csv.DictWriter(f, head, extrasaction='ignore'); w.writeheader(); w.writerows(rows)
ALL = out
zp = os.path.join(D, 'zhiteli.csv')
if a.merge and os.path.exists(zp):   # другие годы документа остаются (общий zhiteli.csv)
    old = [x for x in csv.DictReader(open(zp, encoding='utf-8')) if x['Ревизия'] != str(YEAR)]
    ALL = sorted(old + out, key=lambda x: x['Ревизия'])
    for h in [h for h in old[0] if h not in HEAD] if old else []: HEAD.append(h)
wcsv(zp, HEAD, ALL)

# итоги: наличные (без «Выбыл», с возрастом ныне) по местам
present = lambda x: x['Лет ныне'] and not x['Выбыл']
it = [x for x in csv.DictReader(open(os.path.join(D, 'itogi.csv'), encoding='utf-8')) if x['Ревизия'] != str(YEAR)] if a.merge and os.path.exists(os.path.join(D, 'itogi.csv')) else []
for pid, p in places_used.items():
    rs = [x for x in out if x['Населённый пункт'] == p['ru']]
    it.append({'Ревизия': str(YEAR), 'Год': str(YEAR), 'Населённый пункт': p['ru'], 'Раздел': 'крестьяне', 'М': sum(1 for x in rs if present(x) and x['Пол'] == 'М'),
               'Ж': sum(1 for x in rs if present(x) and x['Пол'] == 'Ж'), 'Лист': '', 'Итог в сказке': '', 'Сходится с индексом': 'итог сказки в индексе не приведён'})
wcsv(os.path.join(D, 'itogi.csv'), ['Ревизия', 'Год', 'Населённый пункт', 'Раздел', 'М', 'Ж', 'Лист', 'Итог в сказке', 'Сходится с индексом'], it)
fam = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
for x in ALL:
    if x['Фамилия (норм.)'] and x['Фамилия (норм.)'] != 'х': fam[x['Фамилия (норм.)']][x['Ревизия']][x['Населённый пункт']] += 1
wcsv(os.path.join(D, 'familii.csv'), ['Фамилия (норм.)', 'Ревизия: НП, строк', 'Как в сказке (рус. / польск.)'],
     [{'Фамилия (норм.)': f, 'Ревизия: НП, строк': '; '.join(f'{y}: ' + ', '.join(f'{k} {v}' for k, v in c.most_common()) for y, c in sorted(ys.items())), 'Как в сказке (рус. / польск.)': f} for f, ys in sorted(fam.items())])

# --- описание документа
T = C['doc']
names = sorted(p['ru'] for p in places_used.values())
srcs = [{'code': T['code'], 'doc': T['srcDoc'], 'years': str(YEAR), 'leaves': T.get('leaves', ''), 'records': f'жители {len(out)}', 'link': T.get('link', '')}]
open(P('downloads', f'{KEY}-dlya-ii.txt'), 'w', encoding='utf-8').write(
    f"# {T['title']['ru']} — {T['subtitle']['ru']}\n\n{T['description']['ru']}\n\nПолная выгрузка Google-таблицы документа; «?» — неуверенное чтение, записи даны как в источнике.\n\n## Sheet name: Жители\n"
    + open(os.path.join(D, 'zhiteli.csv'), encoding='utf-8').read())

# --- места: villages.json и data/villages/<id>.json
VK = {'rs': 'rev', 'inv': 'inv', 'perepis': 'list'}[a.vid]   # вид на карте; страница — по шаблону РС (те же колонки)
VLABEL = {'inv': {'ru': f'инв. {YEAR}', 'be': f'інв. {YEAR}', 'en': f'inv. {YEAR}'}, 'perepis': {'ru': f'список {YEAR}', 'be': f'спіс {YEAR}', 'en': f'list {YEAR}'}}.get(a.vid)
TAB = {'inv': {'ru': 'Инвентарь', 'be': 'Інвентар', 'en': 'Inventory'}, 'perepis': {'ru': 'Перепись', 'be': 'Перапіс', 'en': 'Census'}}.get(a.vid)
TABS = {'inv': {'ru': 'инв.', 'be': 'інв.', 'en': 'inv.'}, 'perepis': {'ru': 'перепись', 'be': 'перапіс', 'en': 'census'}}.get(a.vid)
KWORD = {'inv': {'ru': 'инвентарь', 'be': 'інвентар', 'en': 'inventory'}, 'perepis': {'ru': 'перепись', 'be': 'перапіс', 'en': 'census'}}.get(a.vid)
VP = P('data/villages.json'); V = json.load(open(VP, encoding='utf-8')); have = {v['id']: i for i, v in enumerate(V)}
# проверка мест до записи (04.12.2026): адрес нового места — «название-волость»/«название-документ», дальние и неоднозначные привязки — спросить
sys.path.insert(0, P('tools')); import mesta_proverka
mesta_proverka.proverit([{'id': pid, 'ru': p['ru'], 'new': pid not in have, 'volost': None if p.get('noVolost') else p.get('volost', C['volost']),
    'lat': float(osm[p['osm']]['lat']) if p.get('osm') in osm else None, 'lng': float(osm[p['osm']]['lon']) if p.get('osm') in osm else None}
    for pid, p in places_used.items()], KEY, ok=a.mesta_ok)
KIND = {'village': {'ru': 'деревня', 'be': 'вёска', 'en': 'village'}, 'town': {'ru': 'местечко', 'be': 'мястэчка', 'en': 'small town'}}
sibs = list(places_used)
for pid, p in places_used.items():
    o = osm.get(p.get('osm', ''))
    lat, lng = (round(float(o['lat']), 6), round(float(o['lon']), 6)) if o else (None, None)
    name = {'ru': p['ru'], 'be': p['be'], 'en': latBe(p['be'])}
    alt = ' '.join(dict.fromkeys([p['ru'], p['be'], name['en']] + [re.sub(r'^(Имение|Имения|Менчененты|Сутоки|Кононово,)\s+', '', s) for s in p['as'] if s and '*' not in s and s not in ('х',) and 'Причисл' not in s] + p.get('alt', [])))
    rs = [x for x in out if x['Населённый пункт'] == p['ru']]
    rev = {'key': DK, 'year': YEAR, 'kind': VK, 'state': 'indexed', 'n': len(rs), 'households': len({x['Двор'] for x in rs if x['Двор']}),
           'm': sum(1 for x in rs if x['Пол'] == 'М'), 'f': sum(1 for x in rs if x['Пол'] == 'Ж')}
    region = reg_of(p)
    e = {'id': pid, 'name': name, 'kind': KIND[p.get('kind', 'village')], 'lat': lat, 'lng': lng, 'parish': None, 'revisions': [rev], 'page': True, 'alt': alt, 'region': region}
    if p.get('now'): e['nameNow'] = {'ru': p['now'][0], 'be': p['now'][1], 'en': latBe(p['now'][1])}
    if pid in have:   # место уже на сайте — только добавить ревизию
        v = V[have[pid]]; v['revisions'] = [x for x in v.get('revisions', []) if x.get('key') != DK] + [rev]; v.pop('manual', None)
    else: V.append(e); have[pid] = len(V) - 1
    if VLABEL: rev['label'] = VLABEL
    doc = {'key': DK, 'type': 'revision', 'sheet': a.sheet, 'title': T['title'], 'sheetByYear': True, 'subtitle': T['subtitle'], 'description': T['description'],
           'csv': {'zhiteli': f'data/docs/{KEY}/zhiteli.csv', 'itogi': f'data/docs/{KEY}/itogi.csv', 'familii': f'data/docs/{KEY}/familii.csv'}, 'finds': [], 'sources': srcs,
           'senders': [dict({'name': a.sender, 'sex': a.sex, 'what': T['what']}, **({'uid': a.uid} if a.uid else {}))] + [dict({'name': x.split('|')[0], 'sex': (x.split('|') + ['', ''])[2] or 'm', 'what': T['what']}, **({'uid': x.split('|')[1]} if len(x.split('|')) > 1 and x.split('|')[1] else {})) for x in a.also],
           'downloads': [{'label': 'Для ИИ (TXT)', 'href': f'downloads/{KEY}-dlya-ii.txt', 'primary': True}, {'label': 'Excel', 'href': 'xlsx'}, {'label': 'CSV', 'href': f'data/docs/{KEY}/zhiteli.csv'}],
           **({'kindWord': KWORD, 'tab': TAB, 'tabShort': TABS} if KWORD else {}), 'year': str(YEAR), 'filter': {'col': 'Населённый пункт', 'vals': [p['ru']], 'main': [p['ru']], 'year': str(YEAR)},
           'findKeys': None, 'siblings': sibs, 'srcYear': str(YEAR), 'leavesWord': {'ru': 'с.', 'be': 'с.', 'en': 'pp.'}, 'catCol': 'Категория', 'placeInfo': None}
    vf = P('data/villages', pid + '.json')
    j = json.load(open(vf, encoding='utf-8')) if os.path.exists(vf) else {'id': pid, 'name': e['name'], 'kind': e['kind'], 'parish': None, 'alt': alt, 'region': region}
    if p.get('now'): j['nameNow'] = e['nameNow']
    j['docs'] = [d for d in j.get('docs', []) if d['key'] != DK] + [doc]
    json.dump(j, open(vf, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(V, open(VP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# --- волости: место — в свою волость, из остальных убирается
want = {'v:' + pid: p.get('volost', C['volost']) for pid, p in places_used.items() if not p.get('noVolost')}
vt = open(P('data/spravochnik/volosti.json'), encoding='utf-8').read().split('\n')
for n, l in enumerate(vt):
    m = re.match(r'^ "([a-z0-9-]+)": (\{.*\}),?$', l)
    if not m: continue
    d = json.loads(m.group(2)); old = list(d['places'])
    d['places'] = [x for x in d['places'] if x not in want or want[x] == m.group(1)] + [t for t, w in want.items() if w == m.group(1) and t not in d['places']]
    if d['places'] != old: vt[n] = f' "{m.group(1)}": ' + json.dumps(d, ensure_ascii=False) + (',' if l.endswith(',') else '')
open(P('data/spravochnik/volosti.json'), 'w', encoding='utf-8').write('\n'.join(vt))

print(f'{DK}: {len(out)} строк, мест {len(places_used)}; уникальных строк файла {len(uniq)} → гроши {len(uniq) // 3} (1 за 3)')
print('волости:', dict(__import__('collections').Counter(want.values())))
print('дедичество:', ', '.join('v:' + k for k, p in places_used.items() if not p.get('noDedich')))
