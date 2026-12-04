#!/usr/bin/env python3
"""Списки избирателей 1935 и 1938 (польские гмины; год — "year" в конфиге) — по образцу Раковского участка № 35 (rak-1935).

Конфиг tools/izb/<key>.json: шифр, номер участка, описание на трёх языках, отправители, места
(«как в документе» → место сайта: id, ru, be, osm, kind, volost, q — сопоставление неуверенное).
Входной файл:
  * .docx — строки «N. Фамилия Имя ГОД занятие место, с какого времени»; заголовки-абзацы — населённые пункты
    (названия из конфига `heads`), «лист N»/«лист Nоб» — листы; «- …» и «Вписаны дополнительно» — дописанные строки;
  * .xlsx — таблица «Data» (шаблон с колонками «Фамилия*», «Имя*», «Рождение*», «Тип полностью», «Название*» …).
Записи — как в файле: ничего не исправляем. Пометка набора «Неуверенное чтение: …» → «(?)» у названного поля.
Пишет запасную копию по шаблону РС (data/docs/<key>/zhiteli.csv, itogi.csv, familii.csv), downloads/<key>-dlya-ii.txt,
документ на страницах мест (data/villages/<id>.json, data/villages.json) и места в волости (data/spravochnik/volosti.json).

Запуск: python3 tools/izbirateli.py ФАЙЛ tools/izb/<key>.json [--sheet ID]
Несколько дел в одной Google-таблице (по листу на дело): в конфиге "sheetTab": "<лист>"; таблицу собирает tools/izbirateli_google.py.
Печатает число строк, уникальных строк и мест."""
import argparse, collections, csv, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(R, *a)
ap = argparse.ArgumentParser(); ap.add_argument('file'); ap.add_argument('cfg'); ap.add_argument('--sheet', default='')
a = ap.parse_args()
C = json.load(open(a.cfg, encoding='utf-8'))
KEY, PFX, CODE, YEAR = C['key'], C['prefix'], C['code'], int(C.get('year', 1935))
PLACES = {p['id']: p for p in C['places']}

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

MALE_A = {'Kuźma', 'Kuzma', 'Bonawentura', 'Barnaba', 'Jarema', 'Sawa', 'Nikita', 'Mina', 'Foma', 'Ilja', 'Łuka', 'Kosma', 'Zosima', 'Ilia', 'Jona'}
def sex(name, fam):
    n = re.sub(r'[^\wąćęłńóśźż]', '', (name.split() or [''])[0])
    if n and n not in ('', '?'):
        return 'Ж' if n.endswith('a') and n not in MALE_A else 'М'
    return 'Ж' if re.search(r'(ska|cka|dzka|owa|ewa|ina|yna|a)$', fam) else 'М'

S = lambda v: '' if v is None else re.sub(r'\.0$', '', str(getattr(v, 'text', v))).strip()   # ArrayFormula → её текст («=1935-V6»)
rows = []   # dict: place, cat, fam, name, otch, born, age, dvor, pol, list, sort
HEADS = C.get('heads', {})   # заголовок в документе → [id места, категория] или "skip"
def head_of(t):
    t = t.strip().rstrip(':').strip()
    if t in HEADS: return HEADS[t]
    sys.exit(f'нет заголовка «{t}» в {a.cfg} (heads)')

if a.file.endswith('.docx'):
    import docx
    cur, leaf, skip = None, '', True
    for p in docx.Document(a.file).paragraphs:
        t = p.text.strip()
        if not t: continue
        m = re.match(r'^лист\s+(\S+)$', t)
        if m: leaf = m.group(1); continue
        m = re.match(r'^(?:(\d+)\.|-)\s*(.*)$', t)
        if m and not skip:
            body = m.group(2).strip()
            if body in C.get('drop', []) or not re.search(r'[A-Za-zĄ-ż]{2}', body.split(',')[0]): continue   # строка без данных (обрезана на скане)
            mm = re.match(r'^(\S+)\s+(.*?)\s*((?<![\d.])\d[\d.?]*\d(?:\(\d+\))?|\d)(?=\s|$)\s*(.*)$', re.sub(r'([a-ząćęłńóśźż])(\d{4})\b', r'\1 \2', body))
            if not mm: sys.exit('не разобрана строка №' + (m.group(1) or '-'))
            fam, nm, num, rest = mm.groups()
            nm = nm.split(); name, otch = (nm[0] if nm else ''), ' '.join(nm[1:])
            born, age = (num, '') if len(num) >= 3 else ('', num)
            pid, cat = cur
            if pid == 'by-text':   # дописанные строки: место по тексту строки
                for k, v in C['byText'].items():
                    if k in rest: pid, cat = v; break
                else: sys.exit('нет места для дописанной строки: ' + rest[:60])
            rows.append({'place': pid, 'cat': cat, 'fam': fam, 'name': name, 'otch': otch, 'born': born, 'age': age, 'dvor': '',
                         'pol': body, 'list': f'{CODE}, л. {leaf}' if leaf else CODE})
            continue
        if skip and (m or t.strip().rstrip(':').strip() not in HEADS): continue   # состав комиссии и т. п. — до следующего заголовка
        h = head_of(t) if t not in C.get('ignore', []) else 'ignore'
        if h == 'ignore': continue
        if h == 'skip': skip = True; continue
        skip = False; cur = h
else:
    import openpyxl
    ws = openpyxl.load_workbook(a.file, read_only=True)['Data']
    grid = list(ws.iter_rows(values_only=True))
    H1, H2 = grid[0], grid[1]
    def col(name):
        for j, h in enumerate(H2):
            if S(h) == name: return j
        for j, h in enumerate(H1):
            if S(h) == name: return j
        sys.exit('нет колонки ' + name)
    cPg, cFam, cName, cBorn, cAge, cDom, cTyp, cNaz, cProf, cDop, cKom = (col('Страница'), col('Фамилия*'), col('Имя*'), col('Рождение*'), col('Возраст'),
        col('Номер семьи или дома.'), col('Тип полностью'), col('Название*'), col('Профессия / Служба'), col('Доп. Информация/проживают'), col('Комментарий наборщика'))
    MAPX = C['xlsxPlaces']   # «Тип Название» → [id, категория]; «*» — по умолчанию
    for r in grid[2:]:
        if S(r[col('Фонд')]) != CODE.split()[-1].split('-')[0]: continue
        fam, name = S(r[cFam]), S(r[cName])
        born = S(r[cBorn]); age = S(r[cAge])
        calc = bool(re.match(r'^=\d{4}-V\d+$', born)) and age.isdigit()   # «=1938-V12» — год рождения по возрасту (колонка V той же строки): считаем ГОД − возраст
        bp = ''
        if calc: bp = 'l.' + age; born = str(YEAR - int(age))
        elif born.startswith('='): born = age + '?' if age else ''   # «=1935-V» — неразборчивый год: в наборе только первые цифры
        q = S(r[cKom]).lower()
        if 'неуверенное' in q:
            if 'фамили' in q: fam += ' (?)'
            if 'имя' in q: name += ' (?)'
            if 'возраст' in q or 'год' in q: born = (born + ' (?)').strip()
        typ, naz = S(r[cTyp]), S(r[cNaz])
        pid, cat = MAPX.get(f'{typ} {naz}') or MAPX.get('=' + naz) or MAPX['*']   # точно «тип название», иначе по названию («=название»), иначе по умолчанию
        cat = cat or (f'{typ} {naz}'.strip() if C.get('catTyp') and typ != 'miasto' else naz)
        vyb = ''
        if 'зачёркнут' in q:   # пометка в самом списке (красным): «zmarł», «opuścił miejsce» …
            m = re.search(r'красным:\s*«([^»]+)»', S(r[cKom])); vyb = 'зачёркнуто' + (': ' + m.group(1) if m else '')
        dom = S(r[cDom])
        pol = ' '.join(x for x in [S(r[cFam]), S(r[cName]), (bp or (S(r[cBorn]) if not S(r[cBorn]).startswith('=') else (age + '…' if age else ''))), S(r[cProf]),
                                    naz if typ == 'miasto' else f'{typ} {naz}', ('d. №' + dom) if dom else ''] if x) + (', ' + S(r[cDop]) if S(r[cDop]) else '')
        rows.append({'place': pid, 'cat': cat, 'fam': fam, 'name': name, 'otch': '', 'born': born, 'age': age if calc else '', 'dvor': dom, 'pol': pol, 'vyb': vyb,
                     'list': f'{CODE}, л. {S(r[cPg])}' if S(r[cPg]) else CODE})

uniq = {(x['fam'], x['name'], x['otch'], x['born'], x['age'], x['pol']) for x in rows}
HEAD = ['ID', 'Ревизия', 'Год', '№', 'Населённый пункт', 'Категория', 'Двор', 'Прежн. №', 'Фамилия (как в сказке)', 'Фамилия (норм.)', 'Имя', 'Отчество',
        'Родство', 'Пол', 'Лет прежн.', 'Выбыл', 'Лет ныне', 'Год рожд. (расч.)', 'Польск.', 'Лист', 'Проверено']
out, num, used = [], collections.Counter(), collections.OrderedDict()
for i, x in enumerate(rows, 1):
    p = PLACES[x['place']]; used.setdefault(p['id'], p); num[p['ru']] += 1
    out.append({'ID': f'{PFX}-{i:04d}', 'Ревизия': str(YEAR), 'Год': str(YEAR), '№': str(num[p['ru']]), 'Населённый пункт': p['ru'], 'Категория': x['cat'], 'Двор': x['dvor'],
                'Прежн. №': '', 'Фамилия (как в сказке)': x['fam'], 'Фамилия (норм.)': x['fam'].replace(' (?)', ''), 'Имя': x['name'], 'Отчество': x['otch'], 'Родство': '',
                'Пол': sex(x['name'], x['fam']), 'Лет прежн.': '', 'Выбыл': x.get('vyb', ''), 'Лет ныне': x['age'], 'Год рожд. (расч.)': x['born'], 'Польск.': x['pol'],
                'Лист': x['list'], 'Проверено': 'да'})
D = P('data/docs', KEY); os.makedirs(D, exist_ok=True)
def wcsv(path, head, rs):
    with open(path, 'w', encoding='utf-8', newline='') as f: w = csv.DictWriter(f, head); w.writeheader(); w.writerows(rs)
wcsv(os.path.join(D, 'zhiteli.csv'), HEAD, out)
it = [{'Ревизия': str(YEAR), 'Год': str(YEAR), 'Населённый пункт': p['ru'], 'Раздел': 'избиратели', 'М': sum(1 for x in out if x['Населённый пункт'] == p['ru'] and x['Пол'] == 'М'),
       'Ж': sum(1 for x in out if x['Населённый пункт'] == p['ru'] and x['Пол'] == 'Ж'), 'Лист': '', 'Итог в сказке': '', 'Сходится с индексом': 'весь список'} for p in used.values()]
wcsv(os.path.join(D, 'itogi.csv'), ['Ревизия', 'Год', 'Населённый пункт', 'Раздел', 'М', 'Ж', 'Лист', 'Итог в сказке', 'Сходится с индексом'], it)
fam = collections.defaultdict(collections.Counter)
for x in out:
    if x['Фамилия (норм.)'] and x['Фамилия (норм.)'] != '?': fam[x['Фамилия (норм.)']][x['Населённый пункт']] += 1
wcsv(os.path.join(D, 'familii.csv'), ['Фамилия (норм.)', 'Ревизия: НП, строк', 'Как в сказке (рус. / польск.)'],
     [{'Фамилия (норм.)': f, 'Ревизия: НП, строк': f'{YEAR}: ' + '; '.join(f'{k} {v}' for k, v in c.most_common()), 'Как в сказке (рус. / польск.)': f} for f, c in sorted(fam.items())])

T = C['doc']; n = len(out)
desc = {l: T['description'][l].replace('{N}', f'{n:,}'.replace(',', ' ' if l != 'en' else ',')).replace('{M}', str(len(used))) for l in ('ru', 'be', 'en')}
open(P('downloads', f'{KEY}-dlya-ii.txt'), 'w', encoding='utf-8').write(
    f"# {T['title']['ru']} — {T['subtitle']['ru']}\n\n{desc['ru']}\n\nПолная выгрузка Google-таблицы документа; записи даны как в источнике.\n\n## Sheet name: Жители\n"
    + open(os.path.join(D, 'zhiteli.csv'), encoding='utf-8').read())

osm = {o['osm_id']: o for o in csv.DictReader(open(P('data/spravochnik/osm-mesta.tsv'), encoding='utf-8'), delimiter='\t')}
U = json.load(open(P('data/spravochnik/uezdy.json'), encoding='utf-8')); VOLS = json.load(open(P('data/spravochnik/volosti.json'), encoding='utf-8'))
GUB = ('Виленская губерния', 'Віленская губерня', 'Vilna governorate')
def reg_of(p):
    if C.get('region'): return C['region']   # свой текст региона (например «Раковская гмина, Воложинский повет (1938)»)
    w = VOLS[p.get('volost', C['volost'])]; u = U[w['uezd']]
    return {l: ', '.join(x for x in [w[l], u[l], GUB[i]] if x) for i, l in enumerate(('ru', 'be', 'en'))}
KIND = {'village': {'ru': 'деревня', 'be': 'вёска', 'en': 'village'}, 'town': {'ru': 'местечко', 'be': 'мястэчка', 'en': 'small town'},
        'estate': {'ru': 'имение', 'be': 'маёнтак', 'en': 'estate'}, 'folwark': {'ru': 'фольварк', 'be': 'фальварак', 'en': 'folwark'},
        'zasc': {'ru': 'застенок', 'be': 'засценак', 'en': 'hamlet'}, 'osada': {'ru': 'осада', 'be': 'асада', 'en': 'settlement'}, 'forest': {'ru': 'лесничество', 'be': 'лясніцтва', 'en': 'forestry'}}
VP = P('data/villages.json'); V = json.load(open(VP, encoding='utf-8')); have = {v['id']: i for i, v in enumerate(V)}
srcs = [{'code': T['srcCode'], 'doc': T['srcDoc'], 'years': str(YEAR), 'leaves': T['leaves'], 'records': f'избиратели {n}', 'link': ''}]
what = {'ru': f'список избирателей {YEAR}', 'be': f'спіс выбаршчыкаў {YEAR}', 'en': f'voter list of {YEAR}'}
senders = [{'name': s['name'], 'uid': s['uid'], 'sex': s.get('sex', 'm'), 'what': what} for s in C['senders']]
sibs = list(used)
for pid, p in used.items():
    rs = [x for x in out if x['Населённый пункт'] == p['ru']]
    rev = {'key': KEY, 'year': YEAR, 'kind': 'list', 'state': 'indexed', 'n': len(rs), 'households': len({x['Двор'] for x in rs if x['Двор']}),
           'm': sum(1 for x in rs if x['Пол'] == 'М'), 'f': sum(1 for x in rs if x['Пол'] == 'Ж')}
    name = {'ru': p['ru'], 'be': p['be'], 'en': p.get('en') or latBe(p['be'])}
    alt = ' '.join(dict.fromkeys([p['ru'], p['be'], name['en']] + p.get('alt', [])))
    region = reg_of(p)
    if pid in have:
        v = V[have[pid]]; v['revisions'] = [x for x in v.get('revisions', []) if x.get('key') != KEY] + [rev]; v['page'] = True
    else:
        o = osm.get(p.get('osm', ''))
        V.append({'id': pid, 'name': name, 'kind': KIND[p.get('kind', 'village')], 'lat': round(float(o['lat']), 6) if o else None, 'lng': round(float(o['lon']), 6) if o else None,
                  'parish': None, 'revisions': [rev], 'page': True, 'alt': alt, 'region': region}); have[pid] = len(V) - 1
    doc = {'key': KEY, 'type': 'revision', 'sheet': a.sheet, 'title': T['title'], 'subtitle': T['subtitle'], 'description': desc,
           'tab': {'ru': f'Список избирателей {YEAR}', 'be': f'Спіс выбаршчыкаў {YEAR}', 'en': f'Voter list {YEAR}'}, 'tabShort': {'ru': 'изб.', 'be': 'выб.', 'en': 'voters'},
           'csv': {'zhiteli': f'data/docs/{KEY}/zhiteli.csv', 'itogi': f'data/docs/{KEY}/itogi.csv', 'familii': f'data/docs/{KEY}/familii.csv'},
           'downloads': [{'label': 'Для ИИ (TXT)', 'href': f'downloads/{KEY}-dlya-ii.txt', 'primary': True}, {'label': 'Excel', 'href': 'xlsx'}, {'label': 'CSV', 'href': f'data/docs/{KEY}/zhiteli.csv'}],
           'year': str(YEAR), 'filter': {'col': 'Населённый пункт', 'vals': [p['ru']], 'main': [p['ru']]}, 'findKeys': None, 'siblings': sibs, 'srcYear': None,
           'leavesWord': None, 'catCol': 'Категория', 'placeInfo': None, 'finds': [], 'sources': srcs, 'senders': senders}
    if C.get('sheetTab'):   # общая таблица нескольких участков (слово автора 02.12.2026): записи — лист sheetTab, источники — строка своего шифра
        doc.update({'sheetTab': C['sheetTab'], 'sheetShared': 1, 'srcWhere': f"A = '{T['srcCode']}'"})
    vf = P('data/villages', pid + '.json')
    j = json.load(open(vf, encoding='utf-8')) if os.path.exists(vf) else {'id': pid, 'name': name, 'kind': KIND[p.get('kind', 'village')], 'parish': None, 'alt': alt, 'region': region}
    if a.sheet == '' and os.path.exists(vf):   # перезапуск без --sheet не теряет id таблицы
        old = [d for d in j.get('docs', []) if d['key'] == KEY]
        if old and old[0].get('sheet'): doc['sheet'] = old[0]['sheet']
    j['docs'] = [d for d in j.get('docs', []) if d['key'] != KEY] + [doc]
    json.dump(j, open(vf, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(V, open(VP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

want = {'v:' + pid: p.get('volost', C['volost']) for pid, p in used.items() if not p.get('keepVolost')}
vt = open(P('data/spravochnik/volosti.json'), encoding='utf-8').read().split('\n')
for k, l in enumerate(vt):
    m = re.match(r'^ "([a-z0-9-]+)": (\{.*\}),?$', l)
    if not m: continue
    d = json.loads(m.group(2)); old = list(d['places'])
    d['places'] = [x for x in d['places'] if x not in want or want[x] == m.group(1)] + [t for t, w in want.items() if w == m.group(1) and t not in d['places']]
    if d['places'] != old: vt[k] = f' "{m.group(1)}": ' + json.dumps(d, ensure_ascii=False) + (',' if l.endswith(',') else '')
open(P('data/spravochnik/volosti.json'), 'w', encoding='utf-8').write('\n'.join(vt))
print(f'{KEY}: {n} строк, уникальных {len(uniq)}, мест {len(used)}: ' + ', '.join(f"{p['ru']} {sum(1 for x in out if x['Населённый пункт'] == p['ru'])}" for p in used.values()))
print('дедичество:', ', '.join('v:' + k for k, p in used.items() if not p.get('noDedich')))
