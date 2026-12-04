"""Переподача ведомости имения Новосады (nvs-ved, 04.12.2026): шаблон «Таблица» (свои графы), 21 деревня — свои места."""
import csv, json, re, collections, io, os, sys
R0 = '/home/claude/janka'
os.chdir(R0)
src = open('tools/rs_import.py', encoding='utf-8').read()
exec(src[src.index('def latBe'):src.index('# --- места')])   # latBe

R = list(csv.DictReader(open('data/docs/nvs-ved/zhiteli.csv', encoding='utf-8')))
VIL = {'Żemajtele': ('Жемайтели', 'Жамайцелі'), 'Żemły': ('Жемлы', 'Жэмлы'), 'Andryliszki': ('Андрылишки', 'Андрылішкі'), 'Wołkoguły': ('Волкогулы', 'Ваўкагулы'),
       'Tumasy': ('Тумасы', 'Тумасы'), 'Skowrodziszki': ('Сковродишки', 'Скаўрадзішкі'), 'Kolesniki': ('Колесники', 'Калеснікі'), 'Rutkowszczyzna': ('Рутковщизна', 'Рутоўшчызна'),
       'Hancarowszczyzna': ('Ганцаровщизна', 'Ганцароўшчызна'), 'Turczuki': ('Турчуки', 'Турчукі'), 'Kule': ('Куле', 'Кулі'), 'Murowanka': ('Мурованка', 'Мураванка'),
       'Broskowszczyzna': ('Бросковщизна', 'Браскоўшчызна'), 'Trybiły': ('Трибилы', 'Трыбілы'), 'Czapurniszki': ('Чапурнишки', 'Чапурнішкі'), 'Gudzie': ('Гудзе', 'Гудзі'),
       'Sawiczuny': ('Савичуны', 'Савічуны'), 'Nalidziszki': ('Налидишки', 'Налідзішкі'), 'Syrwidy': ('Сырвиды', 'Сырвіды'), 'Gulbina': ('Гульбина', 'Гульбіна'), 'Zaderoże': ('Задорожье', 'Задарожжа')}
base = lambda s: re.sub(r'\s*\(\?\)\s*$', '', s).strip()
slug = lambda s: re.sub(r'-+', '-', re.sub(r'[^a-z0-9]+', '-', __import__('unicodedata').normalize('NFD', latBe(s).lower().replace('ł', 'l')).encode('ascii', 'ignore').decode())).strip('-')
assert not ({base(r['Категория']) for r in R} - set(VIL))
YEAR = '1813–1832'

def razbor(t):   # «Выбыл» → что стало (наша классификация), когда, куда, двор; сама отметка — без изменений
    t0 = t.strip(); y = (re.search(r'\b1[78]\d\d\b', t0) or [None])[0] or ''
    if re.match(r'(?i)umar', t0): return 'умер', y, '', ''
    if re.match(r'(?i)rekrut', t0): return 'рекрут', y, '', ''
    if re.match(r'^(w |przypisany do )', t0):
        kuda = re.split(r',|;', t0)[0].strip(); dv = (re.search(r'(?:do\s*)?№\s*\d+(?:\s*\([^)]*\))?', t0) or [''])[0].strip()
        return 'переведён', '', kuda, dv
    if re.search(r'(?i)zbieg', t0): return 'бежал', y, '', ''
    return '', y, '', ''

HEAD = ['ID', 'Год', '№', 'Населённый пункт', 'Категория', 'Двор', 'Фамилия (как в документе)', 'Фамилия (норм.)', 'Имя', 'Отчество', 'Родство', 'Пол', 'Лет',
        'Отметка (как в документе)', 'Что стало', 'Когда', 'Куда', 'Двор (куда)', 'Лист', 'Как написано', 'Проверено']
out = []
for r in R:
    v = VIL[base(r['Категория'])]; ch, y, kuda, dv = razbor(r['Выбыл'])
    out.append({'ID': r['ID'], 'Год': YEAR, '№': r['№'], 'Населённый пункт': v[0], 'Категория': r['Категория'], 'Двор': r['Двор'],
                'Фамилия (как в документе)': r['Фамилия (как в сказке)'], 'Фамилия (норм.)': r['Фамилия (норм.)'], 'Имя': r['Имя'], 'Отчество': r['Отчество'],
                'Родство': r['Родство'], 'Пол': r['Пол'], 'Лет': r['Лет прежн.'], 'Отметка (как в документе)': r['Выбыл'], 'Что стало': ch, 'Когда': y, 'Куда': kuda,
                'Двор (куда)': dv, 'Лист': r['Лист'], 'Как написано': r['Как написано'], 'Проверено': r['Проверено']})
def wcsv(p, head, rows):
    s = io.StringIO(); w = csv.DictWriter(s, head, lineterminator='\n'); w.writeheader(); w.writerows(rows); open(p, 'w', encoding='utf-8').write(s.getvalue())
wcsv('data/docs/nvs-ved/zhiteli.csv', HEAD, out)
print('строк', len(out), collections.Counter(x['Что стало'] for x in out))

# итоги и фамилии — по деревням
by = collections.Counter(x['Населённый пункт'] for x in out)
wcsv('data/docs/nvs-ved/itogi.csv', ['Год', 'Населённый пункт', 'Человек', 'Умер', 'Переведён', 'Рекрут', 'Бежал'],
     [{'Год': YEAR, 'Населённый пункт': p, 'Человек': n, **{k.capitalize(): sum(1 for x in out if x['Населённый пункт'] == p and x['Что стало'] == k) for k in ('умер', 'переведён', 'рекрут', 'бежал')}} for p, n in sorted(by.items())])
fam = collections.defaultdict(lambda: collections.Counter())
for x in out: fam[x['Фамилия (норм.)']][x['Населённый пункт']] += 1
wcsv('data/docs/nvs-ved/familii.csv', ['Фамилия (норм.)', 'Деревни'], [{'Фамилия (норм.)': f, 'Деревни': ', '.join(f'{p} {n}' for p, n in c.items())} for f, c in sorted(fam.items())])

# места: старый документ — как образец
old = json.load(open('/tmp/nvs_old_doc.json', encoding='utf-8'))
REG = {'ru': 'Виленский уезд (?)', 'be': 'Віленскі павет (?)', 'en': 'Vilna district (?)'}
T = {'title': old['title'], 'subtitle': {'ru': '1813–1832 · имение Новосады князей Радзивиллов', 'be': '1813–1832 · маёнтак Навасады князёў Радзівілаў', 'en': '1813–1832 · Navasady estate of the Princes Radziwiłł'}}
DESC = {'ru': '«Adnotacya umarłych i przeprowadzonych» — ведомость крестьян имения Новосады князей Радзивиллов, которые с 1813 по 1832 год умерли, ушли в рекруты, бежали или были переведены в другие деревни имения. Три листа, 21 деревня под Вильней (сейчас Литва): Жемайтели, Жемлы, Андрылишки, Волкогулы, Тумасы, Сковродишки, Колесники, Рутковщизна, Ганцаровщизна, Турчуки, Куле, Мурованка, Бросковщизна, Трибилы, Чапурнишки, Гудзе, Савичуны, Налидишки, Сырвиды, Гульбина, Задорожье. По каждому — номер двора, имя, отчество, фамилия, возраст (вероятно, по ревизии 1811 года) и отметка: когда умер, взят в рекруты, бежал или куда и в какой двор переведён (отметка — как в документе; «Что стало», «Когда», «Куда» — разбор отметки). Индекс составлен с помощью ИИ.',
        'be': '«Adnotacya umarłych i przeprowadzonych» — ведамасць сялян маёнтка Навасады князёў Радзівілаў, якія з 1813 па 1832 год памерлі, пайшлі ў рэкруты, уцяклі або былі пераведзены ў іншыя вёскі маёнтка. Тры аркушы, 21 вёска каля Вільні (цяпер Літва). Па кожным — нумар двара, імя, імя па бацьку, прозвішча, узрост (верагодна, па рэвізіі 1811 года) і адзнака: калі памёр, узяты ў рэкруты, уцёк або куды і ў які двор пераведзены (адзнака — як у дакуменце; «Што сталася», «Калі», «Куды» — разбор адзнакі). Індэкс складзены з дапамогай ШІ.',
        'en': '«Adnotacya umarłych i przeprowadzonych» — a register of peasants of the Navasady estate of the Princes Radziwiłł who died, were taken as recruits, fled or were moved to other villages of the estate between 1813 and 1832. Three folios, 21 villages near Vilna (now Lithuania). For each: household number, name, patronymic, surname, age (probably as of the 1811 revision) and a note: when he died, was recruited or fled, or where and to which household he was moved (the note is as in the document; “What happened”, “When”, “Where to” are its breakdown). The index was made with AI.'}
L3 = lambda ru, be, en: {'ru': ru, 'be': be, 'en': en}
TCOLS = [{'h': L3('Двор', 'Двор', 'Household'), 'f': 'Двор'}, {'h': L3('Фамилия (как в документе)', 'Прозвішча (як у дакуменце)', 'Surname (as written)'), 'f': 'Фамилия (как в документе)'},
         {'h': L3('Имя и отчество', 'Імя і імя па бацьку', 'Name and patronymic'), 'f': ['Имя', 'Отчество']}, {'h': L3('Родство', 'Сваяцтва', 'Relation'), 'f': 'Родство'},
         {'h': L3('Лет', 'Гадоў', 'Age'), 'f': 'Лет'}, {'h': L3('Что стало', 'Што сталася', 'What happened'), 'f': 'Что стало', 'tr': {'умер': L3('умер', 'памёр', 'died'), 'переведён': L3('переведён', 'пераведзены', 'moved'), 'рекрут': L3('рекрут', 'рэкрут', 'recruit'), 'бежал': L3('бежал', 'уцёк', 'fled')}}, {'h': L3('Когда', 'Калі', 'When'), 'f': 'Когда'},
         {'h': L3('Куда (двор)', 'Куды (двор)', 'Where to (household)'), 'f': ['Куда', 'Двор (куда)']}, {'h': L3('Отметка (как в документе)', 'Адзнака (як у дакуменце)', 'Note (as written)'), 'f': 'Отметка (как в документе)'},
         {'h': L3('Лист', 'Аркуш', 'Folio'), 'f': 'Лист'}]
V = json.load(open('data/villages.json', encoding='utf-8')); have = {v['id'] for v in V}
ids = {}
for pl, (ru, be) in VIL.items():
    pid = slug(be) + '-nvs-ved'; assert pid not in have or pid.endswith('-nvs-ved'), pid; ids[ru] = pid
sibs = list(ids.values())
V = [v for v in V if v['id'] != 'navasady-nvs-ved' and not v['id'].endswith('-nvs-ved')]
for pl, (ru, be) in VIL.items():
    pid = ids[ru]; rs = [x for x in out if x['Населённый пункт'] == ru]
    name = {'ru': ru, 'be': be, 'en': latBe(be)}
    rev = {'key': 'nvs-ved-1832', 'year': YEAR, 'kind': 'list', 'state': 'indexed', 'n': len(rs), 'households': len({x['Двор'] for x in rs if x['Двор']}),
           'm': sum(1 for x in rs if x['Пол'] == 'М'), 'f': sum(1 for x in rs if x['Пол'] == 'Ж'), 'label': {'ru': f'ведомость {YEAR}', 'be': f'ведамасць {YEAR}', 'en': f'register {YEAR}'}}
    alt = ' '.join(dict.fromkeys([ru, be, name['en'], pl]))
    V.append({'id': pid, 'name': name, 'kind': {'ru': 'деревня', 'be': 'вёска', 'en': 'village'}, 'lat': None, 'lng': None, 'parish': None, 'revisions': [rev], 'page': True, 'alt': alt, 'region': REG})
    doc = dict(old); doc.update(T); doc.update({'description': DESC, 'year': YEAR, 'srcYear': YEAR, 'siblings': sibs, 'tcols': TCOLS,
               'kindWord': L3('ведомость', 'ведамасць', 'register'), 'tab': L3('Ведомость', 'Ведамасць', 'Register'), 'tabShort': L3('ведомость', 'ведамасць', 'register'),
               'filter': {'col': 'Населённый пункт', 'vals': [ru], 'main': [ru], 'year': YEAR}})
    doc['sources'] = [dict(s, years=YEAR) for s in old['sources']]
    json.dump({'id': pid, 'name': name, 'kind': {'ru': 'деревня', 'be': 'вёска', 'en': 'village'}, 'parish': None, 'alt': alt, 'region': REG, 'docs': [doc]},
              open(f'data/villages/{pid}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(V, open('data/villages.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('мест', len(ids), list(ids.items())[:4])
# конфиг — для истории
c = json.load(open('tools/rs/nvs-ved.json', encoding='utf-8')) if os.path.exists('tools/rs/nvs-ved.json') else None
