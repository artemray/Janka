#!/usr/bin/env python3
"""Шаблон «Сельхозперепись 1925 по району» (решение автора 04.12.2026: таких списков будет много; собирать по делу = району).

Источник: «Списки крестьянских хозяйств <района> <округа> на 1 января 1925 г.» (НАРБ, ф. 30, оп. 2; одно дело — один район).
Бланк, 23 графы: 1 название населённого пункта · 2 тип · 3 лист дела · 4 ФИО домохозяина · 5 национальность · 6 имеет ли землю ·
7 пользуется землёй (черезполосно, отрубом, хутором) · 8 полевой посев · 9 всего душ · 10 грамотных (кроме учащихся) ·
11 отсутствующих более 1 мес. · 12–18 скот (раб. лошади, жеребята > 1 г., раб. волы, коровы, тёлки и бычки > 1 г.,
свиньи > 4 мес., овцы) · 19–20 молотилки (конные, ручные) · 21 веялки · 22 промыслы, ремёсла · 23 число занятых лиц.
Вход — PDF выписки в этом виде (первые три графы в PDF вертикальные: «Ореховно / Начский с/с», «имение», «л.151»;
объединённая ячейка действует на строки ниже) или .xlsx с теми же 23 графами в шапке.

Один документ на дело (район): ключ sx1925-<ф>-<оп>-<д>, CSV data/docs/sx1925r/<ф>-<оп>-<д>.csv — все хозяйства района
(одна большая таблица; страница документа dokument.html?d=<ключ> — все места, листы и записи). У каждой деревни, сопоставленной
с местом сайта (--mesto «Как в деле=<id>»), — та же вкладка «Хозяйства 1925» с фильтром по «Место (id)» и ссылкой «Документ
целиком»; несопоставленные деревни остаются в таблице дела («без места») и сопоставляются следующим запуском.
Новые выписки того же дела дописываются (повтор той же строки целиком не добавляется).

Колонки CSV: ID (SX25R-<дело>-0001) · Год · Населённый пункт · Место (id) · Фамилия · Имя · Семья и прочее · Как у автора ·
Лист · Дело · Сельсовет · Тип НП · Проверено · затем графы бланка 5–23 под своими названиями (для скачивания и Google-таблицы).
«Семья и прочее» — как у списков 1925: «бел.; землю: да; чер.; посев: да; душ 6; грамотных 2; …»; прочерки не выводятся.

  python3 tools/sx1925_rajon.py ФАЙЛ.pdf                         — показать дело и деревни файла (ничего не пишет)
  (одинаковые названия в разных сельсоветах: --mesto "Спасское|Спасский с/с=<id>")
  python3 tools/sx1925_rajon.py ФАЙЛ.pdf --mesto "Ореховно=arechauna-nacha" [--mesto …] --sender "Имя" --uid UID [--sex f] [--ai]
      [--delo "НАРБ, ф. 30, оп. 2, д. 1530"] [--rajon "Ветринский район, Полоцкий округ"]   (по умолчанию — из шапки PDF)
Печатает «sx1925-…: N хозяйств (U новых), мест M»."""
import argparse, csv, json, os, re, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
G = ['Название НП', 'Тип НП', 'Лист', 'ФИО', 'Национальность', 'Имеет землю', 'Пользуется землёй', 'Полевой посев', 'Всего душ',
     'Грамотных', 'Отсутствующих', 'Рабочих лошадей', 'Жеребят', 'Рабочих волов', 'Коров', 'Тёлок и бычков', 'Свиней', 'Овец',
     'Молотилок конных', 'Молотилок ручных', 'Веялок', 'Промыслы, ремёсла', 'Занятых лиц']
HEAD = ['ID', 'Год', 'Населённый пункт', 'Место (id)', 'Фамилия', 'Имя', 'Семья и прочее', 'Как у автора', 'Лист', 'Дело',
        'Сельсовет', 'Тип НП', 'Проверено'] + G[4:]
FMT = [('Национальность', '{}'), ('Имеет землю', 'землю: {}'), ('Пользуется землёй', '{}'), ('Полевой посев', 'посев: {}'),
       ('Всего душ', 'душ {}'), ('Грамотных', 'грамотных {}'), ('Отсутствующих', 'отсутствующих {}'), ('Рабочих лошадей', 'раб. лошадей {}'),
       ('Жеребят', 'жеребят {}'), ('Рабочих волов', 'раб. волов {}'), ('Коров', 'коров {}'), ('Тёлок и бычков', 'телок и бычков {}'),
       ('Свиней', 'свиней {}'), ('Овец', 'овец {}'), ('Молотилок конных', 'молотилок конных {}'), ('Молотилок ручных', 'молотилок ручных {}'),
       ('Веялок', 'веялок {}'), ('Промыслы, ремёсла', '{}'), ('Занятых лиц', 'занятых лиц {}')]
DASH = ('—', '-', '–', '', 'графа не заполнена')

ap = argparse.ArgumentParser()
ap.add_argument('file', help='PDF/XLSX выписки или «-» (только пересобрать документ дела, нужен --delo)'); ap.add_argument('--mesto', action='append', default=[])
ap.add_argument('--sender', default=''); ap.add_argument('--uid', default=''); ap.add_argument('--sex', default='m')
ap.add_argument('--form', default='1925', choices=['1925', '1926', '1916']); ap.add_argument('--ai', action='store_true'); ap.add_argument('--delo', default=''); ap.add_argument('--rajon', default=''); ap.add_argument('--rajon-ru', default=''); ap.add_argument('--rajon-be', default=''); ap.add_argument('--rajon-en', default='')
a = ap.parse_args()
clean = lambda s: re.sub(r'\s+', ' ', str(s or '').replace('\n', ' ')).strip()

# --- чтение
head_text, note, rows = '', '', []
if a.file == '-': pass
elif a.file.lower().endswith('.pdf'):
    import pdfplumber
    def vtext(page, bbox):   # вертикальный текст ячейки: столбцы символов слева направо (допуск 3 pt), в столбце — снизу вверх
        cols = []
        for ch in sorted(page.within_bbox(bbox).chars, key=lambda c: c['x0']):
            if cols and ch['x0'] - cols[-1][0] < 3: cols[-1][1].append(ch)
            else: cols.append([ch['x0'], [ch]])
        lines = [''.join(c['text'] for c in sorted(cs, key=lambda c: -c['top'])) for _, cs in cols]
        return [clean(l) for l in lines if clean(l)]
    cur = ['', '', '', '']   # место, сельсовет, тип, лист
    with pdfplumber.open(a.file) as pdf:
        for page in pdf.pages:
            for t in page.find_tables():
                data = t.extract()
                for i, row in enumerate(t.rows):
                    cells = data[i]
                    first = clean(cells[0]) if cells else ''
                    if first.startswith(('НАРБ', 'НИАБ', 'ГА', 'Списки')): head_text = head_text or first; continue
                    if first.startswith('*'): note = first.lstrip('* '); continue
                    if len(cells) < 23 or not clean(cells[3]) or 'ФИО' in clean(cells[3]) or clean(cells[3]) == '4': continue
                    if row.cells[0]:
                        pl = vtext(page, row.cells[0]); cur[0] = pl[0] if pl else ''; cur[1] = ' '.join(pl[1:])
                    if row.cells[1]: cur[2] = ' '.join(vtext(page, row.cells[1]))
                    if row.cells[2]: cur[3] = ' '.join(vtext(page, row.cells[2]))
                    rows.append([cur[0], cur[2], cur[3]] + [clean(c) for c in cells[3:23]] + [cur[1]])
else:
    import openpyxl
    ws = openpyxl.load_workbook(a.file, data_only=True).active
    grid = [[clean(c) for c in r] for r in ws.iter_rows(values_only=True)]
    hi = next(i for i, r in enumerate(grid) if any('ФИО' in c.upper() for c in r))
    cur = ['', '', '']
    for r in grid[hi + 1:]:
        r = (r + [''] * 24)[:24]
        if r[3] in ('4',) or not any(r[3:]): continue   # пустое ФИО при других пометках в строке — строку оставить (решение Артёма 05.12.2026)
        for j in range(3):
            if r[j]: cur[j] = r[j]
        rows.append([cur[0], cur[1], cur[2]] + r[3:23] + [r[23] if len(r) > 23 else ''])
if not rows and a.file != '-': sys.exit('в файле не найдено ни одного хозяйства')

m = re.search(r'(НАРБ|НИАБ)\s*(\d+)[_ -](\d+)[_ -](\d+)', head_text)
DELO = a.delo or (f'{m.group(1)}, ф. {m.group(2)}, оп. {m.group(3)}, д. {m.group(4)}' if m else '')
if not DELO: sys.exit('шифр дела не найден в шапке — дайте --delo "НАРБ, ф. 30, оп. 2, д. …"')
num = re.findall(r'\d+', DELO.split(',', 1)[1] if ',' in DELO else DELO)
SH = '-'.join(num[:3])
F26 = a.form == '1926'   # «Список домохозяев» переписи 1926 — то же устройство «дело = район» (решение автора 04.12.2026)
if F26 and a.file != '-': sys.exit('список домохозяев 1926: новые файлы — tools/zagruzka.py vnesti --vid sd1926 --delo … (сам ляжет в дело)')
F16 = a.form == '1916'   # Всероссийская сельскохозяйственная перепись 1916 г. (новый шаблон 04.12.2026): дело = волость, тот же вход (.xlsx с 23 графами), «Семья и прочее» — из графы 5
BASE, DIR = ('sd1926', 'sd1926r') if F26 else ('sx1916', 'sx1916r') if F16 else ('sx1925', 'sx1925r')
KEY, CSV, MP = f'{BASE}-{SH}', f'data/docs/{DIR}/{SH}.csv', f'data/docs/{DIR}/{SH}.json'
# сведения о деле копятся в data/docs/sx1925r/<дело>.json: район (род. п. — как в шапке дела), листов в деле, пометки выписок, отправители
META = json.load(open(P(MP), encoding='utf-8')) if os.path.exists(P(MP)) else {'delo': DELO, 'rajon': {}, 'total': '', 'notes': [], 'senders': []}
mr = re.search(r'хозяйств\s+(.+?)\s+на\s+01', head_text)
RAJ = a.rajon or (re.sub(r'\*', '', mr.group(1)).strip() if mr else '') or META['rajon'].get('gen', '')
mt = re.search(r'\((\d+)\s*л\.\)', head_text); TOTAL = (f'{mt.group(1)} л.' if mt else '') or META.get('total', '')
def nom(x):   # «Ветринского района Полоцкого округа» → «Ветринский район, Полоцкий округ»
    x = re.sub(r'(\w+)ского\b', r'\1ский', x); x = re.sub(r'(\w+)цкого\b', r'\1цкий', x)
    return re.sub(r'\s+(\w+ий) округа', r', \1 округ', x.replace(' района', ' район'))
RN = {'ru': a.rajon_ru or META['rajon'].get('ru') if F16 else nom(RAJ), 'be': a.rajon_be or META['rajon'].get('be') or nom(RAJ), 'en': a.rajon_en or META['rajon'].get('en') or nom(RAJ)}
META.update({'delo': DELO, 'rajon': {'gen': RAJ, **RN}, 'total': TOTAL})
if note and note not in META['notes']: META['notes'].append(note)

places = collections.Counter((r[0], r[23]) for r in rows)
if not a.sender and a.file != '-':
    print(f'{DELO} · {RN["ru"]} · {TOTAL}\n{note}')
    for (pl, ss), n in places.most_common(): print(f'  {pl} ({ss}): {n}')
    sys.exit(0)
M = dict(x.split('=', 1) for x in a.mesto)
for x in M.values():
    if not os.path.exists(P('data/villages', x + '.json')): sys.exit(f'нет страницы места {x}')

# --- CSV дела: старые строки остаются, повтор целиком не добавляется
old = list(csv.DictReader(open(P(CSV), encoding='utf-8'))) if os.path.exists(P(CSV)) else []
sig = lambda d: tuple(d.get(k, '') for k in ['Населённый пункт', 'Лист', 'Как у автора'] + G[4:] + (['Семья и прочее'] if F16 else []))   # 1916: номер двора — в «Семья и прочее»; тёзки из разных дворов не склеиваются (решение Артёма 05.12.2026)
seen = {sig(d) for d in old}
for d in old:   # новые сопоставления мест применяются и к прежним строкам
    if not d['Место (id)']: d['Место (id)'] = M.get(f"{d['Населённый пункт']}|{d.get('Сельсовет', '')}", M.get(d['Населённый пункт'], ''))
new = []
for r in rows:
    d = {'Год': '1925', 'Населённый пункт': r[0], 'Место (id)': M.get(f'{r[0]}|{r[23]}', M.get(r[0], '')), 'Лист': r[2], 'Дело': DELO, 'Сельсовет': r[23], 'Тип НП': r[1],
         'Как у автора': r[3], 'Проверено': '' if a.ai else 'да'}
    fam, _, nm = r[3].partition(' '); d['Фамилия'], d['Имя'] = fam, nm
    for k, v in zip(G[4:], r[4:23]): d[k] = v
    d['Семья и прочее'] = '; '.join(f.format(d[k]) for k, f in FMT if d[k] not in DASH)
    if F16: d['Год'] = '1916'; d['Семья и прочее'] = r[4]; d.update({k: '' for k in G[4:]})
    if sig(d) in seen: continue
    seen.add(sig(d)); new.append(d)
allr = old + new
allr.sort(key=lambda d: (d['Сельсовет'], d['Населённый пункт'], [int(x) for x in re.findall(r'\d+', d['Лист'])[:1]] or [0]))
PFX = f'{"SD26R" if F26 else "SX16R" if F16 else "SX25R"}-{SH.replace("-", "")}-'   # ID постоянные (правки посетителей привязаны к ID): прежние не меняются, новым — следующий номер
nxt = max([int(d['ID'][len(PFX):]) for d in old if d.get('ID', '').startswith(PFX) and d['ID'][len(PFX):].isdigit()] + [0])
for d in new: nxt += 1; d['ID'] = f'{PFX}{nxt:04d}'
os.makedirs(os.path.dirname(P(CSV)), exist_ok=True)
with open(P(CSV), 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, HEAD); w.writeheader(); w.writerows(allr)

# --- документ: на страницах всех сопоставленных мест дела
def souls(rs):   # «Всего душ»; у перенесённых списков — «душ N» в «Семья и прочее»
    t = 0
    for x in rs:
        v = x.get('Всего душ') or ''
        if v.isdigit(): t += int(v)
        else:
            m_ = re.search(r'(?:^|; )душ (\d+)', x.get('Семья и прочее') or ''); t += int(m_.group(1)) if m_ else 0
    return t
n, ns, nv = len(allr), len({d['Сельсовет'] for d in allr if d['Сельсовет']}), len({d['Населённый пункт'] for d in allr})
sov = ', '.join(sorted({d['Сельсовет'] for d in allr if d['Сельсовет']})); sov = f' ({sov})' if sov else ''
DESC = {
 'ru': f'«Списки крестьянских хозяйств {RAJ} на 1 января 1925 г.» (сельскохозяйственная перепись): по каждому хозяйству — домохозяин, национальность, есть ли земля и посев, как пользуется землёй (черезполосно, отрубом, хутором), всего душ, грамотных и отсутствующих, скот, молотилки и веялки, промыслы. Одна таблица на всё дело (район); на странице деревни — её хозяйства. В индексе — выписки: хозяйств — {n}, душ — {souls(allr)}, населённых пунктов — {nv}{sov}. Записи как в источнике.',
 'be': f'«Спісы сялянскіх гаспадарак {RAJ} на 1 студзеня 1925 г.» (сельскагаспадарчы перапіс): па кожнай гаспадарцы — гаспадар, нацыянальнасць, ці ёсць зямля і пасеў, як карыстаецца зямлёй (церазпалосна, адрубам, хутарам), усяго душ, пісьменных і адсутных, жывёла, малатарні і веялкі, промыслы. Адна табліца на ўсю справу (раён); на старонцы вёскі — яе гаспадаркі. У індэксе — выпіскі: гаспадарак — {n}, душ — {souls(allr)}, населеных пунктаў — {nv}{sov}. Запісы як у крыніцы.',
 'en': f'“Lists of peasant households of {RAJ} as of 1 January 1925” (agricultural census): for every household — the head, nationality, whether it has land and a field crop, how the land is held (in strips, as an otrub or a khutor), total persons, the literate and the absent, livestock, threshers and winnowers, trades. One table for the whole file (district); a village page shows its own households. The index holds extracts: {n} households, {souls(allr)} persons, {nv} settlements{sov}. Entries are as in the source.'}
if F26:
    def souls(rs): return sum(int(m_.group(1)) for x in rs for m_ in [re.search(r'всего (\d+)', x.get('Семья и прочее') or '')] if m_)
    DESC = {
     'ru': f'Всесоюзная перепись населения 1926 года, «Списки домохозяев» {RAJ}: домохозяин (как в бланке), народность и число личных листков на членов хозяйства — мужского, женского и обоего пола. Одна таблица на всё дело (район); на странице деревни — её хозяйства. В индексе: хозяйств — {n}, человек по листкам — {souls(allr)}, населённых пунктов — {nv}{sov}. Записи как в источнике.',
     'be': f'Усесаюзны перапіс насельніцтва 1926 года, «Спісы гаспадароў» {RAJ}: гаспадар (як у бланку), народнасць і колькасць асабовых лісткоў на членаў гаспадаркі — мужчынскага, жаночага і абодвух полаў. Адна табліца на ўсю справу (раён); на старонцы вёскі — яе гаспадаркі. У індэксе: гаспадарак — {n}, чалавек паводле лісткоў — {souls(allr)}, населеных пунктаў — {nv}{sov}. Запісы як у крыніцы.',
     'en': f'1926 All-Union census, “Lists of householders” of {RAJ}: head of household (as on the form), nationality and the number of personal census sheets for the household — male, female and total. One table for the whole file (district); a village page shows its own households. The index holds {n} households, {souls(allr)} people by the sheets, {nv} settlements{sov}. Entries are as in the source.'}
if F16:
    DESC = {
     'ru': f'Всероссийская сельскохозяйственная перепись 1916 года, {RN["ru"]}: дворы по деревням — номер двора, глава двора, сельское общество. Одна таблица на всё дело; на странице деревни — её дворы. В индексе {n} дворов, {nv} поселений. Записи — как в источнике.',
     'be': f'Усерасійскі сельскагаспадарчы перапіс 1916 года, {RN["be"]}: двары па вёсках — нумар двара, гаспадар, сельскае таварыства. Адна табліца на ўсю справу; на старонцы вёскі — яе двары. У індэксе {n} двароў, {nv} паселішчаў. Запісы — як у крыніцы.',
     'en': f'1916 All-Russian agricultural census, {RN["en"]}: households by village — household number, head of household, village community. One table for the whole file; a village page shows its own households. The index holds {n} households in {nv} settlements. Entries are as in the source.'}
for x in META['notes']: DESC['ru'] += f' {x}.'
senders = META['senders']
WHAT = {'ru': 'список домохозяев 1926', 'be': 'спіс гаспадароў 1926', 'en': 'list of householders, 1926'} if F26 else {'ru': 'сельхозперепись 1916', 'be': 'сельгаспперапіс 1916', 'en': 'agricultural census, 1916'} if F16 else {'ru': 'список хозяйств 1925', 'be': 'спіс гаспадарак 1925', 'en': 'list of households, 1925'}
for vf in [P('data/villages', x + '.json') for x in dict.fromkeys(M.values())] + [P('data/villages', d['Место (id)'] + '.json') for d in old if d['Место (id)']]:
    if not os.path.exists(vf): continue
    v = json.load(open(vf, encoding='utf-8'))
    prev = next((d for d in v.get('docs', []) if d.get('key') == KEY), None)
    for x in (prev or {}).get('senders', []):
        if x not in senders: senders.append(x)
if a.sender:
    me = {k: x for k, x in {'name': a.sender, 'uid': a.uid, 'sex': a.sex, 'what': WHAT}.items() if x}
    if not any((x.get('uid') or x['name']) == (a.uid or a.sender) for x in senders): senders.append(me)
json.dump(META, open(P(MP), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
TAB = {'tab': {'ru': 'Домохозяева 1926', 'be': 'Гаспадары 1926', 'en': 'Householders 1926'}, 'tabShort': {'ru': 'дом.', 'be': 'гасп.', 'en': 'hh.'},
       'title': {'ru': 'Списки домохозяев (перепись 1926)', 'be': 'Спісы гаспадароў (перапіс 1926)', 'en': 'Lists of householders (1926 census)'}} if F26 else \
      {'tab': {'ru': 'Хозяйства 1916', 'be': 'Гаспадаркі 1916', 'en': 'Households 1916'}, 'tabShort': {'ru': 'хоз.', 'be': 'гасп.', 'en': 'hh.'},
       'title': {'ru': 'Сельскохозяйственная перепись 1916 г.', 'be': 'Сельскагаспадарчы перапіс 1916 г.', 'en': 'Agricultural census of 1916'}} if F16 else \
      {'tab': {'ru': 'Хозяйства 1925', 'be': 'Гаспадаркі 1925', 'en': 'Households 1925'}, 'tabShort': {'ru': 'хоз.', 'be': 'гасп.', 'en': 'hh.'},
       'title': {'ru': 'Списки крестьянских хозяйств на 1 января 1925 г.', 'be': 'Спісы сялянскіх гаспадарак на 1 студзеня 1925 г.', 'en': 'Lists of peasant households as of 1 January 1925'}}
COL3 = {'ru': 'Народность и листки (муж., жен., всего)', 'be': 'Народнасць і лісткі (муж., жан., усяго)', 'en': 'Nationality and census sheets (male, female, total)'} if F26 else \
       {'ru': 'Двор и общество', 'be': 'Двор і таварыства', 'en': 'Household and community'} if F16 else \
       {'ru': 'Национальность, земля, душ, скот', 'be': 'Нацыянальнасць, зямля, душ, жывёла', 'en': 'Nationality, land, persons, livestock'}
SRC = f'Списки домохозяев {RAJ} (перепись 1926)' if F26 else f'Всероссийская сельскохозяйственная перепись 1916 года. {RN["ru"]}' if F16 else f'Списки крестьянских хозяйств {RAJ} на 1 января 1925 г.'
YR = '1926' if F26 else '1916' if F16 else '1925'
mids = sorted({d['Место (id)'] for d in allr if d['Место (id)']})
for mid in mids:
    rs = [d for d in allr if d['Место (id)'] == mid]
    vf = P('data/villages', mid + '.json'); v = json.load(open(vf, encoding='utf-8'))
    doc = {'key': KEY, 'type': 'list', 'kind': 'list', 'sheet': '', 'local': True,
           **TAB,
           'subtitle': RN, 'year': YR,
           'filter': {'col': 'Место (id)', 'vals': [mid]},
           'cols': [{'ru': 'Фамилия', 'be': 'Прозвішча', 'en': 'Surname'}, {'ru': 'Имя и отчество', 'be': 'Імя і імя па бацьку', 'en': 'Name and patronymic'},
                    COL3,
                    {'ru': 'Лист', 'be': 'Ліст', 'en': 'Page'}],
           'description': DESC, 'households': len(rs), 'csv': {'zhiteli': CSV},
           'sources': [{'code': DELO, 'doc': SRC, 'years': YR, 'leaves': TOTAL,
                        'records': f'хозяйств {n} (выписки)', 'link': ''}],
           'downloads': [{'label': 'CSV (всё дело)', 'href': CSV}], 'senders': senders}
    v['docs'] = [x for x in v.get('docs', []) if x.get('key') != KEY] + [doc]
    open(vf, 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False, indent=1) + '\n')
un = sorted({d['Населённый пункт'] for d in allr if not d['Место (id)']})
print(f'{KEY}: {len(rows)} хозяйств, {len(new)} новых; мест {len(mids)}' + (f'; без места: {", ".join(un)}' if un else ''))
