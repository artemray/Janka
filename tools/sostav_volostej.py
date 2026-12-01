"""Состав волостей от державцев и старост (лист «Состав волостей» таблицы правок, решение автора 01.12.2026) → data/spravochnik/volosti.json.
Запуск при выкладке: выгрузить лист коннектором Google Sheets (get_values «Состав волостей!A1:H») в JSON-файл и
  python3 tools/sostav_volostej.py <файл.json>
затем tools/added.py (uezdy.py пересоберёт data/uezd-map.json). В силе последнее действие по паре (волость, место); «перенесена» — как «добавлена»;
место переносится: из всех других волостей оно убирается. Адреса o:<OSM>, уже ставшие v:, — по листу «Новые места» (mesta-ruchnye.json, osmId)."""
import json, os, re, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
P = os.path.join(R, 'data/spravochnik/volosti.json')
rows = json.load(open(sys.argv[1], encoding='utf-8')); rows = rows.get('values', rows) if isinstance(rows, dict) else rows
M = json.load(open(os.path.join(R, 'data/spravochnik/mesta-ruchnye.json'), encoding='utf-8'))
o2v = {p['osmId']: p['id'] for p in M['places'] if p.get('osmId')}
def tv(t):
    m = re.match(r'^o:(\d+)$', t); return 'v:' + o2v[m.group(1)] if m and m.group(1) in o2v else t
last = {}
for i, r in enumerate(rows[1:]):
    r = (r + [''] * 8)[:8]; w = r[1].replace('w:', '').strip(); t = tv(r[3].strip())
    if w and t: last[(w, t)] = (i, r[2].strip())
txt = open(P, encoding='utf-8').read()
lines = txt.split('\n'); idx = {}
for n, l in enumerate(lines):
    m = re.match(r'^ "([a-z0-9-]+)": (\{.*\}),?$', l)
    if m: idx[m.group(1)] = (n, json.loads(m.group(2)), l.endswith(','))
ch = 0
for (w, t), (_, op) in sorted(last.items(), key=lambda kv: kv[1][0]):
    if w not in idx: continue
    if op in ('добавлена', 'перенесена'):   # перенос между волостями — тоже «добавлена» в новую (01.12.2026: раньше терялся)
        for k, (n, d, c) in idx.items():
            if k != w and t in d['places']: d['places'].remove(t); ch += 1
        if t not in idx[w][1]['places']: idx[w][1]['places'].append(t); ch += 1
    elif op == 'убрана' and t in idx[w][1]['places']: idx[w][1]['places'].remove(t); ch += 1
for k, (n, d, c) in idx.items(): lines[n] = f' "{k}": ' + json.dumps(d, ensure_ascii=False) + (',' if c else '')
open(P, 'w', encoding='utf-8').write('\n'.join(lines))
print(f'sostav-volostej: изменений {ch}')
