"""Новые места из OSM (лист «Новые места» таблицы правок, решение автора 01.12.2026) → data/spravochnik/mesta-ruchnye.json.
Запуск при выкладке: выгрузить лист коннектором Google Sheets (get_values «Новые места!A1:K») в JSON-файл и
  python3 tools/novye_mesta.py <файл.json>
Затем tools/added.py (он запустит mesta_ruchnye.py). Добавляет только новые адреса; название и точку берёт из листа,
уезд и прочее — потом, как у остальных мест."""
import json, os, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
MP = os.path.join(R, 'data/spravochnik/mesta-ruchnye.json')
M = json.load(open(MP, encoding='utf-8'))
rows = json.load(open(sys.argv[1], encoding='utf-8'))
rows = rows.get('values', rows) if isinstance(rows, dict) else rows
have = {p['id'] for p in M['places']}
V = {v['id'] for v in json.load(open(os.path.join(R, 'data/villages.json'), encoding='utf-8'))}
n = 0
for r in rows[1:]:
    r = (r + [''] * 11)[:11]
    osm, vid = r[1].replace('o:', '').strip(), r[2].replace('v:', '').strip()
    if (osm and not osm.isdigit()) or not vid or vid in have or vid in V: continue   # без OSM — место не из справочника (с обоснованием, колонка K)
    lat = float(r[6]) if r[6] else None; lng = float(r[7]) if r[7] else None
    be = r[4] or r[3]
    M['places'].append({'id': vid, 'name': {'ru': r[3] or be, 'be': be, 'en': r[5] or be}, 'lat': lat, 'lng': lng, 'parish': None,
                        'alt': ' '.join(dict.fromkeys(x for x in (r[3], r[4], r[5]) if x)), **({'osmId': osm} if osm else {'why': r[10]})})
    have.add(vid); n += 1
json.dump(M, open(MP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'novye-mesta: новых {n}')
