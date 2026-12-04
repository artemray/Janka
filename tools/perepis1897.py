#!/usr/bin/env python3
"""Шаблон «Перепись 1897» (решение автора 04.12.2026: новый вид документа).

Первая всеобщая перепись населения Российской империи 1897 г. Дело — одно поселение: обложка (форма I) со сводкой
переписных листов и сами переписные листы (форма А — крестьянские хозяйства, форма Б — прочие).
Индекс — .xlsx с листами:
  «Жители» — строка = человек; графы формы А 1–14 по порядку, поля двора повторяются в каждой строке:
     № переписного листа · Кадр · Лист дела · Хозяин двора · Свой двор · Жилых строений · № в листе · Фамилия ·
     Имя и отчество · Отметка (слепой, немой…) · Пол · Отношение к главе · Возраст · Семейное положение · Сословие ·
     Где родился · Где приписан · Где обыкновенно проживает · Отсутствие, временное пребывание · Вероисповедание ·
     Родной язык · Умеет читать · Где обучался · Занятие главное · Занятие побочное · Воинская повинность · Примечание
  «Обложка» (если есть) — строка = переписной лист: № · наличных м./ж. · постоянно живущих м./ж. ·
     некрестьянских сословий м./ж. · приписанных крестьян м./ж. · Примечание; строка «Всего» — итог обложки.
Обязательны только «Фамилия» и «Имя и отчество»; колонки узнаются по началу заголовка. «Примечание» на сайт не идёт.

Документ места: ключ p1897-<id>, CSV data/docs/p1897/<id>.csv (ID P1897-<ID>-0001), сводка обложки —
data/docs/p1897/<id>-oblozhka.csv (csv.dvory → лист «Дворы» Google-таблицы); type list, вкладка «Перепись 1897».
Колонки CSV — как у списков: ID · Год · Населённый пункт · Место (id) · Фамилия · Имя · Семья и прочее · Как у автора ·
Лист · Дело · Проверено. «Семья и прочее»: «лист № 198, хозяин двора …; хозяинъ; м., 50 лет; жен.; сословие …;
родился здѣсь; приписан здѣсь; живёт …; отсутствие …; вероисп. прав.; родной язык …; читать: нѣтъ; занятие …».
Записи как в источнике (дореформенная орфография остаётся); «—», «-» и пустые графы не выводятся.
Повторный запуск для того же места и того же дела заменяет его строки.

  python3 tools/perepis1897.py ФАЙЛ.xlsx --mesto <id> --as "деревня Котельня-Боярская" --volost <id из volosti.json> \
      --delo "НИАБ, ф. 100, оп. 1, д. 88" --sender "Имя" --uid UID [--sex m|f] [--ai] [--sheet <id Google-таблицы>]
Печатает «p1897-<id>: N человек, U уникальных»."""
import argparse, csv, json, os, re, sys
import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
HEAD = ['ID', 'Год', 'Населённый пункт', 'Место (id)', 'Фамилия', 'Имя', 'Семья и прочее', 'Как у автора', 'Лист', 'Дело', 'Проверено']
OHEAD = ['№ переписного листа', 'Наличных м.', 'Наличных ж.', 'Постоянно живущих м.', 'Постоянно живущих ж.',
         'Некрестьянских сословий м.', 'Некрестьянских сословий ж.', 'Приписанных крестьян м.', 'Приписанных крестьян ж.', 'Отметка']
DASH = ('—', '-', '–', '', 'графа не заполнена')

ap = argparse.ArgumentParser()
ap.add_argument('xlsx'); ap.add_argument('--mesto', required=True); ap.add_argument('--as', dest='as_', required=True)
ap.add_argument('--volost', default=''); ap.add_argument('--delo', default='')
ap.add_argument('--sender', required=True); ap.add_argument('--uid', default=''); ap.add_argument('--sex', default='m')
ap.add_argument('--sheet', default=''); ap.add_argument('--ai', action='store_true')
a = ap.parse_args()
KEY = f'p1897-{a.mesto}'
CSV, OCSV = f'data/docs/p1897/{a.mesto}.csv', f'data/docs/p1897/{a.mesto}-oblozhka.csv'
DELO = a.delo or '(шифр не установлен)'
vf = P('data/villages', a.mesto + '.json')
if not os.path.exists(vf): sys.exit(f'нет страницы места {vf}')

wb = openpyxl.load_workbook(a.xlsx, data_only=True)
def grid(name):
    ws = wb[name]
    return [[('' if c is None else re.sub(r'\s+', ' ', str(c)).strip()) for c in r] for r in ws.iter_rows(values_only=True)]

# --- жители
G = grid('Жители') if 'Жители' in wb.sheetnames else grid(wb.sheetnames[0])
H = G[0]
def col(start):
    for j, h in enumerate(H):
        if h.lower().startswith(start.lower()): return j
    return None
C = {k: col(s) for k, s in [('list', '№ переписн'), ('kadr', 'Кадр'), ('leaf', 'Лист дела'), ('host', 'Хозяин'), ('own', 'Свой двор'),
                            ('bld', 'Жилых стро'), ('no', '№ в листе'), ('fam', 'Фамилия'), ('name', 'Имя'), ('mark', 'Отметка'),
                            ('sex', 'Пол'), ('rel', 'Отношение'), ('age', 'Возраст'), ('mar', 'Семейное'), ('est', 'Сословие'),
                            ('born', 'Где родился'), ('reg', 'Где приписан'), ('live', 'Где обыкновенно'), ('abs', 'Отсутствие'),
                            ('rel2', 'Вероисп'), ('lang', 'Родной язык'), ('read', 'Умеет читать'), ('school', 'Где обуч'),
                            ('job', 'Занятие главное'), ('job2', 'Занятие побоч'), ('mil', 'Воинская'), ('note', 'Примечание')]}
if C['fam'] is None or C['name'] is None: sys.exit('нет колонок «Фамилия» и «Имя и отчество» на листе «Жители»')

def text(g):
    ok = lambda k: g(k) not in DASH
    sa = ', '.join(x for x in [g('sex') if ok('sex') else '', f"{g('age')} лет" if ok('age') else ''] if x)
    parts = [f"лист № {g('list')}" + (f", хозяин двора {g('host')}" if ok('host') else '') if ok('list') else (f"хозяин двора {g('host')}" if ok('host') else ''),
             g('mark') if ok('mark') else '', g('rel') if ok('rel') else '', sa, g('mar') if ok('mar') else '', g('est') if ok('est') else '',
             f"родился: {g('born')}" if ok('born') else '', f"приписан: {g('reg')}" if ok('reg') else '',
             f"проживает: {g('live')}" if ok('live') else '', f"отсутствие: {g('abs')}" if ok('abs') else '',
             f"вероисп. {g('rel2')}" if ok('rel2') else '', f"родной язык: {g('lang')}" if ok('lang') else '',
             f"читать: {g('read')}" if ok('read') else '', f"обучался: {g('school')}" if ok('school') else '',
             f"занятие: {g('job')}" if ok('job') else '', f"побочное: {g('job2')}" if ok('job2') else '',
             f"воинская повинность: {g('mil')}" if ok('mil') else '']
    return '; '.join(x for x in parts if x)

out, seen, sexes = [], set(), {'м': 0, 'ж': 0}
for r in G[1:]:
    g = lambda k: (r[C[k]] if C[k] is not None and C[k] < len(r) else '').strip()
    fam, nm = g('fam'), g('name')
    if not (fam or nm): continue
    k = tuple(x for j, x in enumerate(r) if j not in (C['no'], C['kadr'], C['note']))
    uniq = k not in seen; seen.add(k)
    if uniq:
        s = g('sex').lower()[:1]
        if s in sexes: sexes[s] += 1
    out.append({'Год': '1897', 'Населённый пункт': a.as_, 'Место (id)': a.mesto, 'Фамилия': fam, 'Имя': nm,
                'Семья и прочее': text(g), 'Как у автора': ' '.join(x for x in [fam, nm] if x),
                'Лист': g('leaf') or (f"переписной лист № {g('list')}" if g('list') else ''), 'Дело': DELO,
                'Проверено': '' if a.ai else 'да', '_list': g('list')})
n = len(seen)

# --- обложка
cover, tot = [], None
if 'Обложка' in wb.sheetnames:
    for r in grid('Обложка')[1:]:
        r = (r + [''] * 10)[:10]
        if not r[0] and not r[9]: continue
        if r[0].lower().startswith('всего'): tot = r; continue
        if r[0]: cover.append(r)
num = lambda s: int(s) if s.isdigit() else 0
hh = len(cover)
lists = list(dict.fromkeys(r['_list'] for r in out if r['_list']))

# --- CSV
os.makedirs(P('data/docs/p1897'), exist_ok=True)
old = list(csv.DictReader(open(P(CSV), encoding='utf-8'))) if os.path.exists(P(CSV)) else []
old = [r for r in old if not (r['Место (id)'] == a.mesto and r['Дело'] == DELO)]
pre = 'P1897-' + re.sub(r'[^a-z0-9]', '', a.mesto)[:10].upper() + '-'
allr = old + [{k: v for k, v in r.items() if not k.startswith('_')} for r in out]
for i, r in enumerate(allr, 1): r['ID'] = f'{pre}{i:04d}'
with open(P(CSV), 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, HEAD); w.writeheader(); w.writerows(allr)
if cover:
    with open(P(OCSV), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f); w.writerow(OHEAD); w.writerows(cover + ([tot] if tot else []))

# --- документ места
v = json.load(open(vf, encoding='utf-8'))
reg = {'ru': '', 'be': '', 'en': ''}
if a.volost:
    VOL = json.load(open(P('data/spravochnik/volosti.json'), encoding='utf-8'))[a.volost]
    U = json.load(open(P('data/spravochnik/uezdy.json'), encoding='utf-8'))[VOL['uezd']]
    reg = {l: ', '.join(x for x in [VOL[l], U[l], U.get('gub', {}).get(l, '')] if x) for l in reg}
rg = lambda l, pre: f'{pre}{reg[l]}' if reg[l] else ''
lst = ', '.join(f'№ {x}' for x in lists)
if tot:
    T = dict(zip(OHEAD, tot))
    pm, pf = num(T['Наличных м.']), num(T['Наличных ж.'])
    cov = {'ru': f' По обложке — {hh} переписных листов, наличного населения {pm + pf} (м. {pm}, ж. {pf}).',
           'be': f' Паводле вокладкі — {hh} перапісных лістоў, наяўнага насельніцтва {pm + pf} (м. {pm}, ж. {pf}).',
           'en': f' The cover lists {hh} census sheets, {pm + pf} people present ({pm} male, {pf} female).'}
else: cov = {'ru': '', 'be': '', 'en': ''}
how = {'ru': 'Индекс сделан ИИ по сканам, со сканом человеком не сверен' if a.ai else 'Индекс набран вручную',
       'be': 'Індэкс зроблены ШІ па сканах, са сканам чалавекам не звераны' if a.ai else 'Індэкс набраны ўручную',
       'en': 'The index was made by AI from the scans and has not been checked against them by a person' if a.ai else 'The index was typed by hand'}
doc = {
    'key': KEY, 'type': 'list', 'kind': 'list', 'sheet': a.sheet, **({} if a.sheet else {'local': True}),
    'tab': {'ru': 'Перепись 1897', 'be': 'Перапіс 1897', 'en': 'Census 1897'}, 'tabShort': {'ru': '1897', 'be': '1897', 'en': '1897'},
    'title': {'ru': 'Первая всеобщая перепись населения 1897 г.', 'be': 'Першы ўсеагульны перапіс насельніцтва 1897 г.', 'en': 'First General Census of 1897'},
    'year': '1897',
    'filter': {'col': 'Место (id)', 'vals': [a.mesto]},
    'cols': [{'ru': 'Фамилия', 'be': 'Прозвішча', 'en': 'Surname'}, {'ru': 'Имя и отчество', 'be': 'Імя і імя па бацьку', 'en': 'Name and patronymic'},
             {'ru': 'Двор, возраст, сословие, занятие', 'be': 'Двор, узрост, саслоўе, занятак', 'en': 'Household, age, estate, occupation'},
             {'ru': 'Лист', 'be': 'Ліст', 'en': 'Page'}],
    'description': {
        'ru': f'Первая всеобщая перепись населения Российской империи 1897 года, {a.as_}{rg("ru", " (")}{")" if reg["ru"] else ""}. Переписные листы формы А ({lst}): каждый член хозяйства — пол, отношение к главе, возраст, семейное положение, сословие, где родился, приписан и живёт, отлучка, вероисповедание, родной язык, грамотность, занятие. {n} человек (м. {sexes["м"]}, ж. {sexes["ж"]}).{cov["ru"]} {how["ru"]}; записи как в источнике, в дореформенной орфографии.',
        'be': f'Першы ўсеагульны перапіс насельніцтва Расійскай імперыі 1897 года, {a.as_}{rg("be", " (")}{")" if reg["be"] else ""}. Перапісныя лісты формы А ({lst}): кожны член гаспадаркі — пол, адносіны да галавы, узрост, сямейны стан, саслоўе, дзе нарадзіўся, прыпісаны і жыве, адлучка, веравызнанне, родная мова, пісьменнасць, занятак. {n} чалавек (м. {sexes["м"]}, ж. {sexes["ж"]}).{cov["be"]} {how["be"]}; запісы як у крыніцы, у дарэформенным правапісе.',
        'en': f'First General Census of the Russian Empire, 1897: {a.as_}{rg("en", " (")}{")" if reg["en"] else ""}. Census sheets of form A ({lst}): every member of the household — sex, relation to the head, age, marital status, estate, place of birth, registration and residence, absence, religion, native language, literacy, occupation. {n} people ({sexes["м"]} male, {sexes["ж"]} female).{cov["en"]} {how["en"]}; entries are as in the source, in pre-reform spelling.'},
    'people': n, **({'households': hh} if hh else {}),
    'csv': {'zhiteli': CSV, **({'dvory': OCSV} if cover else {})},
    'sources': [{'code': DELO, 'doc': f'Перепись 1897: {a.as_}' + (' — обложка (форма I) и переписные листы' if cover else ' — переписные листы'),
                 'years': '1897', 'leaves': ', '.join(dict.fromkeys(r['Лист'] for r in out if r['Лист'])),
                 'records': f'человек {n}' + (f'; обложка — {hh} листов' if cover else ''), 'link': ''}],
    'downloads': [{'label': 'CSV', 'href': CSV}] + ([{'label': 'CSV (обложка)', 'href': OCSV}] if cover else []),
    'senders': [{k: x for k, x in {'name': a.sender, 'uid': a.uid, 'sex': a.sex, 'what': {'ru': 'перепись 1897', 'be': 'перапіс 1897', 'en': 'census, 1897'}}.items() if x}],
}
v['docs'] = [d for d in v.get('docs', []) if d.get('key') != KEY] + [doc]
open(vf, 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False, indent=1) + '\n')
print(f'{KEY}: {len(out)} человек, {n} уникальных; обложка — {hh} листов')
