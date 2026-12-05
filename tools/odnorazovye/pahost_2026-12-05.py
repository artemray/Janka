"""Ревизии Погоста — переподача Александра Клещенка (письмо 01.12.2026, загружено 05.12.2026).

- pgs-rev (1795, 1800, 1811) становится документом сайта без Google-таблицы: CSV = прежние строки с внесёнными правками
  посетителей (18 строк, сняты с сервера 05.12.2026 — work/pgs_pravki.json) + 9 новых мест 1795 г. (1128 строк, ID с 0980).
- Сорога (PGS-R1795-0906…0979) → документ jzl-rev-1795 «застенок Сорога», приход Языль; место — Сороги (sorahi), saroha убрана.
- Юрково (PGS-R1816-0001…0013) → документ psc-rev-1816, приход Песочно. ID прежние — правки посетителей остаются при строках.
- Гута — приход не установлен. Новые храмы: Языль (jazyl-carkva), Песочно (piasocna-carkva).
"""
import csv, io, json, math, os, re, sys
import openpyxl

R = '/home/claude/janka/'
os.chdir(R)
J = lambda p: json.load(open(p, encoding='utf-8'))
def W(p, o): json.dump(o, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
def wcsv(p, head, rows):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    s = io.StringIO(); w = csv.DictWriter(s, head, lineterminator='\n', extrasaction='ignore'); w.writeheader(); w.writerows(rows)
    open(p, 'w', encoding='utf-8').write(s.getvalue())
L3 = lambda ru, be, en: {'ru': ru, 'be': be, 'en': en}
src = open('tools/rs_import.py', encoding='utf-8').read()
exec(src[src.index('def latBe'):src.index('# --- места')])
UP = '/mnt/user-data/uploads/'
F_PAH = UP + '7912d21e-Pahost_revizskija_kazki_1795-1811.xlsx'

# ---------- 1. строки: прежние + правки ----------
OLD = list(csv.DictReader(open('data/docs/pgs-rev/zhiteli.csv', encoding='utf-8')))
HEAD = list(OLD[0].keys())
E = J('/home/claude/work/pgs_pravki.json')
for r in OLD:
    if r['ID'] in E: r.update(E[r['ID']])
by = {r['ID']: r for r in OLD}
num = lambda i: int(i.rsplit('-', 1)[1])
P1795 = [r for r in OLD if r['ID'].startswith('PGS-R1795-') and num(r['ID']) <= 905]
SAR = [r for r in OLD if r['ID'].startswith('PGS-R1795-') and 906 <= num(r['ID']) <= 979]
JUR = [r for r in OLD if r['ID'].startswith('PGS-R1816-')]
P1800 = [r for r in OLD if r['ID'].startswith('PGS-R1800-')]
P1811 = [r for r in OLD if r['ID'].startswith('PGS-R1811-')]
assert len(P1795) == 905 and len(SAR) == 74 and all(r['Населённый пункт'] == 'Сорога' for r in SAR) and len(JUR) == 13

# ---------- 2. новые места 1795 из файла (строки 906–2033) ----------
H = ['№', 'Лист', 'Кадр', 'Стр', 'НП', 'Категория', 'Двор', 'Прежн. №', 'Фамилия', 'Фамилия (норм.)', 'Имя', 'Отчество', 'Родство', 'Пол',
     'Лет прежн.', 'Выбыл', 'Лет ныне', 'Год рожд. (расч.)', 'Параллельная запись', 'Примечание']
wb = openpyxl.load_workbook(F_PAH, read_only=True)
X = [dict(zip(H, r)) for r in wb['1795'].iter_rows(values_only=True)][1:]
X = [x for x in X if x['№']]
assert len(X) == 2033
NEWX = X[905:]
clean = lambda s: re.sub(r'\s*\(.*\)\s*$', '', str(s or '')).strip()
DELO = {'Козлов Берег': '333-9-33', 'Быковичи': '333-9-33'}
S = lambda v: '' if v is None else str(v).strip()
def god(lt):
    m = re.match(r'^(\d+)', S(lt).replace('½', '.5'))
    return str(1795 - int(m.group(1)) - (1 if '½' in S(lt) else 0)) if m else ''
NEW = []
for k, x in enumerate(NEWX):
    n = 980 + k; np_ = clean(x['НП'])
    NEW.append({'ID': f'PGS-R1795-{n:04d}', 'Ревизия': '1795', 'Год': '1795', '№': str(n), 'Населённый пункт': np_, 'Категория': S(x['Категория']),
                'Двор': S(x['Двор']), 'Прежн. №': S(x['Прежн. №']), 'Фамилия (как в сказке)': S(x['Фамилия']), 'Фамилия (норм.)': S(x['Фамилия (норм.)']),
                'Имя': S(x['Имя']), 'Отчество': S(x['Отчество']), 'Родство': S(x['Родство']), 'Пол': S(x['Пол']).upper(),
                'Лет прежн.': S(x['Лет прежн.']), 'Выбыл': S(x['Выбыл']), 'Лет ныне': S(x['Лет ныне']), 'Год рожд. (расч.)': god(x['Лет ныне']),
                'Польск.': S(x['Параллельная запись']), 'Лист': f"НИАБ {DELO.get(np_, '333-9-44')}, кадр {S(x['Кадр'])}", 'Проверено': ''})
import collections
CNT = collections.Counter(r['Населённый пункт'] for r in NEW)
print('новые места:', dict(CNT), len(NEW))
wcsv('data/docs/pgs-rev/zhiteli.csv', HEAD, P1795 + NEW + P1800 + P1811)
wcsv('data/docs/jzl-rev/zhiteli.csv', HEAD, SAR)
wcsv('data/docs/psc-rev/zhiteli.csv', HEAD, JUR)

# итоги
IT = list(csv.DictReader(open('data/docs/pgs-rev/itogi.csv', encoding='utf-8'))); IH = list(IT[0].keys())
LV = {'Козлов Берег': '103об–112', 'Быковичи': '113об–120', 'Дулебы': '3об–25', 'Высокая Гора': '119–129', 'Варыкошичи': '143–164',
      'Вяшевичи': '179–193', 'Кукарево': '311–325', 'Тыльковка': '402–409', 'Мацеск': '587–597'}
ITN = {'Козлов Берег': (60, 40, '11 дворов', 'нет: по строкам м. 62, ж. 41 — расхождение не объяснено (дублей не найдено)'),
       'Быковичи': (44, 31, '11 дворов', 'нет: по строкам м. 46, ж. 31 — вероятно, писарь не посчитал двух парубков двора 8'),
       'Высокая Гора': (45, 42, '14 дворов', 'да'), 'Мацеск': (37, 43, '9 дворов', 'да'),
       'Вяшевичи': (66, 60, '22 двора; двор 6: два «Артема Сергеева» (32 и 22) на стыке страниц, итог сходится только с обоими', 'да'),
       'Дулебы': (142, 125, '29 дворов', 'да'), 'Варыкошичи': (118, 97, '27 дворов и 2 человека без двора (пастух, работник)', 'да'),
       'Кукарево': (72, 60, '14 дворов', 'да'), 'Тыльковка': (24, 17, '5 дворов (9 семейств)', 'да')}
ORDER = ['Козлов Берег', 'Быковичи', 'Высокая Гора', 'Мацеск', 'Вяшевичи', 'Дулебы', 'Варыкошичи', 'Кукарево', 'Тыльковка']
it_old = [r for r in IT if not (r['Населённый пункт'] in ('Сорога', 'Юрково'))]
i8 = max(i for i, r in enumerate(it_old) if r['Год'] == '1795') + 1
it_new = [{'Ревизия': '1795', 'Год': '1795', 'Населённый пункт': p, 'Раздел': 'всего', 'М': ITN[p][0], 'Ж': ITN[p][1], 'Лист': LV[p],
           'Итог в сказке': f'м. {ITN[p][0]}, ж. {ITN[p][1]}; {ITN[p][2]}', 'Сходится с индексом': ITN[p][3]} for p in ORDER]
wcsv('data/docs/pgs-rev/itogi.csv', IH, it_old[:i8] + it_new + it_old[i8:])
wcsv('data/docs/jzl-rev/itogi.csv', IH, [r for r in IT if r['Населённый пункт'] == 'Сорога'])
wcsv('data/docs/psc-rev/itogi.csv', IH, [r for r in IT if r['Населённый пункт'] == 'Юрково'])
# фамилии — пересчёт по строкам
def familii(rows, path):
    c = collections.defaultdict(collections.Counter); how = collections.defaultdict(list)
    for r in rows:
        f = r['Фамилия (норм.)']
        if not f: continue
        c[f][f"{r['Год']}: {r['Населённый пункт']}"] += 1
        w = r['Фамилия (как в сказке)'].strip('[]')
        if w and w not in how[f]: how[f].append(w)
    wcsv(path, ['Фамилия (норм.)', 'Ревизия: НП, строк', 'Как в сказке (рус. / польск.)'],
         [{'Фамилия (норм.)': f, 'Ревизия: НП, строк': '; '.join(f'{k} {n}' for k, n in v.items()), 'Как в сказке (рус. / польск.)': ', '.join(how[f])} for f, v in sorted(c.items())])
familii(P1795 + NEW + P1800 + P1811, 'data/docs/pgs-rev/familii.csv')
familii(SAR, 'data/docs/jzl-rev/familii.csv'); familii(JUR, 'data/docs/psc-rev/familii.csv')

# ---------- 3. места ----------
V = J('data/villages.json'); VB = {v['id']: v for v in V}
VOL = 'pahosckaja-ihumienski'
REG = L3('Погостская волость, Игуменский уезд', 'Пагосцкая воласць, Ігуменскі павет', 'Pahost volost, Ihumien district')
NP = {   # место в сказке → (адрес, ru, be, lat, lng, вид, доп. написания)
    'Козлов Берег': ('kazlou-bierah-' + VOL, 'Козлов Берег', 'Казлоў Бераг', 53.8274, 29.294, 'село', ''),
    'Быковичи': ('bykovicy-' + VOL, 'Быковичи', 'Быковічы', 53.817, 29.2397, 'село', ''),
    'Высокая Гора': ('vysokaja-hara-' + VOL, 'Высокая Гора', 'Высокая Гара', 53.9615, 29.2316, 'деревня', ''),
    'Мацеск': ('macask-' + VOL, 'Маческ', 'Мачаск', 53.8208, 29.3177, 'деревня', 'Мацеск Матеюсек Maciosek'),
    'Вяшевичи': ('viasauka-' + VOL, 'Вешевка', 'Вяшэўка', 53.8822, 29.1134, 'деревня', 'Вяшевичи Вяжевец Вяшевцы Wiaszewicze Wiażewiec'),
    'Дулебы': ('dulieby-' + VOL, 'Дулебы', 'Дулебы', 53.7546, 29.3232, 'деревня', ''),
    'Варыкошичи': ('varykosycy-pgs-rev', 'Варыкошичи', 'Варыкошычы', None, None, 'деревня', ''),
    'Кукарево': ('kukarava-' + VOL, 'Кукорево', 'Кукарава', 53.895, 29.2311, 'деревня', 'Кукарево Кукарева'),
    'Тыльковка': ('tylkauka-' + VOL, 'Тыльковка', 'Тылькаўка', 53.9669, 29.2641, 'деревня', 'Тылковка Тыльковичи'),
}
KIND = {'деревня': L3('деревня', 'вёска', 'village'), 'село': L3('село', 'сяло', 'village')}
for np_, (pid, ru, be, la, lo, kd, alt) in NP.items():
    assert pid not in VB or pid.startswith('viasauka'), pid
# документы мест: убрать Google-таблицу, новое описание и источники
DESC = L3(
    'Приход Погост Игуменского уезда, ныне Березинский район. В индексе — сказки V ревизии 1795 года по всем местам прихода: местечку Погост, сельцу Корытница, деревням Гужик, Хутор, Прибор (Приборки), Гута, Осова (Бискупка), Волова, Козлов Берег, Быковичи, Дулебы, Высокая Гора, Варыкошичи, Вяшевичи, Кукарево, Тыльковка и Мацеск; дополнительная сказка 1800 года по Корытнице; сказки 1811 года по Волове и Осове и списки шляхты в Корытнице. Местечко Погост и деревни Дулебы, Высокая Гора, Варыкошичи, Вяшевичи, Кукарево, Тыльковка, Мацеск относились к староству Любошанскому (Л. Тышкевич), Корытница принадлежала Чарновским, Гужик, Хутор, Прибор и Гута — Масальским, Осова, Волова, Козлов Берег и Быковичи — барону Беннигсену. Сказки 1795 года двуязычные: русская и польская страницы. Приход Гуты не установлен: в метриках Погоста её нет. Новые места 1795 года прочитаны с помощью ИИ и сверены с итогами сказок.',
    'Парафія Пагост Ігуменскага павета, цяпер Бярэзінскі раён. У індэксе — казкі V рэвізіі 1795 года па ўсіх месцах парафіі: мястэчку Пагост, сяльцу Карытніца, вёскам Гужык, Хутар, Прыбор (Прыборкі), Гута, Асова (Біскупка), Валава, Казлоў Бераг, Быковічы, Дулебы, Высокая Гара, Варыкошычы, Вяшэвічы, Кукарава, Тылькаўка і Мачаск; дадатковая казка 1800 года па Карытніцы; казкі 1811 года па Валаве і Асове і спісы шляхты ў Карытніцы. Мястэчка Пагост і вёскі Дулебы, Высокая Гара, Варыкошычы, Вяшэвічы, Кукарава, Тылькаўка, Мачаск належалі да Любашанскага староства (Л. Тышкевіч), Карытніца — Чарноўскім, Гужык, Хутар, Прыбор і Гута — Масальскім, Асова, Валава, Казлоў Бераг і Быковічы — барону Бенігсену. Казкі 1795 года двухмоўныя: руская і польская старонкі. Парафія Гуты не ўстаноўлена: у метрыках Пагоста яе няма. Новыя месцы 1795 года прачытаныя з дапамогай ШІ і зверменія з вынікамі казак.',
    'Pahost parish, Ihumien district, now Biarezino district. The index holds the lists of the 5th revision of 1795 for every place of the parish: the town of Pahost, the manor village of Karytnica, the villages of Hužyk, Chutar, Prybor (Pryborki), Huta, Asova (Biskupka), Vałava, Kazłoŭ Bierah, Bykovičy, Dulieby, Vysokaja Hara, Varykošyčy, Viašėvičy, Kukarava, Tylkaŭka and Mačask; an extra list of 1800 for Karytnica; the 1811 lists for Vałava and Asova and the gentry of Karytnica. The town of Pahost and Dulieby, Vysokaja Hara, Varykošyčy, Viašėvičy, Kukarava, Tylkaŭka and Mačask belonged to the Lubašany starostwo (L. Tyszkiewicz), Karytnica to the Czarnowski family, Hužyk, Chutar, Prybor and Huta to the Massalskis, Asova, Vałava, Kazłoŭ Bierah and Bykovičy to Baron Bennigsen. The 1795 lists are bilingual, with Russian and Polish pages. Huta’s parish is not established: it does not appear in the Pahost registers. The new 1795 places were read with AI and checked against the list totals.')
DESC['be'] = DESC['be'].replace('зверменія', 'звераныя')
SRC_NEW = [
    {'code': 'НИАБ, ф. 333, оп. 9, д. 33', 'doc': 'Ревизские сказки V ревизии: Козлов Берег и Быковичи — бывшее владение кн.-епископа Масальского, пожалованное генерал-майору барону Беннигсену; уполномоченный ротмистр Онуфрий Лаврентьев сын Туртур, 2.XII.1795.', 'years': '1795',
     'leaves': 'Козлов Берег: лл. 103об–112, DGS 7766551, к. 890–901; Быковичи: лл. 113об–120, DGS 7766551, к. 903–905 и DGS 7766550, к. 8–13', 'records': f"жители {CNT['Козлов Берег'] + CNT['Быковичи']}", 'link': 'https://www.familysearch.org/search/catalog/767311'},
    {'code': 'НИАБ, ф. 333, оп. 9, д. 44', 'doc': 'Ревизские сказки V ревизии староства Любошанского (Людвик Тышкевич), второй экземпляр; уполномоченный Станислав Иосифов сын Заблоцкий, 30.VIII.1795: Дулебы, Высокая Гора, Варыкошичи, Вяшевичи, Кукарево, Тыльковка, Мацеск.', 'years': '1795',
     'leaves': 'Дулебы: лл. 3об–25, DGS 7766540, к. 527–560; Высокая Гора: лл. 119–129, к. 669–679; Варыкошичи: лл. 143–164, к. 694–718; Вяшевичи: лл. 179–193, к. 734–750; Кукарево: лл. 311–325, к. 880–903; Тыльковка: лл. 402–409, DGS 7766539, к. 55–61; Мацеск: лл. 587–597, DGS 7766539, к. 238–251',
     'records': f"жители {sum(CNT[p] for p in ORDER[2:])}", 'link': 'https://www.familysearch.org/search/catalog/767311'}]
tmpl = None
for pid in ['pahost', 'karytnica', 'huzyk', 'chutar-huzyk', 'prybor', 'huta-pahost', 'biskupka', 'valava']:
    w = J(f'data/villages/{pid}.json')
    for d in w['docs']:
        if not d['key'].startswith('pgs-rev'): continue
        d.pop('sheet', None); d.pop('sheetByYear', None); d['description'] = DESC
        if d['key'] == 'pgs-rev-1795':
            d['sources'] = [s for s in d['sources'] if 'д. 168' not in s['code']] + SRC_NEW
            d['siblings'] = [s for s in d['siblings'] if s != 'saroha'] + [NP[p][0] for p in ORDER]
            if pid == 'valava': tmpl = json.loads(json.dumps(d))
        if d.get('findKeys'):
            d['findKeys']['all'] = sorted(set(k for k in d['findKeys']['all'] if k not in ('Сорог', 'Юрков')) | {'Козлов', 'Быков', 'Дулеб', 'Высок', 'Варык', 'Вяшев', 'Кукар', 'Тыльк', 'Мацес'})
    if pid == 'huta-pahost': w['parish'] = None
    W(f'data/villages/{pid}.json', w)
for i, v in enumerate(V):
    if v['id'] == 'huta-pahost': v['parish'] = None
for np_, (pid, ru, be, la, lo, kd, alt) in NP.items():
    d = json.loads(json.dumps(tmpl)); d['filter'] = dict(tmpl['filter'], vals=[np_], main=[np_])
    d['findKeys'] = {'mine': [np_[:5]], 'all': tmpl['findKeys']['all']}
    name = L3(ru, be, latBe(be)); al = ' '.join(dict.fromkeys(f'{ru} {be} {latBe(be)} {np_} {alt}'.split()))
    W(f'data/villages/{pid}.json', {'id': pid, 'name': name, 'kind': KIND[kd], 'parish': 'pahost', 'alt': al, 'region': REG, 'docs': [d]})
    rows = [r for r in NEW if r['Населённый пункт'] == np_]
    rev = {'key': 'pgs-rev-1795', 'year': 1795, 'kind': 'revision', 'state': 'indexed', 'n': len(rows), 'households': len({r['Двор'] for r in rows if r['Двор']}),
           'm': sum(1 for r in rows if r['Пол'] == 'М'), 'f': sum(1 for r in rows if r['Пол'] == 'Ж')}
    V = [x for x in V if x['id'] != pid]
    V.append({'id': pid, 'name': name, 'kind': KIND[kd], 'lat': la, 'lng': lo, 'parish': 'pahost', 'revisions': [rev], 'page': True, 'alt': al, 'region': REG})

# Сорога → Сороги (sorahi), приход Языль; saroha убрана
JZL = J('data/villages/saroha.json')['docs'][0]
JZL.pop('sheet', None); JZL.pop('sheetByYear', None)
JZL.update({'key': 'jzl-rev-1795', 'csv': {'zhiteli': 'data/docs/jzl-rev/zhiteli.csv', 'itogi': 'data/docs/jzl-rev/itogi.csv', 'familii': 'data/docs/jzl-rev/familii.csv'},
            'title': L3('Ревизская сказка 1795 года: застенок Сорога', 'Рэвізская казка 1795 года: засценак Сарога', 'Revision list of 1795: the gentry hamlet of Saroha'),
            'subtitle': L3('Ревизская сказка · Слуцкий повет, Языльский приход', 'Рэвізская казка · Слуцкі павет, Языльская парафія', 'Revision list · Slucak district, Jazyĺ parish'),
            'description': L3('Застенок Сорога (ныне Сороги) прихода Языль (Преображенская церковь; в XIX в. — Бобруйский уезд, Горковская волость; в 1795 г. — Слуцкий повет, Уречский ключ кн. Доминика Радзивилла). Сказка V ревизии 1795 года: чиншевая шляхта на землях кн. Доминика Радзивилла, посессор Кароль Лавицкий (?); 13 дворов, 37 м., 37 ж. (итог в сказке не выписан). Прежде была ошибочно в ревизиях прихода Погост; жители Сороги крестятся, венчаются и хоронятся в Языльской церкви (НИАБ ф. 136 оп. 13 д. 22, 23; ф. 136 оп. 21 д. 4).',
                              'Засценак Сарога (цяпер Сарогі) парафіі Языль (Праабражэнская царква; у XIX ст. — Бабруйскі павет, Горкаўская воласць; у 1795 г. — Слуцкі павет, Урэцкі ключ кн. Дамініка Радзівіла). Казка V рэвізіі 1795 года: чыншавая шляхта на землях кн. Дамініка Радзівіла, пасэсар Караль Лавіцкі (?); 13 двароў, 37 м., 37 ж. (вынік у казцы не выпісаны). Раней памылкова была ў рэвізіях парафіі Пагост; жыхары Сарогі хрысцяцца, вянчаюцца і хаваюцца ў Языльскай царкве (НГАБ ф. 136 воп. 13 спр. 22, 23; ф. 136 воп. 21 спр. 4).',
                              'The gentry hamlet of Saroha (now Sarohi) in Jazyĺ parish (Church of the Transfiguration; in the 19th c. Babrujsk district, Horki volost; in 1795 Slucak district, the Urečča estate of Prince Dominik Radziwiłł). List of the 5th revision of 1795: tenant gentry on Prince Dominik Radziwiłł’s land, leaseholder Karol Ławicki (?); 13 households, 37 men, 37 women (no total in the list). Previously filed by mistake under Pahost parish; the people of Saroha were baptised, married and buried at Jazyĺ (NIAB f. 136 op. 13 d. 22, 23; f. 136 op. 21 d. 4).'),
            'sources': [{'code': 'НИАБ, ф. 333, оп. 9, д. 168', 'doc': 'Ревизская сказка V ревизии: застенок Сорога, чиншевая шляхта кн. Доминика Радзивилла, 23.VIII.1795.', 'years': '1795', 'leaves': 'лл. 813а–818, DGS 7766593, к. 841–851', 'records': 'жители 74', 'link': 'https://www.familysearch.org/search/catalog/767311'}],
            'siblings': [], 'findKeys': {'mine': ['Сорог'], 'all': ['Сорог']}})
JZL['filter'] = {'col': 'Населённый пункт', 'vals': ['Сорога'], 'main': ['Сорога'], 'year': '1795'}
s = J('data/villages/sorahi.json'); s['docs'] = [d for d in s['docs'] if d['key'] != 'jzl-rev-1795'] + [JZL]; s['parish'] = 'jazyl-carkva'
s['alt'] = ' '.join(dict.fromkeys((s.get('alt', '') + ' Сорога Сарога Saroha').split())); W('data/villages/sorahi.json', s)
for v in V:
    if v['id'] == 'sorahi':
        v['parish'] = 'jazyl-carkva'; v['alt'] = s['alt']
        v['revisions'] = [r for r in v['revisions'] if r['key'] != 'jzl-rev-1795'] + [{'key': 'jzl-rev-1795', 'year': 1795, 'kind': 'revision', 'state': 'indexed', 'n': 74, 'households': len({r['Двор'] for r in SAR if r['Двор']}), 'm': 37, 'f': 37}]
    if v['id'] == 'jazyl': v['parish'] = 'jazyl-carkva'
V = [v for v in V if v['id'] != 'saroha']
if os.path.exists('data/villages/saroha.json'): os.remove('data/villages/saroha.json')
w = J('data/villages/jazyl.json'); w['parish'] = 'jazyl-carkva'; W('data/villages/jazyl.json', w)

# Юрково → приход Песочно
w = J('data/villages/jurkava.json'); d = w['docs'][0]
d.pop('sheet', None); d.pop('sheetByYear', None)
d.update({'key': 'psc-rev-1816', 'csv': {'zhiteli': 'data/docs/psc-rev/zhiteli.csv', 'itogi': 'data/docs/psc-rev/itogi.csv', 'familii': 'data/docs/psc-rev/familii.csv'},
          'title': L3('Ревизия 1816 года: Михневичи в застенке Юрково', 'Рэвізія 1816 года: Міхневічы ў засценку Юркава', 'Revision of 1816: the Michniewicz family in the hamlet of Jurkava'),
          'subtitle': L3('Ревизская сказка · Игуменский уезд, Песочнинский приход', 'Рэвізская казка · Ігуменскі павет, Пясочнінская парафія', 'Revision list · Ihumien district, Piasočna parish'),
          'description': L3('Застенок Юрково прихода Песочно (Пясечна, Покровская церковь, Игуменский уезд): ревизия 1816 года, шляхта Михневичи в наёмных домах у помещика Вольского; 9 м., 4 ж., сходится с итогом. Это не весь застенок, а только Михневичи. Прежде была ошибочно в ревизиях прихода Погост; «Полный список обитаемым местам Минской губ.» 1859 г. (РГИА ф. 1290 оп. 4 д. 70) называет Юрково в приходе Пясечно Покровской церкви, Михневичи из Юркова — в её метриках 1794–1819.',
                            'Засценак Юркава парафіі Пясочна (Пясечна, Пакроўская царква, Ігуменскі павет): рэвізія 1816 года, шляхта Міхневічы ў наёмных дамах у памешчыка Вольскага; 9 м., 4 ж., сыходзіцца з вынікам. Гэта не ўвесь засценак, а толькі Міхневічы. Раней памылкова была ў рэвізіях парафіі Пагост; «Полный список обитаемым местам Минской губ.» 1859 г. (РДГА ф. 1290 воп. 4 спр. 70) называе Юркава ў парафіі Пясечна Пакроўскай царквы, Міхневічы з Юркава — у яе метрыках 1794–1819.',
                            'The hamlet of Jurkava in Piasočna parish (Church of the Intercession, Ihumien district): revision of 1816, the gentry Michniewicz family in rented houses of the landowner Wolski; 9 men, 4 women, matching the total. Not the whole hamlet — only the Michniewiczes. Previously filed by mistake under Pahost parish; the 1859 “Full list of inhabited places of Minsk governorate” (RGIA f. 1290 op. 4 d. 70) places Jurkava in the Piasočna parish of the Church of the Intercession, and the Michniewiczes of Jurkava appear in its registers of 1794–1819.'),
          'sources': [{'code': 'НИАБ, ф. 333, оп. 9, д. 75', 'doc': 'Ревизская сказка 1816 года: шляхта Михневичи в застенке Юрково, в наёмных домах у помещика Вольского, VIII.1816.', 'years': '1816', 'leaves': 'лл. 558–559, DGS 7766516, к. 534 (обложка 533)', 'records': 'жители 13', 'link': 'https://www.familysearch.org/search/catalog/767311'}],
          'siblings': [], 'findKeys': {'mine': ['Юрков'], 'all': ['Юрков']}})
w['parish'] = 'piasocna-carkva'; W('data/villages/jurkava.json', w)
for v in V:
    if v['id'] == 'jurkava':
        v['parish'] = 'piasocna-carkva'
        for r in v['revisions']:
            if r['key'] == 'pgs-rev-1816': r['key'] = 'psc-rev-1816'
W('data/villages.json', V)
for f in ['data/docs/meta/pgs-rev-1816.json']:
    if os.path.exists(f): os.remove(f)
print('места готовы')

# ---------- 4. храмы Языль и Песочно, состав Погоста ----------
SND = lambda what: {'name': 'Александр Клещенок', 'uid': 'yWlonB01qecxOrirpdgEIAT20fz1', 'sex': 'm', 'what': what, 'sec': 'sostav'}
def sostav(src, places):
    return {'kind': 'rev', 'sources': src, 'note': L3('В столбцах лет — число жителей в индексе ревизской сказки этого года.', 'У слупках гадоў — колькасць жыхароў у індэксе рэвізскай казкі гэтага года.', 'Year columns give the number of residents in the index of that year’s revision list.'), 'places': places}
CH = {
 'jazyl-carkva': dict(name=L3('Языль', 'Языль', 'Jazyĺ'), church=L3('Преображенская церковь · Бобруйский уезд', 'Праабражэнская царква · Бабруйскі павет', 'Church of the Transfiguration · Babrujsk district'),
    lat=52.978624, lng=27.970307, alt='Языль Jazyĺ Преображенская Праабражэнская Бобруйский Слуцкий Стародорожский',
    desc=L3('Преображенская церковь в Языле; в XIX в. — Бобруйский уезд, Горковская волость, в 1795 г. — Слуцкий повет (Уречский ключ кн. Доминика Радзивилла). До 1839 г., вероятно, униатская — не проверено. Метрики: НИАБ, ф. 136, оп. 13 — книги 1817 (д. 22), 1818 (д. 23), 1823 (д. 28), 1827 (д. 31), сводные тома Бобруйского уезда 1824–1869; ф. 136, оп. 21, д. 4 (1874); индекса метрик на сайте пока нет. Точка храма — центр деревни Языль. На сайте — ревизская сказка 1795 года застенка Сорога.',
            'Праабражэнская царква ў Языле; у XIX ст. — Бабруйскі павет, Горкаўская воласць, у 1795 г. — Слуцкі павет (Урэцкі ключ кн. Дамініка Радзівіла). Да 1839 г., верагодна, уніяцкая — не праверана. Метрыкі: НГАБ, ф. 136, воп. 13 — кнігі 1817 (спр. 22), 1818 (спр. 23), 1823 (спр. 28), 1827 (спр. 31), зводныя тамы Бабруйскага павета 1824–1869; ф. 136, воп. 21, спр. 4 (1874); індэкса метрык на сайце пакуль няма. Пункт храма — цэнтр вёскі Языль. На сайце — рэвізская казка 1795 года засценка Сарога.',
            'Church of the Transfiguration at Jazyĺ; in the 19th century Babrujsk district, Horki volost, in 1795 Slucak district (the Urečča estate of Prince Dominik Radziwiłł). Probably Uniate until 1839 — not verified. Registers: NIAB f. 136 op. 13 — books of 1817 (d. 22), 1818 (d. 23), 1823 (d. 28), 1827 (d. 31) and the Babrujsk district volumes of 1824–1869; f. 136 op. 21 d. 4 (1874); no register index on the site yet. The church point is the centre of Jazyĺ village. On the site: the 1795 revision list of the hamlet of Saroha.'),
    src=[{'code': 'НИАБ, ф. 136, оп. 13, д. 22, 23, 28, 31; ф. 136, оп. 21, д. 4', 'years': '1817–1874', 'records': 'метрики (на сайте не индексированы)', 'link': ''}],
    place=('sorahi', 'Сорога', 'Сарога', 'Saroha', 'застенок', 74, '1795'), docKey='jzl-rev-1795', years='1795'),
 'piasocna-carkva': dict(name=L3('Песочно (Пясечна)', 'Пясочна (Пясечна)', 'Piasočna'), church=L3('Покровская церковь · Игуменский уезд', 'Пакроўская царква · Ігуменскі павет', 'Church of the Intercession · Ihumien district'),
    lat=53.3361, lng=27.1009, alt='Песочно Песочное Пясечна Пясечно Пясочна Piasočna Покровская Пакроўская Игуменский',
    desc=L3('Покровская церковь в Песочно (Пясечна), Игуменский уезд. В 1786–1802 гг. метрики прихода подшиты в сборный том Слуцкого уезда (НИАБ, ф. 136, оп. 13, тома 554–558), позже — Игуменский уезд; FamilySearch, каталог 1024538 «Песочное (Игумен): Покровская церковь, 1799–1860». Где село сейчас, точно не установлено: точка — деревня Песочное (Могильнянская волость, ныне Пуховичский район (?)) — проверить. Белорусская форма названия — тоже проверить. На сайте — ревизия 1816 года Михневичей застенка Юрково.',
            'Пакроўская царква ў Пясочне (Пясечна), Ігуменскі павет. У 1786–1802 гг. метрыкі парафіі падшытыя ў зборны том Слуцкага павета (НГАБ, ф. 136, воп. 13, тамы 554–558), пазней — Ігуменскі павет; FamilySearch, каталог 1024538 «Песочное (Игумен): Покровская церковь, 1799–1860». Дзе сяло цяпер, дакладна не ўстаноўлена: пункт — вёска Пясочнае (Магільнянская воласць) — праверыць. Беларуская форма назвы — таксама праверыць. На сайце — рэвізія 1816 года Міхневічаў засценка Юркава.',
            'Church of the Intercession at Piasočna (Pesochno), Ihumien district. In 1786–1802 the parish registers were bound into a combined Slucak district volume (NIAB f. 136 op. 13, vols 554–558), later Ihumien district; FamilySearch catalogue 1024538 “Pesochnoe (Igumen): Pokrovskaya church, 1799–1860”. The present-day location is not established: the point is the village of Piasočnaje (Mahilnaja volost) — to be checked; the Belarusian form of the name too. On the site: the 1816 revision of the Michniewicz family in the hamlet of Jurkava.'),
    src=[{'code': 'НИАБ, ф. 136, оп. 13, т. 554–558; дд. 573, 328, 582, 586, 587, 592', 'years': '1786–1819', 'records': 'метрики (на сайте не индексированы)', 'link': 'https://www.familysearch.org/search/catalog/1024538'}],
    place=('jurkava', 'Юрково', 'Юркава', 'Jurkava', 'застенок', 13, '1816'), docKey='psc-rev-1816', years='1816'),
}
PL = J('data/places.json')
for cid, c in CH.items():
    sid, ru, be, en, kd, n, y = c['place']
    p = {'id': cid, 'name': c['name'], 'church': c['church'], 'rite': 'east', 'description': c['desc'], 'sources': c['src'], 'alt': c['alt'],
         'sostav': sostav([{'year': y, 'ru': c['name']['ru'] + ': ревизия ' + y + ' (индекс на сайте)', 'link': f"dokument.html?d={c['docKey']}"}],
                          [{'ru': ru, 'be': be, 'en': en, 'kind': kd, 'site': sid, 'y' + y: str(n)}]),
         'senders': [SND(L3('ревизская сказка ' + y, 'рэвізская казка ' + y, 'revision list ' + y))]}
    p['panorama'] = f'img/{cid}-panorama.webp'   # картинки от автора 05.12.2026
    W(f'data/parishes/{cid}.json', p)
    PL = [x for x in PL if x['id'] != cid]
    PL.append({'id': cid, 'name': c['name'], 'church': {k: v.split(' · ')[0] for k, v in c['church'].items()}, 'rite': 'east', 'lat': c['lat'], 'lng': c['lng'],
               'coverage': 1, 'years': c['years'], 'stats': None, 'page': True, 'icon': f'img/{cid}-icon.webp', 'alt': c['alt'], 'revStats': {'years': y, 'people': n, 'places': 1}})
# Погост: состав и подпись
ph = J('data/parishes/pahost.json')
st = ph['sostav']; st['sources'] = [dict(s, year='1795–1811', ru=s['ru'].replace('1795–1816', '1795–1811')) for s in st['sources']]
st['places'] = [x for x in st['places'] if x.get('site') not in ('saroha', 'jurkava')]
c0 = (53.84691, 29.14742)
for np_ in ORDER:
    pid, ru, be, la, lo, kd, alt = NP[np_]
    st['places'].append({'ru': ru, 'be': be, 'en': latBe(be), 'kind': kd, 'site': pid, 'lat': la, 'lng': lo, 'y1795': str(CNT[np_]),
                         'km': round(math.hypot((la - c0[0]) * 111.2, (lo - c0[1]) * 111.2 * math.cos(math.radians(c0[0]))), 1) if la else None})
for s_ in ph['senders']:
    if s_.get('sec') == 'sostav': s_['what'] = L3('ревизские сказки 1795–1811', 'рэвізскія казкі 1795–1811', 'revision lists 1795–1811')
W('data/parishes/pahost.json', ph)
for x in PL:
    if x['id'] == 'pahost': x['revStats'] = {'years': '1795–1811', 'people': 905 + 1128 + 15 + 101, 'places': len(st['places'])}
W('data/places.json', PL)
print('храмы готовы; Погост мест', len(st['places']))

# ---------- 5. находки: «Михневичи в Юркове» — только у Юркова; у Сороги своих нет ----------
import glob as _g
for f in _g.glob('data/villages/*.json'):
    w = J(f); ch = False
    for d in w.get('docs', []):
        if d['key'] == 'jzl-rev-1795': d['finds'] = []; ch = True
        elif d['key'] == 'psc-rev-1816': d['finds'] = [x for x in d.get('finds', []) if 'д. 75' in x.get('source', '')]; ch = True
        elif d['key'].startswith('pgs-rev') and d.get('finds'): d['finds'] = [x for x in d['finds'] if 'д. 75' not in x.get('source', '')]; ch = True
    if ch: W(f, w)
print('находки разведены')

# 6. (после выкладки) подпись «Индекс прислал» у всех документов — Александр; Сорога и Юрково в «Возном» — датой прежней загрузки (29.11), это перенос, не новые
