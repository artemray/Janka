#!/usr/bin/env python3
"""Рабочая сводка по годам (колонки 1795, 1811, 1816, 1834… — живой текст в клетках, дома «Дом N») → xlsx по шаблону РС
для tools/rs_import.py (04.12.2026, Стахи, Hanna Dubanevich). Один xlsx на год:

  python3 tools/svodka_rs.py ФАЙЛ.xlsx ГОД КОЛОНКА [--house-col A] [--out /tmp/svodka] [--limit 0]
      КОЛОНКА — буква колонки года в листе «Лист1»; дома берутся по строкам «Дом N» из --house-col (колонка
      года может своих «Дом N» не иметь — в сводке дома выровнены по строкам).

Разбор клетки (всё сказанное в клетке остаётся в колонке «Как написано» без изменений):
  возраст — число в конце («26», «4 года», «50 лет»); «1816-31» — возраст по прошлой ревизии (1816), дальше «Выбыл»
  (умер, рекрут, переведен…); «Сын Василь (Базыль)», «Франтишков сын Константы», «Антона Красовского дочь Марьяна» —
  вид родства = слова родства с владельцем, Имя = личное имя (+ «(Базыль)»); отчество — «Ивана сын» / «Матвея дочь»;
  фамилия — явная в клетке (в именительной форме: Лешковича → Лешкович), иначе фамилия дома (последняя явная в доме).
  Заголовки групп («Сыновья», «Дочери», «У них дети», «Яновы дочери:») в строки не попадают.
Ничего не переводим и не исправляем."""
import argparse, os, re, sys
import openpyxl

SUF = r'(?:ович|евич|овский|евский|ский|цкий|ко)'
INFL = r'(?:ей|ов[аыуо]?|ев[аыуо]?|а|у|ом|ем|ым|им|ая|ие|ых|ой|ою|ых)?'
SURN = re.compile(r'^([А-ЯЁ][а-яё]+' + SUF + r')' + INFL + r'$')
FEMFIX = [(r'ская$', 'ский'), (r'цкая$', 'цкий')]
EXTRA = ('Цюрлик', 'Новойчик')   # фамилии без типичного окончания (Стахи); «Цюрликова» → Цюрлик
NOT_SN = {'Янко', 'Погост', 'Сколько', 'Яцеков', 'Мартинов', 'Матвеев', 'Юрьев', 'Сымонов', 'Самуилов', 'Антонов', 'Степанов', 'Михайлов', 'Петров', 'Базыльев', 'Франтишков', 'Лукашов', 'Яновы', 'Янов', 'Янова'}
REL = r'(?:жена|жену|сыновья|сын|дочери|дочь|брат|сестра|мать|отец|вдова|вдовец|шурин|племянник|племянница|невестка|зять|тесть|теща|свекор|свекровь|внук|внучка|тетка|двоюродный брат|двоюродная сестра|подросток|работник|приемыш|приёмыш)'
HEAD = re.compile(r'^(?:сыновья|дочери|дочь|сын|дети|братья|сестры)(?:\s+\S+){0,2}[:]?$|^у (?:них|него|неё|нее)\s+(?:дети|сыновья|дочери)\W*$|^(?:\S+\s+)?(?:сыновья|дочери|дети)\W*$', re.I)
OUTW = re.compile(r'умер|рекрут|переведен|переведён|в бегах|бежал|пропущ|выбыл|в рекр|пересел|женился|вышла|выдана', re.I)
STATUS = re.compile(r'\b(холост|женат|вдова|вдовец|замужем|девица)\b(?:\s*\([^)]*\))?', re.I)


def base_surname(w):
    if w in NOT_SN: return None
    for e in EXTRA:
        if w == e or (w.startswith(e) and w[len(e):] in ('а', 'у', 'ом', 'ей', 'ов', 'ова', 'овой', 'ову')): return e
    m = SURN.match(w)
    if not m: return None
    b = m.group(1)
    for p, r in FEMFIX: b = re.sub(p, r, b)
    return b


def parse(text, house_sn):
    raw = re.sub(r'\s+', ' ', str(text)).strip()
    if not raw or HEAD.match(raw) or (not re.search(r'\d', raw) and re.search(r'(сыновья|дочери|дети)\W*$', raw, re.I)): return None
    if re.fullmatch(r'Дом\s*\d+', raw, re.I) or re.fullmatch(r'[Уу]\s+(?:них|него|неё|нее)\s+(?:дет\w+|сыновья|дочери)\W*', raw): return None
    t = re.sub(r'^\d+[йяе]?\s+(?=[А-ЯЁA-Z])', '', raw)           # «1й», «2я», «3»
    head, _, tail = t.partition(',')
    prev = now = ''
    m = re.search(r'\b1[78]\d\d\s*-\s*(\d{1,2})\b', head)         # «1816-31» — возраст в прошлую ревизию
    if m: prev = m.group(1); tail = (head[m.end():] + ',' + tail).strip(', ')
    if m: head = head[:m.start()]
    else:
        m = re.search(r'\s(\d{1,2})\??(?:\s*(?:лет|года|год|л\.))?\s*(?:\?+)?\s*$', head)
        if m: now = m.group(1); head = head[:m.start()]
    note_in_head = STATUS.search(head)
    status = ''
    if note_in_head: status = note_in_head.group(0).strip(); head = (head[:note_in_head.start()] + head[note_in_head.end():]).strip()
    # выбытие: слова из хвоста / «умер 1813» внутри головы
    out = ''
    mo = re.search(r'(умер\s*(?:в\s*)?\d{4}|умер)', head, re.I)
    if mo: out = mo.group(0); head = (head[:mo.start()] + head[mo.end():]).strip(' ,')
    tail_s = tail.strip(' ,.')
    if tail_s and OUTW.search(tail_s): out = (out + ' ' + tail_s).strip()
    elif tail_s: status = (status + ' ' + tail_s).strip()
    # фамилия: явная в голове
    toks = head.split()
    sn, keep = '', []
    for w in toks:
        w0 = w.strip('(),;:')
        b = base_surname(w0)
        if b and not sn: sn = b
        elif b: keep.append(w)
        else: keep.append(w)
    # родство: «<владелец> <родство>» или «<родство> <имя>»
    rel = ''
    s = ' '.join(keep)
    mr = re.search(r'((?:У\s+\S+\s+|У\s+них\s+|У\s+него\s+)?(?:[А-ЯЁ][а-яё]+(?:ов|ев|ин|ы|а|я)\s+){0,2}(?:\d[йяе]\s+|1й\s+|2й\s+|двоюродный\s+|двоюродная\s+|родной\s+|2й\s+|3й\s+)?' + REL + r')\b', s, re.I)
    if mr:
        rel = mr.group(1).strip(); s = (s[:mr.start()] + ' ' + s[mr.end():]).strip()
        rel = re.sub(r'^У\s+(?:них|него|неё|нее)\s+', '', rel, flags=re.I)
    # отчество: «Ивана сын» / «Матвея дочь» / «Марков сын»
    pat = ''
    mp = re.search(r'\(?([А-ЯЁ][а-яё]+(?:/[A-Za-z]+)?)\s+(сын|дочь)\)?', s)
    if mp and mp.group(0) not in rel: pat = mp.group(0).strip(); s = (s[:mp.start()] + ' ' + s[mp.end():]).strip()
    name = re.sub(r'\s+', ' ', s).strip(' ,;:')
    name = re.sub(r'^(?:из|У)\s+', '', name)
    if not name and rel: name = ''
    return {'raw': raw, 'sn': sn or house_sn, 'sn_explicit': bool(sn), 'name': name, 'patr': pat, 'rel': ' '.join(x for x in (rel, status) if x).strip(),
            'prev': prev, 'now': now, 'out': out}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('xlsx'); ap.add_argument('year', type=int); ap.add_argument('col')
    ap.add_argument('--house-col', default='A'); ap.add_argument('--out', default='/tmp/svodka'); ap.add_argument('--sheet', default='Лист1')
    ap.add_argument('--sn-cols', default='', help='колонки с теми же домами: фамилия дома берётся по ним, если в клетке года её нет'); ap.add_argument('--place', default='Стахи'); ap.add_argument('--delo', default='')
    a = ap.parse_args()
    ws = openpyxl.load_workbook(a.xlsx, data_only=True)[a.sheet]
    ci = lambda L: openpyxl.utils.column_index_from_string(L) - 1
    g = [list(r) for r in ws.iter_rows(values_only=True)]
    mark = {}
    for i, r in enumerate(g):
        v = r[ci(a.house_col)] if ci(a.house_col) < len(r) else None
        m = re.fullmatch(r'\s*Дом\s*(\d+)\s*', str(v or ''), re.I)
        if m: mark[i] = m.group(1)
    import collections
    HS = collections.defaultdict(collections.Counter)      # дом → явные фамилии в соседних колонках
    for L in [x for x in a.sn_cols.split(',') if x]:
        h2 = ''
        for i, r in enumerate(g[1:], 1):
            if i in mark: h2 = mark[i]
            v = r[ci(L)] if ci(L) < len(r) else None
            for w in re.findall(r'[А-ЯЁ][а-яё]+', str(v or '')):
                b = base_surname(w)
                if b and h2: HS[h2][b] += 1
    rows, house, hsn, first = [], '', '', True
    for i, r in enumerate(g[1:], 1):
        if i in mark: house, hsn, first = mark[i], '', True
        v = r[ci(a.col)] if ci(a.col) < len(r) else None
        if not v: continue
        p = parse(v, hsn or (HS[house].most_common(1)[0][0] if HS.get(house) else ''))
        if not p: continue
        if p['sn_explicit'] and not hsn: hsn = p['sn']
        if not p['rel'] and first and p['name']: p['rel'] = 'глава двора'
        first = False
        if not p['name']: p['name'] = p['patr'].split()[0] if p['patr'] else ''
        rows.append([a.year, house, p['sn'], (p['name'] + (' ' + p['patr'] if p['patr'] else '')).strip(), p['rel'], p['prev'], p['now'], p['out'], p['raw']])
    os.makedirs(a.out, exist_ok=True)
    wb = openpyxl.Workbook(); w = wb.active; w.title = 'РС'
    w.append(['Год ревизии', 'Двор', 'Фамилия', 'Имя', 'Вид родства', 'Лета последней ревизии', 'Лета в ' + str(a.year), 'Когда выбыл', 'Как написано'])
    for r in rows: w.append([str(x) for x in r])
    p = os.path.join(a.out, f'svodka-{a.year}.xlsx'); wb.save(p)
    noname = sum(1 for r in rows if not r[3]); nosn = sum(1 for r in rows if not r[2])
    print(f'{a.year}: {len(rows)} строк → {p}; без имени {noname}, без фамилии {nosn}, домов {len({r[1] for r in rows})}, с возрастом ныне {sum(1 for r in rows if r[6])}, выбывших {sum(1 for r in rows if r[7])}')


if __name__ == '__main__':
    main()
