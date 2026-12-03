#!/usr/bin/env python3
"""Шаблон «Школьная перепись 1927» (решение автора 04.12.2026: новый вид документа).

Всесоюзная школьная перепись 15 декабря 1927 г., «Ведомости учащихся школ Соцвоса». В листе — одна или несколько
школ подряд; у каждой шапка: [Ф. 30, Оп. 2, Д. 5147] · Наименование школы — Себякская · Тип школы · Республика ·
Округ · Район · д. Коньки (где школа) · затем бланк: № · Фамилии учащихся · пол · возраст к 15.12.1927 · народность ·
родной язык · на чьём иждивении · главное занятие отца (ремесло/работа; хозяин/член артели/служащий; имеет ли
служащих; предприятие; иные источники) · какой год учится · в каком возрасте поступил · в какой группе · который год
в ней · язык обучения · где живёт · расстояние до школы, км · если не дома — на каком расстоянии · лист (без заголовка).
Строка «Ф. …» действует на все школы ниже до следующей такой строки; «(ПОВТОР)» — копия списка из другого дела.

Список школы — документ места, где школа (строка «д. …» шапки): ключ sh1927-<id места>, CSV data/docs/sh1927/<id>.csv,
вкладка «Ученики» (type list, как списки 1925/1926). Колонки CSV — как у списков: ID (SH27-…), Год, Населённый пункт,
Место (id), Фамилия, Имя, Семья и прочее (школа, №, пол и возраст, народность, язык, иждивение, занятие отца, учёба,
где живёт), Как у автора, Лист, Дело. Записи как в источнике; «-», «графа не заполнена» не выводятся.
Повторный запуск для того же места и того же дела заменяет его строки.

  python3 tools/shkola1927.py ФАЙЛ.xlsx --list "Ученики"                      — школы листа и число учеников
  python3 tools/shkola1927.py ФАЙЛ.xlsx --list "Ученики" --shkola "Себякская=konki-viciebsk" [--shkola …] \
      --sender "Имя на сайте" --uid UID [--sex m|f] [--arhiv НАРБ]
Печатает по месту: «sh1927-<id>: N учеников, U уникальных» (повтор из другого дела в уникальные не идёт)."""
import argparse, collections, csv, json, os, re, sys
import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
HEAD = ['ID', 'Год', 'Населённый пункт', 'Место (id)', 'Фамилия', 'Имя', 'Семья и прочее', 'Как у автора', 'Лист', 'Дело']
DASH = ('—', '-', '–', '', 'графа не заполнена')

ap = argparse.ArgumentParser()
ap.add_argument('xlsx'); ap.add_argument('--list', default='')
ap.add_argument('--shkola', action='append', default=[]); ap.add_argument('--arhiv', default='НАРБ')
ap.add_argument('--sender', default=''); ap.add_argument('--uid', default=''); ap.add_argument('--sex', default='m')
a = ap.parse_args()

wb = openpyxl.load_workbook(a.xlsx, data_only=True)
ws = wb[a.list] if a.list else wb.active
G = [[('' if c is None else str(c).strip()) for c in r] for r in ws.iter_rows(values_only=True)]
W = max(len(r) for r in G); G = [r + [''] * (W - len(r)) for r in G]
num = lambda s: re.sub(r'\.0$', '', s)

# --- школы
blocks, delo, povtor = [], '', False
for i, r in enumerate(G):
    t = r[0]
    m = re.match(r'^Ф\.\s*(\d+)\s*,\s*Оп\.\s*(\d+)\s*,\s*Д\.\s*(\d+)', t, re.I)
    if m:
        delo = f'{a.arhiv}, ф. {m.group(1)}, оп. {m.group(2)}, д. {m.group(3)}'; povtor = 'ПОВТОР' in t.upper(); continue
    m = re.match(r'^Наименование школы\s*-\s*(.+)$', t, re.I)
    if m:
        blocks.append({'name': m.group(1).strip(), 'delo': delo, 'povtor': povtor, 'meta': {}, 'as': '', 'head': None, 'rows': []}); continue
    if not blocks: continue
    b = blocks[-1]
    if b['head'] is None:
        m = re.match(r'^(Тип школы|Республика|Округ|Район)\s*-\s*(.*)$', t, re.I)
        if m: b['meta'][m.group(1).lower()] = m.group(2).strip()
        elif t.startswith('№'): b['head'] = i
        elif t and not any(r[1:]): b['as'] = t
    elif re.fullmatch(r'\d+(\.0)?', t):
        b['rows'].append(r)

if not a.shkola:
    for b in blocks:
        print(f"{b['name']} | {b['meta'].get('тип школы', '')} | {b['as']} | {b['delo']}{' (повтор)' if b['povtor'] else ''} | {len(b['rows'])} учеников")
    sys.exit()

# --- колонки по шапке (две строки)
def cols(b):
    h1, h2 = G[b['head']], G[b['head'] + 1]
    H = [(h1[j] + ' ' + h2[j]).lower().strip() for j in range(W)]
    def c(*keys, exact=None):
        for j, h in enumerate(H):
            if exact is not None and h1[j].lower().strip() == exact: return j
            if exact is None and all(k in h for k in keys): return j
        return None
    L = next((j for j in range(W) if not H[j] and sum(1 for r in b['rows'] if re.match(r'^(лист|л\.)\s*\d', r[j], re.I)) > len(b['rows']) / 2), None)
    return {'no': c('№'), 'name': c('фамили'), 'sex': c(exact='пол'), 'age': c('возраст к'), 'nar': c('народност'), 'lang': c('родной язык'),
            'izh': c('ижд'), 'rem': c('ремесло'), 'hoz': c('член артели'), 'sluzh': c('имеет ли служащ'), 'pred': c('предприят'),
            'ist': c('источники'), 'god': c('какой год'), 'post': c('поступил'), 'grp': c('группе'), 'vgrp': c('который год'),
            'yaz': c('каком языке'), 'zhiv': c('где живет'), 'ras': c('расстояние от дома'), 'ras2': c('не дома'), 'list': L}

def text(r, C, school):
    g = lambda k: (num(r[C[k]]).strip() if C.get(k) is not None else '')
    ok = lambda k: g(k) not in DASH
    sex_age = ', '.join(x for x in [g('sex') if ok('sex') else '', f"{g('age')} лет" if ok('age') else ''] if x)
    otec = ', '.join(x for x in [g('rem') if ok('rem') else '', g('hoz') if ok('hoz') else '',
                                  f"служащих: {g('sluzh')}" if ok('sluzh') else '', g('pred') if ok('pred') else '',
                                  g('ist') if ok('ist') else ''] if x)
    ucheba = ', '.join(x for x in [f"учится {g('god')}-й год" if ok('god') else '', f"поступил в {g('post')} лет" if ok('post') else '',
                                    f"группа {g('grp')}" if ok('grp') else '', f"в ней {g('vgrp')}-й год" if ok('vgrp') else '',
                                    f"язык обучения {g('yaz')}" if ok('yaz') else ''] if x)
    zhiv = ', '.join(x for x in [g('zhiv') if ok('zhiv') else '', f"до школы {g('ras')} км" if ok('ras') else '',
                                  f"от дома {g('ras2')}" if ok('ras2') else ''] if x)
    parts = [f'{school} школа', f"№ {g('no')}" if g('no') else '', sex_age,
             f"народность {g('nar')}" if ok('nar') else '', f"родной язык {g('lang')}" if ok('lang') else '',
             f"на иждивении {g('izh')}" if ok('izh') else '', f'занятие отца: {otec}' if otec else '', ucheba, zhiv]
    return '; '.join(x for x in parts if x)

M = dict(x.split('=', 1) for x in a.shkola)
by = collections.OrderedDict()
for b in blocks:
    mid = M.get(b['name'])
    if mid: by.setdefault(mid, []).append(b)
if not by: sys.exit('ни одна школа из --shkola не найдена в листе')

for mid, bs in by.items():
    vf = P('data/villages', mid + '.json')
    if not os.path.exists(vf): sys.exit(f'нет страницы места {vf}')
    out, seen, uniq, sx = [], set(), 0, collections.Counter()
    for b in bs:
        C = cols(b)
        for r in b['rows']:
            raw = re.sub(r'\s+', ' ', r[C['name']]).strip()
            if not raw: continue
            fam, _, nm = raw.partition(' ')
            k = tuple(r[j] for j in range(W) if j not in (C['no'], C['list']))   # повтор = та же строка целиком (кроме № и листа)
            if k not in seen: seen.add(k); uniq += 1; sx[(r[C['sex']] if C['sex'] is not None else '').strip()] += 1
            out.append({'Год': '1927', 'Населённый пункт': b['as'], 'Место (id)': mid, 'Фамилия': fam, 'Имя': nm,
                        'Семья и прочее': text(r, C, b['name']), 'Как у автора': raw,
                        'Лист': (r[C['list']].strip() if C['list'] is not None else ''), 'Дело': b['delo'] or 'шифр не указан'})
    CSV = f'data/docs/sh1927/{mid}.csv'
    dela = {x['Дело'] for x in out}
    old = list(csv.DictReader(open(P(CSV), encoding='utf-8'))) if os.path.exists(P(CSV)) else []
    old = [r for r in old if not (r['Место (id)'] == mid and r['Дело'] in dela)]
    pre = 'SH27-' + re.sub(r'[^a-z0-9]', '', mid)[:10].upper() + '-'
    allr = old + out
    for i, r in enumerate(allr, 1): r['ID'] = f'{pre}{i:04d}'
    os.makedirs(os.path.dirname(P(CSV)), exist_ok=True)
    with open(P(CSV), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, HEAD); w.writeheader(); w.writerows(allr)

    v = json.load(open(vf, encoding='utf-8'))
    names = list(dict.fromkeys(b['name'] for b in bs))
    typ = next((b['meta'].get('тип школы', '') for b in bs if b['meta'].get('тип школы', '') not in ('', '?')), '')
    sch_ru = ', '.join(f'{n} школа' for n in names) + (f' ({typ})' if typ else '')
    asd = bs[0]['as'] or v['name']['ru']
    m_, f_ = sx.get('м', 0), sx.get('ж', 0)
    n = uniq
    doc = {
        'key': f'sh1927-{mid}', 'type': 'list', 'kind': 'list', 'sheet': '', 'local': True,
        'tab': {'ru': 'Ученики', 'be': 'Вучні', 'en': 'Pupils'}, 'tabShort': {'ru': 'уч.', 'be': 'вуч.', 'en': 'pup.'},
        'title': {'ru': 'Ведомость учащихся (школьная перепись 1927)', 'be': 'Ведамасць вучняў (школьны перапіс 1927)', 'en': 'List of pupils (1927 school census)'},
        'year': '1927',
        'filter': {'col': 'Место (id)', 'vals': [mid]},
        'cols': [{'ru': 'Фамилия', 'be': 'Прозвішча', 'en': 'Surname'}, {'ru': 'Имя', 'be': 'Імя', 'en': 'Name'},
                 {'ru': 'Школа, пол, возраст, семья, учёба', 'be': 'Школа, пол, узрост, сям’я, вучоба', 'en': 'School, sex, age, family, schooling'},
                 {'ru': 'Лист', 'be': 'Ліст', 'en': 'Page'}],
        'description': {
            'ru': f'Всесоюзная школьная перепись 15 декабря 1927 года, «Ведомости учащихся школ Соцвоса»: {sch_ru}, в документе — {asd}. Ученик (как в ведомости), пол, возраст на 15.12.1927, народность и родной язык, на чьём иждивении и чем занят отец, который год учится и с какого возраста, группа, язык обучения, где живёт и далеко ли до школы. {n} учеников (мальчиков {m_}, девочек {f_}). Индекс набран вручную; записи как в источнике.',
            'be': f'Усесаюзны школьны перапіс 15 снежня 1927 года, «Ведамасці вучняў школ Сацвыхавання»: {sch_ru} (у дакуменце — {asd}). Вучань (як у ведамасці), пол, узрост на 15.12.1927, народнасць і родная мова, на чыім утрыманні і чым заняты бацька, які год вучыцца і з якога ўзросту, група, мова навучання, дзе жыве і ці далёка да школы. {n} вучняў (хлопчыкаў {m_}, дзяўчынак {f_}). Індэкс набраны ўручную; запісы як у крыніцы.',
            'en': f'All-Union school census of 15 December 1927, “Lists of pupils of social-education schools”: {sch_ru} ({asd} in the document). Pupil (as in the list), sex, age on 15.12.1927, nationality and native language, who supports the pupil and the father’s occupation, year of schooling and age at entry, group, language of instruction, where the pupil lives and the distance to school. {n} pupils ({m_} boys, {f_} girls). The index was typed by hand; entries are as in the source.'},
        'pupils': n,
        'csv': {'zhiteli': CSV},
        'sources': [{'code': d, 'doc': f'Школьная перепись 1927: ' + ', '.join(f"{b['name']} школа" for b in bs if b['delo'] == d) + (' (повтор списка)' if any(b['povtor'] for b in bs if b['delo'] == d) else ''),
                     'years': '1927', 'leaves': ', '.join(dict.fromkeys(r['Лист'] for r in out if r['Дело'] == d and r['Лист'])),
                     'records': f"учеников {sum(1 for r in out if r['Дело'] == d)}", 'link': ''} for d in dict.fromkeys(r['Дело'] for r in out)],
        'downloads': [{'label': 'CSV', 'href': CSV}],
        'senders': [{k: x for k, x in {'name': a.sender, 'uid': a.uid, 'sex': a.sex, 'what': {'ru': 'школьная перепись 1927', 'be': 'школьны перапіс 1927', 'en': 'school census, 1927'}}.items() if x}],
    }
    v['docs'] = [d for d in v.get('docs', []) if d.get('key') != doc['key']] + [doc]
    open(vf, 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False, indent=1) + '\n')
    print(f"sh1927-{mid}: {len(out)} учеников, {n} уникальных")
