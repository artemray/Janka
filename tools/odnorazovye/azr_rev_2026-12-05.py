"""РС Озеричина 1811, 1834, 1850, 1858 (Kanstancin Ładućka, ручная читка, 05.12.2026) — в общий документ azr-rev (1795 уже на сайте).

Шаг 1 (conv): файл отправителя (бел. колонки) → вход шаблона РС /home/claude/work/azr-<год>.xlsx.
  «Узрост» + «Год запісу»: год = год ревизии → «Лета в <год>»; год прошлой ревизии → «Лета последней ревизии»;
  другой год (доп. записи) → «Лета в <год>» и в категории «по записи <год> г.» (год рождения пересчитывается в шаге 2).
  «Двор» в 1858 стоит только у первого в дворе — протягивается вниз. Строки без имени и фамилии (пустые номера) пропускаются.
  Не выводятся (пометки исследователя): номера дворов других ревизий, «сямейства», «нататкі», даты рождения/крещения/смерти/брака.
Шаг 2 (post): «Пол» — по белорусскому родству, иначе по имени; год рождения доп. записей; итоги М/Ж и счётчики места.
"""
import csv, io, json, os, re, sys
import openpyxl

YEARS = {1811: 1795, 1834: 1816, 1850: 1834, 1858: 1850}
FILES = {1811: '6f2cda89-___1811.xlsx', 1834: '45965417-___1834.xlsx', 1850: '47060aaa-___1850.xlsx', 1858: '70c55c19-___1858.xlsx'}
UP, WORK, R = '/mnt/user-data/uploads/', '/home/claude/work/', '/home/claude/janka/'
S = lambda v: '' if v is None else re.sub(r'\.0$', '', str(v)).strip()

F_REL = ('жонка', 'дачка', 'сястра', 'маці', 'цешча', 'падчарка', 'гаспадыня', 'мачыха', 'цётка', 'бабка', 'браціха', 'братава', 'сваця', 'ўнучка', 'пляменніца')
F_NAME = set("Ёўга Агапа Агата Аксеня Акула Алена Алеся Аліна Антося Аўдоця Барбара Барбуха Вера Вольга Віктося Ганна Грыпіна Домна Ева Зеня Зося Караліна "
             "Кацярына Кляра Лукера Луцэя Любоў Ліза Магдалена Маланка Маланя Мар'я Марцэля Марына Матруна Міхаліна Наста Наталя Паладзя Параска Паўліна "
             "Прузына Рожа Тарэса Таццяна Тэкля Уляна Хадора Хвіліна Хоўра Хрысціна Хіма Юста Язэпа".split())
def sex(rel, name, y=0):
    rel = rel.lower()
    if any(w in rel for w in F_REL): return 'Ж'
    amb = '(' in rel or rel in ('', '?', '-')
    if not amb or y == 1811: return 'М'   # 1811 — сказка только о мужчинах (Акула — Акила)
    n = (name.split() or [''])[0]
    if n in F_NAME: return 'Ж'
    return 'М'

def conv():
    stat = {}
    for y, prev in YEARS.items():
        ws = openpyxl.load_workbook(UP + FILES[y], data_only=False).worksheets[0]
        g = list(ws.iter_rows(values_only=True)); H = [S(h) for h in g[0]]
        c = {k: H.index(k) for k in ('Двор', 'Прозвішча', 'Імя', 'Імя па бацьку', 'дачыненне', 'Узрост', 'Год запісу')}
        out = [['Населённый пункт', 'Имение', 'Двор', 'Фамилия', 'Имя', 'Вид родства', 'Лета последней ревизии', f'Лета в {y}', 'Пол (бел.)', 'Год записи']]
        dv = ''; other = 0
        for r in g[1:]:
            r = list(r) + [None] * 40
            fam, nm, ot = S(r[c['Прозвішча']]), S(r[c['Імя']]), S(r[c['Імя па бацьку']])
            if not (fam or nm): continue
            if S(r[c['Двор']]): dv = S(r[c['Двор']])
            age, gz = S(r[c['Узрост']]), S(r[c['Год запісу']])
            est = ''
            if gz == str(prev): pa, na = age, ''
            else:
                pa, na = '', age
                if re.fullmatch(r'\d{4}', gz) and gz != str(y): est = f'по записи {gz} г.'; other += 1
            rel = S(r[c['дачыненне']])
            out.append(['Азярычына', est, dv, fam, ' '.join(x for x in (nm, ot) if x), rel, pa, na, sex(rel, nm, y), gz])
        wb = openpyxl.Workbook(); w = wb.active; w.title = f'РС {y}'
        for row in out: w.append(row)
        wb.save(f'{WORK}azr-{y}.xlsx'); stat[y] = (len(out) - 1, other)
    print(stat)

def post():
    zp = R + 'data/docs/azr-rev/zhiteli.csv'
    rows = list(csv.DictReader(open(zp, encoding='utf-8'))); head = list(rows[0].keys())
    for y in YEARS:
        src = list(openpyxl.load_workbook(f'{WORK}azr-{y}.xlsx').worksheets[0].iter_rows(values_only=True))[1:]
        mine = [x for x in rows if x['Ревизия'] == str(y)]
        assert len(mine) == len(src), (y, len(mine), len(src))
        for x, s in zip(mine, src):
            assert x['Имя'] == (S(s[4]).split(None, 1) or [''])[0]
            x['Пол'] = s[8]
            gz, age = S(s[9]), S(s[7])
            if gz and gz not in (str(y), str(YEARS[y])):
                x['Год рожд. (расч.)'] = str(int(gz) - int(age)) if re.fullmatch(r'\d+', age) and re.fullmatch(r'\d+', gz) else ''
    s = io.StringIO(); w = csv.DictWriter(s, head, lineterminator='\r\n'); w.writeheader(); w.writerows(rows)
    open(zp, 'w', encoding='utf-8', newline='').write(s.getvalue())
    # итоги (наличные: возраст ныне, не выбыл) и счётчики места
    ip = R + 'data/docs/azr-rev/itogi.csv'
    it = list(csv.DictReader(open(ip, encoding='utf-8'))); ih = list(it[0].keys())
    for t in it:
        if int(t['Ревизия']) in YEARS:
            rs = [x for x in rows if x['Ревизия'] == t['Ревизия'] and x['Лет ныне'] and not x['Выбыл']]
            t['М'] = sum(1 for x in rs if x['Пол'] == 'М'); t['Ж'] = sum(1 for x in rs if x['Пол'] == 'Ж')
    s = io.StringIO(); w = csv.DictWriter(s, ih, lineterminator='\r\n'); w.writeheader(); w.writerows(it)
    open(ip, 'w', encoding='utf-8', newline='').write(s.getvalue())
    vp = R + 'data/villages.json'; V = json.load(open(vp, encoding='utf-8'))
    for v in V:
        if v['id'] == 'aziarycyna':
            for rv in v['revisions']:
                if rv['key'].startswith('azr-rev-') and int(rv['year']) in YEARS:
                    rs = [x for x in rows if x['Ревизия'] == str(rv['year'])]
                    rv['m'] = sum(1 for x in rs if x['Пол'] == 'М'); rv['f'] = sum(1 for x in rs if x['Пол'] == 'Ж')
                    print(rv)
    json.dump(V, open(vp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    if sys.argv[1] in ('conv', 'post'): {'conv': conv, 'post': post}[sys.argv[1]]()


# Шаг 3 (pometki, решение Артёма 05.12.2026): пометки исследователя — во всплывающую подсказку у имени (колонка «Пометки» перед «Лист»).
# Номера дворов других ревизий, «сямейства», «нататкі», даты рождения/крещения/смерти/брака и безымянные колонки — как в файле.
import datetime
def pometki():
    F = dict(FILES); F[1795] = '/home/claude/janka-originaly/2026-12/rk1795-uzl-azr__rk1795_azjarycyna.xlsx'
    LBL = {'дата нараджэння': 'нар.', 'дата хрышчэння': 'хрышч.', 'дата смерці': 'пам.', 'шлюб': 'шлюб'}
    def V(v):
        if isinstance(v, datetime.datetime): return v.strftime('%d.%m.%Y')
        return re.sub(r'\s+', ' ', S(v))
    zp = R + 'data/docs/azr-rev/zhiteli.csv'
    rows = list(csv.DictReader(open(zp, encoding='utf-8'))); head = [h for h in rows[0].keys() if h != 'Пометки']
    head.insert(head.index('Лист'), 'Пометки')
    for y in sorted(F):
        path = F[y] if F[y].startswith('/') else UP + F[y]
        g = list(openpyxl.load_workbook(path).worksheets[0].iter_rows(values_only=True)); H = [S(h) for h in g[0]]
        iF, iN = H.index('Прозвішча'), H.index('Імя')
        src = [list(r) + [None] * 40 for r in g[1:] if S(r[iF]) or S(r[iN])]
        mine = [x for x in rows if x['Ревизия'] == str(y)]
        assert len(src) == len(mine), (y, len(src), len(mine))
        n = 0
        for r, x in zip(src, mine):
            assert S(r[iN]).split()[0] == x['Имя'] if S(r[iN]) else True, (y, x['ID'])
            parts = []
            for j, h in enumerate(H):
                v = V(r[j])
                if not v or v in ('-', '?'): continue
                if re.fullmatch(r'1[78]\d\d', h) or '1811м' in h: parts.append(f'{h}: {v}')
                elif h == 'сямейства': parts.append(f'сямейства: {v}')
                elif h in LBL: parts.append(f'{LBL[h]} {v}')
                elif h == 'нататкі' or (h == '' and j > iN): parts.append(v)
            x['Пометки'] = ' · '.join(parts); n += bool(parts)
        print(y, 'с пометками', n, 'из', len(mine))
    s = io.StringIO(); w = csv.DictWriter(s, head, lineterminator='\r\n', extrasaction='ignore'); w.writeheader(); w.writerows(rows)
    open(zp, 'w', encoding='utf-8', newline='').write(s.getvalue())

if __name__ == '__main__' and sys.argv[1] == 'pometki': pometki()


# Шаг 4 (nahodka, решение Артёма 05.12.2026): длинный пересказ приговора из пометки Хвілiны Прымакі (1858) — в находки документа azr-rev-1858;
# в подсказке остаются короткая пометка и выписка. Повторный rs_import стирает finds — после него снова запустить этот шаг.
def nahodka():
    zp = R + 'data/docs/azr-rev/zhiteli.csv'
    rows = list(csv.DictReader(open(zp, encoding='utf-8'))); head = list(rows[0].keys())
    x = next(r for r in rows if r['ID'] == 'AZR-R1858-0728')
    i = x['Пометки'].find(' · “З абвінавачаньня')
    if i > 0:
        long_be = x['Пометки'][i + 3:].strip()
        x['Пометки'] = x['Пометки'][:i] + ' · пра суд 1883–1886 гл. «Знаходкі»'
        json.dump(long_be, open(WORK + 'azr-sud-be.json', 'w', encoding='utf-8'), ensure_ascii=False)
    long_be = json.load(open(WORK + 'azr-sud-be.json', encoding='utf-8'))
    s = io.StringIO(); w = csv.DictWriter(s, head, lineterminator='\r\n'); w.writeheader(); w.writerows(rows)
    open(zp, 'w', encoding='utf-8', newline='').write(s.getvalue())
    find = {'kind': 'fact', 'date': '1883–1886', 'source': 'Пометки исследователя (Kanstancin Ładućka); дело «Ф183 В 2 Справа 655», как указано у исследователя',
     'tag': {'ru': 'Колья против волостного старшины', 'be': 'Калы супраць валаснога старшыні', 'en': 'Stakes against the volost elder'},
     'text': {
      'ru': '27 ноября 1883 г. волостной старшина Шинкарык пришёл в Озеричино описывать скот Примаков за долг в 24 рубля. Герасим и Евдокия Примаки, Филина Граблюк и Пелагея Гринкевич отгоняли его кольями; Минский окружной суд в 1886 г. дал им от двух до шести месяцев тюрьмы.',
      'be': '27 лістапада 1883 г. валасны старшыня Шынкарык прыйшоў у Азярычына апісваць быдла Прымакоў за доўг у 24 рублі. Герасім і Еўдакія Прымакі, Хвіліна Граблюк і Пелагея Грынкевіч адганялі яго каламі; Мінскі акруговы суд у 1886 г. даў ім ад двух да шасці месяцаў турмы.',
      'en': 'On 27 November 1883 the volost elder Šynkaryk came to Aziaryčyna to list the Prymaks’ cattle for a debt of 24 roubles. Hierasim and Jeŭdakija Prymak, Chvilina Hrabluk and Pielaheja Hrynkievič drove him off with stakes; in 1886 the Minsk circuit court gave them two to six months in prison.'},
     'long': {
      'ru': 'По решению волостного суда с Герасима Примака следовало взыскать 24 рубля в пользу Зиновия Мурашки. Когда старшина начал описывать корову и другой скот, Герасим (28 лет), его жена Евдокия Иосифовна (30 лет) и его сестра Филина Михайловна Граблюк (40 лет) отгоняли старшину и бывших с ним людей кольями; Пелагея Михайловна Гринкевич (30 лет) замахнулась колом на старшину, толкнула в грудь и сбила шапку со старосты Рунца и ударила палкой по голове сборщицу Мурашко; старосту ещё и обругали. Присяжные признали Герасима, Евдокию и Пелагею заслуживающими снисхождения; суд счёл насилие маловажным и приговорил Герасима и Евдокию к трём месяцам тюрьмы каждого, Пелагею — к двум, Филину — к шести; судебные издержки — поровну, с круговой ответственностью. Приговор исполнен 3 февраля 1886 г. В ревизской сказке 1858 г. Филина (Хвіліна) — 18-летняя дочь Михаила Примака (двор 83), Герасим (Гарасім) — его двухлетний сын. Пересказ приговора по-белорусски — у исследователя, здесь — кратко.',
      'be': long_be,
      'en': 'By a decision of the volost court, 24 roubles were to be recovered from Hierasim Prymak for Zinovij Muraška. When the elder began to list the cow and other cattle, Hierasim (28), his wife Jeŭdakija (30) and his sister Chvilina Hrabluk (40) drove the elder and his companions off with stakes; Pielaheja Hrynkievič (30) swung a stake at the elder, pushed the village headman Runca and knocked off his cap, and hit the collector Muraška on the head with a stick; the headman was also cursed. The jury found Hierasim, Jeŭdakija and Pielaheja deserving of leniency; the court judged the violence minor and sentenced Hierasim and Jeŭdakija to three months each, Pielaheja to two and Chvilina to six; court costs were shared equally. The sentence was carried out on 3 February 1886. In the 1858 revision list Chvilina is the 18-year-old daughter of Michal Prymak (household 83), and Hierasim his two-year-old son.'}}
    vf = R + 'data/villages/aziarycyna.json'; j = json.load(open(vf, encoding='utf-8'))
    d = next(d for d in j['docs'] if d['key'] == 'azr-rev-1858')
    d['finds'] = [f for f in d.get('finds', []) if f.get('date') != '1883–1886'] + [find]
    json.dump(j, open(vf, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('находка в azr-rev-1858; пометка', len(x['Пометки']), 'знаков')

if __name__ == '__main__' and sys.argv[1] == 'nahodka': nahodka()


# Шаг 5 (ssylki): ссылки в пометках короче — у FamilySearch только адрес записи (без «?view=…»),
# у ya.ru/archive — расшифрованный фрагмент текста («snippet») и адрес страницы без параметров.
def ssylki():
    import urllib.parse as U
    zp = R + 'data/docs/azr-rev/zhiteli.csv'
    rows = list(csv.DictReader(open(zp, encoding='utf-8'))); head = list(rows[0].keys())
    def fix(m):
        url = m.group(0)
        if 'familysearch.org/ark:' in url: return url.split('?')[0]
        if 'ya.ru/archive' in url:
            q = U.parse_qs(U.urlsplit(url).query); sn = re.sub(r'[\x00-\x1f]', '', q.get('snippet', [''])[0]).strip()
            return (f'«{sn}…» ' if sn else '') + url.split('?')[0]
        return url
    n = 0
    for x in rows:
        v = re.sub(r'https?://\S+', fix, x['Пометки'])
        n += v != x['Пометки']; x['Пометки'] = v
    s = io.StringIO(); w = csv.DictWriter(s, head, lineterminator='\r\n'); w.writeheader(); w.writerows(rows)
    open(zp, 'w', encoding='utf-8', newline='').write(s.getvalue())
    print('ссылки укорочены в', n, 'строках; самая длинная пометка', max(len(x['Пометки']) for x in rows))

if __name__ == '__main__' and sys.argv[1] == 'ssylki': ssylki()


# Шаг 6 (bez_fs, Артём 05.12.2026: «ссылки там на метрики, для нас не оч актуально»): ссылки FamilySearch из пометок убрать.
def bez_fs():
    zp = R + 'data/docs/azr-rev/zhiteli.csv'
    rows = list(csv.DictReader(open(zp, encoding='utf-8'))); head = list(rows[0].keys())
    n = 0
    for x in rows:
        v = re.sub(r'(?:[^\s·\\/]{2,12}:\s*)?https?://(?:www\.)?familysearch\.org/\S+', '', x['Пометки'])
        if v != x['Пометки']:
            parts = [re.sub(r'^[\s\\/]+|[\s\\/]+$', '', p) for p in v.split(' · ')]
            v = ' · '.join(p for p in parts if p); n += 1
        x['Пометки'] = v
    s = io.StringIO(); w = csv.DictWriter(s, head, lineterminator='\r\n'); w.writeheader(); w.writerows(rows)
    open(zp, 'w', encoding='utf-8', newline='').write(s.getvalue())
    print('без ссылок FamilySearch:', n, 'строк; с пометками', sum(1 for x in rows if x['Пометки']), '; осталось ссылок', sum('familysearch' in x['Пометки'] for x in rows))

if __name__ == '__main__' and sys.argv[1] == 'bez_fs': bez_fs()


# Шаг 7 (justa): выписка о Юсте Мурашко (пометка исследователя, ссылка на ya.ru/archive) — прочитана целиком
# (Ведомость справок о судимости, ч. 2, 1885, кн. 6, скан 61, № 44151) и вынесена в находки azr-rev-1858.
def justa():
    zp = R + 'data/docs/azr-rev/zhiteli.csv'
    rows = list(csv.DictReader(open(zp, encoding='utf-8'))); head = list(rows[0].keys())
    x = next(r for r in rows if r['ID'] == 'AZR-R1858-0287')
    x['Пометки'] = re.sub(r'\s*·?\s*«41151\..*$', '', x['Пометки']).strip(' ·') + ' · пра суд 1885 гл. «Знаходкі»'
    s = io.StringIO(); w = csv.DictWriter(s, head, lineterminator='\r\n'); w.writeheader(); w.writerows(rows)
    open(zp, 'w', encoding='utf-8', newline='').write(s.getvalue())
    q = 'МУРАШКО, Юста Мартынова. Кр. Игуменск. у., д. Дудичей (поденщ.), 27 л., род. того же у., Дудичск. в., въ д. Озеричнѣ; приг. Минск. Окр. С., по 169 ст. У. о нак., въ тюрьму на 3 м. Исп. 30 Марта 1885 г.'
    find = {'kind': 'fact', 'date': '1885', 'source': 'Ведомость справок о судимости, ч. 2 (по приговорам общих судебных установлений), 1885, кн. 6, № 44151 — Национальная электронная библиотека; найдено исследователем (Kanstancin Ładućka)',
     'tag': {'ru': 'Поденщица из Озеричина в тюрьме', 'be': 'Падзёншчыца з Азярычына ў турме', 'en': 'A day labourer from Aziaryčyna in prison'},
     'text': {
      'ru': 'Юста Мартыновна Мурашко, уроженка Озеричина, 27 лет, жила поденщицей в Дудичах. Минский окружной суд приговорил её по ст. 169 Устава о наказаниях, налагаемых мировыми судьями, к трём месяцам тюрьмы; приговор исполнен 30 марта 1885 г.',
      'be': 'Юста Марцінаўна Мурашка, родам з Азярычына, 27 гадоў, жыла падзёншчыцай у Дудзічах. Мінскі акруговы суд прысудзіў яе паводле арт. 169 Статута аб пакараннях, якія накладаюцца міравымі суддзямі, да трох месяцаў турмы; прысуд выкананы 30 сакавіка 1885 г.',
      'en': 'Justa Murashka, daughter of Marcin, born in Aziaryčyna, aged 27, worked as a day labourer in Dudzičy. The Minsk circuit court sentenced her under art. 169 of the Statute on Penalties Imposed by Justices of the Peace to three months in prison; the sentence was carried out on 30 March 1885.'},
     'long': {
      'ru': 'Статья 169 Устава о наказаниях — кража, мошенничество или присвоение чужого имущества на небольшую сумму; за что именно судили Юсту, справка не говорит. Запись справки: «' + q + '» В ревизской сказке 1858 г. она — двухлетняя Юста Марцінаўна Хурс(евіч), внучка (двор 32); Мурашко — по-видимому, фамилия по мужу (так связал записи исследователь).',
      'be': 'Артыкул 169 Статута аб пакараннях — крадзеж, ашуканства або прысваенне чужой маёмасці на невялікую суму; за што менавіта судзілі Юсту, даведка не кажа. Запіс даведкі: «' + q + '» У рэвізскай казцы 1858 г. яна — двухгадовая Юста Марцінаўна Хурс(евіч), унучка (двор 32); Мурашка — відаць, прозвішча па мужу (так звязаў запісы даследчык).',
      'en': 'Article 169 of the Statute on Penalties covers petty theft, fraud or misappropriation; the record does not say what exactly Justa did. The record reads: “' + q + '” In the 1858 revision list she is two-year-old Justa Churs(ievič), daughter of Marcin, a granddaughter in household 32; Muraška is apparently her married name (the researcher linked the records).'}}
    vf = R + 'data/villages/aziarycyna.json'; j = json.load(open(vf, encoding='utf-8'))
    d = next(d for d in j['docs'] if d['key'] == 'azr-rev-1858')
    d['finds'] = [f for f in d.get('finds', []) if f.get('date') != '1885'] + [find]
    json.dump(j, open(vf, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(x['Пометки'])

if __name__ == '__main__' and sys.argv[1] == 'justa': justa()
