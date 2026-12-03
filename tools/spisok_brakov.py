#!/usr/bin/env python3
"""Шаблон «Списки бракосочетавшихся (рапорты настоятелей)» (03.12.2026): один xlsx — по листу на костёл; колонки
«Брак (дата, место) · Жених · Невеста» с блоками «Вероисп., Год крещения, Костел крещения» у каждого супруга.
Каждый лист — свой храм (новый храм заводится здесь же по конфигу CHURCHES), в каждый храм — новый источник.

  python3 tools/spisok_brakov.py ФАЙЛ.xlsx tools/spisok_brakov/<ключ>.json [--dry]

Записи — как в файле (пробелы по краям срезаются). «Откуда» в источнике нет: «Жених откуда» / «Невеста откуда» =
«крещён в таком-то костёле» (решение автора 04.12.2026; название склоняется, если это прилагательное, иначе «крещён(а): …»).
Остальное — новыми колонками (вероисп., год крещения, костёл крещения, дата рождения, родители, место брака).
«Примечания» не публикуются. Ручной индекс — «Проверено = да», с --ai — пусто."""
import argparse, csv, datetime, json, os, re, sys
import openpyxl

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(R, *a)
S = lambda v: '' if v is None else (v.strftime('%d.%m.%Y') if hasattr(v, 'strftime') else re.sub(r'\.0$', '', re.sub(r'\s+', ' ', str(v)).strip()))


def decl(val, fem):
    """«крещён в таком-то костёле»"""
    v = S(val)
    if not v: return ''
    word = 'крещена' if fem else 'крещён'
    main, tail = (re.split(r'\s*\(', v, maxsplit=1) + [''])[:2]
    tail = f' ({tail}' if tail else ''
    low = main.lower()
    if 'церковь' in low:   # «православная церковь»
        m = re.sub(r'ая\b', 'ой', main); m = re.sub(r'церковь\b', 'церкви', m, flags=re.I)
        return f'{word} в {m}{tail}'
    ws = main.split()
    if ws and all(re.search(r'(ский|цкий|ный|ой|ий|ый)$', w, re.I) and w[0].isupper() or re.search(r'(ный|ой)$', w) for w in ws):
        ws = [re.sub(r'(ий|ый)$', 'ом', w) if not w.endswith('ой') else w[:-2] + 'ом' for w in ws]
        return f'{word} в {" ".join(ws)} костёле{tail}'
    return f'{word}: {v}'


def iso(d):
    d = S(d)
    m = re.match(r'^(\d{1,2})\.(\d{1,2})\.(\d{4})$', d)
    if m: return f'{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}'
    return d


def read_sheet(ws):
    g = [list(r) for r in ws.iter_rows(values_only=True)]
    top, H = g[0], [S(x) for x in g[1]]
    cj = next(i for i, x in enumerate(top) if S(x) == 'Жених'); cn = next(i for i, x in enumerate(top) if S(x) == 'Невеста')
    ci = lambda lo, hi, name: next((i for i in range(lo, hi) if H[i] == name), None)
    cols = {'date': ci(0, cj, 'Дата брака'), 'place': ci(0, cj, 'Место брака'), 'leaf': ci(cn, len(H), 'Лист'), 'note': ci(cn, len(H), 'Примечания')}
    out = []
    for r in g[2:]:
        r = r + [None] * (len(H) - len(r))
        if not S(r[cols['date']]): continue
        row = {'Дата': iso(r[cols['date']]), 'Место брака': S(r[cols['place']]), 'Лист': S(r[cols['leaf']])}
        row['Год'] = (re.search(r'(\d{4})', row['Дата']) or [None, ''])[1]
        for who, lo, hi, fem in (('Жених', cj, cn, False), ('Невеста', cn, len(H), True)):
            f = {k: S(r[ci(lo, hi, k)]) if ci(lo, hi, k) is not None else '' for k in
                 ('Фамилия', 'Имя', 'Отчество', 'Родители', 'Вероисп.', 'Дата рождения', 'Год крещения', 'Костел крещения')}
            row[who] = ' '.join(x for x in (f['Фамилия'], f['Имя'], f['Отчество']) if x)
            row[who + ': дата рождения'] = f['Дата рождения']; row[who + ': родители'] = f['Родители']; row[who + ': вероисп.'] = f['Вероисп.']
            row[who + ': год крещения'] = f['Год крещения']; row[who + ': костёл крещения'] = f['Костел крещения']
            row[who + ' откуда'] = decl(f['Костел крещения'], fem)
        out.append(row)
    return out


HEAD = ['ID', 'Лист', 'Дата', 'Год', 'Жених', 'Жених: дата рождения', 'Жених: вероисп.', 'Жених: год крещения', 'Жених: костёл крещения', 'Жених: родители',
        'Невеста', 'Невеста: дата рождения', 'Невеста: вероисп.', 'Невеста: год крещения', 'Невеста: костёл крещения', 'Невеста: родители',
        'Жених откуда', 'Невеста откуда', 'Место брака', 'Проверено']


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('xlsx'); ap.add_argument('cfg'); ap.add_argument('--ai', action='store_true'); ap.add_argument('--dry', action='store_true')
    a = ap.parse_args(); C = json.load(open(a.cfg, encoding='utf-8'))
    wb = openpyxl.load_workbook(a.xlsx, data_only=True)
    PL = json.load(open(P('data/places.json'), encoding='utf-8')); UZ = json.load(open(P('data/spravochnik/prihod-uezd.json'), encoding='utf-8'))
    res = []
    for ch in C['churches']:
        rows = read_sheet(wb[ch['sheet']]); n = len(rows)
        head = [h for h in HEAD if h in ('ID', 'Лист', 'Дата', 'Год', 'Жених', 'Невеста', 'Жених откуда', 'Невеста откуда', 'Проверено') or any(r.get(h) for r in rows)]
        yrs = sorted({r['Год'] for r in rows if r['Год']}); yr = yrs[0] if len(yrs) == 1 else f'{yrs[0]}–{yrs[-1]}'
        for i, r in enumerate(rows, 1):
            r['ID'] = f"{ch['code']}-B-{i:04d}"; r['Проверено'] = '' if a.ai else 'да'
        res.append((ch['id'], n, yr, len({tuple(sorted(r.items())) for r in rows})))
        if a.dry: continue
        d = P('data/parishes', ch['id']); os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, 'braki.csv'), 'w', encoding='utf-8', newline='') as f:
            w = csv.writer(f); w.writerow(head); [w.writerow([r.get(h, '') for h in head]) for r in rows]
        # xlsx и «для ИИ»
        os.makedirs(P('downloads'), exist_ok=True)
        x = openpyxl.Workbook(); ws = x.active; ws.title = 'Браки'; ws.append(head)
        for r in rows: ws.append([r.get(h, '') for h in head])
        x.save(P('downloads', f"{ch['id']}-{yr.replace('–', '-')}.xlsx"))
        with open(P('downloads', f"{ch['id']}-{yr.replace('–', '-')}-dlya-ii.txt"), 'w', encoding='utf-8') as f:
            f.write(f"# {ch['name']['ru']} — {ch['church']['ru']}\n\n{ch['description']['ru']}\n\nИсточник: {C['delo']}.\n\n"
                    "Колонки: «Жених откуда» / «Невеста откуда» — где крещён(а) (в источнике места жительства нет); «Место брака» — костёл, где заключён брак; "
                    "остальное — как в документе.\n\n## Браки\n")
            w = csv.writer(f, lineterminator='\n'); w.writerow(head); [w.writerow([r.get(h, '') for h in head]) for r in rows]
        # JSON прихода
        pj = {'id': ch['id'], 'name': ch['name'], 'church': ch['church'], 'rite': 'latin', 'panorama': f"img/{ch['id']}-panorama.webp",
              'description': ch['description'], 'chartNote': ch['chartNote'], 'records': {'braki': f"data/parishes/{ch['id']}/braki.csv"},
              'downloads': [{'label': 'Для ИИ (TXT)', 'href': f"downloads/{ch['id']}-{yr.replace('–', '-')}-dlya-ii.txt", 'primary': True},
                            {'label': 'Excel', 'href': f"downloads/{ch['id']}-{yr.replace('–', '-')}.xlsx"},
                            {'label': 'CSV: браки', 'href': f"data/parishes/{ch['id']}/braki.csv"}],
              'finds': [], 'sources': [{'code': C['delo'], 'years': yr, 'records': f'браки {n}', 'link': ''}], 'alt': ch['alt'],
              'senders': [{'name': C['sender'], 'sex': C['sex'], 'sec': 'records',
                           'what': {'ru': f'списки браков {yr}', 'be': f'спісы шлюбаў {yr}', 'en': f'lists of marriages, {yr}'}, 'uid': C['uid']}]}
        json.dump(pj, open(P('data/parishes', ch['id'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); open(P('data/parishes', ch['id'] + '.json'), 'a').write('\n')
        ent = {'id': ch['id'], 'name': ch['name'], 'church': ch['church'], 'rite': 'latin', 'lat': ch['lat'], 'lng': ch['lng'], 'coverage': 1, 'years': yr,
               'stats': {'m': n}, 'icon': f"img/{ch['id']}-icon.webp", 'page': True, 'alt': ch['alt'], 'selective': True}
        PL = [x for x in PL if x['id'] != ch['id']] + [ent]; UZ['p:' + ch['id']] = ch['uezd']
    if not a.dry:
        json.dump(PL, open(P('data/places.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        json.dump(UZ, open(P('data/spravochnik/prihod-uezd.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps([{'id': i, 'rows': n, 'years': y, 'uniq': u} for i, n, y, u in res], ensure_ascii=False))


if __name__ == '__main__':
    main()
