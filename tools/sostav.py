"""Состав приходов: data/spravochnik/sostav-prihodov.json → поле `sostav` в data/parishes/<id>.json
и `parish` у мест сайта (villages.json и data/villages/<id>.json), если приход у места ещё не задан.
Запускать после пересборки мест (после build_fakty.py) и перед tools/added.py."""
import json, math, os
R = os.path.join(os.path.dirname(__file__), '..') + '/'
S = json.load(open(R + 'data/spravochnik/sostav-prihodov.json', encoding='utf-8'))
PL = {p['id']: p for p in json.load(open(R + 'data/places.json', encoding='utf-8'))}
VL = json.load(open(R + 'data/villages.json', encoding='utf-8'))
km = lambda a, b, c, d: math.hypot((a - c) * 111, (b - d) * 111 * math.cos(math.radians(a)))
for pid, c in S.items():
    p = PL[pid]
    for x in c['places']:
        if x.get('lat') is not None: x['km'] = round(km(x['lat'], x['lng'], p['lat'], p['lng']), 1)
        sid = x.get('site')
        if not sid or x.get('noParish'): continue   # noParish — место уже чужого прихода или сопоставление под вопросом
        for v in VL:
            if v['id'] == sid and not v.get('parish'): v['parish'] = pid
        f = R + f'data/villages/{sid}.json'
        if os.path.exists(f):
            j = json.load(open(f, encoding='utf-8'))
            if not j.get('parish'):
                j['parish'] = pid; json.dump(j, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    f = R + f'data/parishes/{pid}.json'
    j = json.load(open(f, encoding='utf-8')); j['sostav'] = c
    json.dump(j, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(pid, len(c['places']), 'мест;', sum(1 for x in c['places'] if x.get('site')), 'на сайте')
json.dump(VL, open(R + 'data/villages.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
