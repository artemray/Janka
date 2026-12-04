#!/usr/bin/env python3
"""Уезд каждого храма и места сайта → data/uezd-map.json (решение автора 29.11.2026: староста держит уезд).

Уезды — как в Российской империи XIX в. (губернии Минская, Виленская, Витебская, Гродненская, Могилёвская).
Откуда берётся уезд:
  храм  — data/spravochnik/prihod-uezd.json (вручную, по описаниям; главный источник);
          если там нет — большинство мест с известным уездом в 8 км вокруг;
  место — его «region» → колонка «Уезд» дел о переходе в православие → уезд/повет в заголовке его документа (если один) →
          уезд его прихода → уезд ближайшего храма в 12 км; вручную можно задать в prihod-uezd.json ключом «v:<место>».
Выход: {"u": {<id уезда>: {"ru","be","en"}}, "m": {"p:<храм>" | "v:<место>": <id уезда>}, "w", "mw" — волости, "pv": {"p:<храм>": "v:<его место>"}}.
Запускается из tools/added.py."""
import unicodedata, re, json, glob, math, re, collections, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding='utf-8'))
LAT = str.maketrans({'ł': 'l', 'ŭ': 'u', 'č': 'c', 'š': 's', 'ž': 'z', 'ś': 's', 'ć': 'c', 'ń': 'n', 'ź': 'z'})

places = J('data/places.json')
vlist = {v['id']: v for v in J('data/villages.json')}
manual = J('data/spravochnik/prihod-uezd.json') if os.path.exists(os.path.join(ROOT, 'data/spravochnik/prihod-uezd.json')) else {}
manual = {k: v for k, v in manual.items() if not k.startswith('_')}

U, by_ru = {}, {}          # id → names; «Минский» → id
# справочник уездов (все уезды губерний нынешней Беларуси, 1905–1910) — названия и id отсюда
SP = J('data/spravochnik/uezdy.json') if os.path.exists(os.path.join(ROOT, 'data/spravochnik/uezdy.json')) else {}
for k, v in SP.items():
    if k.startswith('_'): continue
    U[k] = {'ru': v['ru'], 'be': v['be'], 'en': v['en'], 'gub': v.get('gub', {})}
    for w in {v['ru'].split()[0], v['ru'].split()[0].replace('ё', 'е')}: by_ru[w] = k
def add_u(names):
    w0 = names['ru'].split()[0]
    if w0 in by_ru: return by_ru[w0]
    uid = re.sub('[^a-z]', '', unicodedata.normalize('NFKD', names['en'].split()[0].lower().translate(LAT)).encode('ascii', 'ignore').decode())
    U.setdefault(uid, {'ru': names['ru'].split(',')[0], 'be': names['be'].split(',')[0], 'en': names['en'].split(',')[0]})
    by_ru[names['ru'].split()[0]] = uid
    return uid

V = {}
for f in sorted(glob.glob(os.path.join(ROOT, 'data/villages/*.json'))):
    V[os.path.basename(f)[:-5]] = json.load(open(f, encoding='utf-8'))
def uez_part(r):
    """из «Красно-Будская волость, Гомельский уезд, …» — только часть с уездом (в be/en — та же по счёту)"""
    parts = {k: [x.strip() for x in str(r.get(k, '')).split(',')] for k in ('ru', 'be', 'en')}
    i = next((j for j, x in enumerate(parts['ru']) if 'уезд' in x), 0)
    return {k: (v[i] if i < len(v) else v[0]) for k, v in parts.items()}
for d in V.values():
    if isinstance(d.get('region'), dict) and 'уезд' in d['region'].get('ru', ''):
        d['region'] = uez_part(d['region'])
        add_u(d['region'])
for k, (ru, be, en) in {} if SP else {'Минский': ('Минский уезд', 'Мінскі павет', 'Minski district'), 'Игуменский': ('Игуменский уезд', 'Ігуменскі павет', 'Ihumienski district'),
                        'Ошмянский': ('Ошмянский уезд', 'Ашмянскі павет', 'Ašmianski district'), 'Бобруйский': ('Бобруйский уезд', 'Бабруйскі павет', 'Babrujski district'),
                        'Мозырский': ('Мозырский уезд', 'Мазырскі павет', 'Mazyrski district')}.items():
    if k not in by_ru: add_u({'ru': ru, 'be': be, 'en': en})
for k, v in list(manual.items()):                       # вручную можно писать и «Минский», и id
    if v in by_ru: manual[k] = by_ru[v]

def dist(a, b):
    return math.hypot((a['lat'] - b['lat']) * 111, (a['lng'] - b['lng']) * 111 * math.cos(math.radians(a['lat'])))

# дела о переходе в православие: колонка «Уезд» у каждого места
import csv
conv = collections.defaultdict(collections.Counter)
for f in glob.glob(os.path.join(ROOT, 'data/docs/per/*.csv')):
    for r in csv.DictReader(open(f, encoding='utf-8')):
        w = (r.get('Уезд') or '').split()
        if w and w[0] in by_ru and r.get('Место (id)'): conv[r['Место (id)']][by_ru[w[0]]] += 1

M, src = {}, collections.Counter()
# места: собственные сведения
for vid, d in V.items():
    if 'v:' + vid in manual: M['v:' + vid] = manual['v:' + vid]; src['вручную'] += 1; continue
    r = d.get('region')
    if isinstance(r, dict) and 'уезд' in r.get('ru', ''): M['v:' + vid] = by_ru[r['ru'].split()[0]]; src['region'] += 1; continue
    if vid in conv: M['v:' + vid] = conv[vid].most_common(1)[0][0]; src['дело о переходе'] += 1; continue
    hits = set()
    for x in d.get('docs', []):
        t = json.dumps([x.get('subtitle'), x.get('title')], ensure_ascii=False)
        hits |= {m.group(1) for m in re.finditer(r'([А-ЯЁ][а-яё]+)\s+(?:повет|уезд)', t) if m.group(1) in by_ru}
    if len(hits) == 1: M['v:' + vid] = by_ru[hits.pop()]; src['документ'] += 1
# храмы: вручную, иначе по соседним местам
for p in places:
    k = 'p:' + p['id']
    if k in manual: M[k] = manual[k]; src['храм вручную'] += 1; continue
    near = collections.Counter(M['v:' + vid] for vid, v in vlist.items() if 'v:' + vid in M and v.get('lat') and dist(p, v) <= 8)
    if near: M[k] = near.most_common(1)[0][0]; src['храм по соседям'] += 1; print('  храм по соседям:', p['id'], dict(near), file=sys.stderr)
    else: print('  храм без уезда:', p['id'], file=sys.stderr)
# места без сведений: приход, затем ближайший храм
for vid, d in V.items():
    k = 'v:' + vid
    if k in M: continue
    par = d.get('parish') or vlist.get(vid, {}).get('parish')
    if par and 'p:' + par in M: M[k] = M['p:' + par]; src['по приходу'] += 1; continue
    v = vlist.get(vid)
    if v and v.get('lat'):
        best = min(((dist(p, v), p) for p in places if 'p:' + p['id'] in M), key=lambda x: x[0], default=None)
        if best and best[0] <= 12: M[k] = M['p:' + best[1]['id']]; src['по ближайшему храму'] += 1; continue
    print('  место без уезда:', vid, file=sys.stderr)

used = set(M.values())
out = {'u': {k: v for k, v in sorted(U.items()) if k in used or k in SP}, 'm': dict(sorted(M.items()))}
# волости (державца держит волость): справочник data/spravochnik/volosti.json → w (названия), mw (место → волость)
vp = os.path.join(ROOT, 'data/spravochnik/volosti.json')
if os.path.exists(vp):
    W = {k: v for k, v in json.load(open(vp, encoding='utf-8')).items() if not k.startswith('_')}
    out['w'] = {k: {'ru': v['ru'], 'be': v['be'], 'en': v['en'], 'uezd': v.get('uezd', '')} for k, v in sorted(W.items())}
    out['mw'] = {t: k for k, v in sorted(W.items()) for t in v.get('places', [])}
    # место без уезда, но с волостью 1909 г. — уезд по волости (04.12.2026: места Ракова из списков избирателей без точки)
    for t, k in out['mw'].items():
        if t not in out['m'] and W[k].get('uezd') in U: out['m'][t] = W[k]['uezd']
    out['m'] = dict(sorted(out['m'].items())); out['u'] = {k: v for k, v in sorted(U.items()) if k in set(out['m'].values()) or k in SP}
# храм → место, где он стоит (ближайшее место сайта не дальше 1,5 км; то же id — сразу): храм входит в волость своей деревни
# (решение 01.12.2026 — иначе державца не видит правок метрик храма в своей волости). Сервер: volostOf('p:…') → volostOf(pv).
PV = {}
for p in places:
    if p['id'] in vlist and vlist[p['id']].get('page') is not False: PV['p:' + p['id']] = 'v:' + p['id']; continue
    if p.get('lat') is None: continue
    best = min(((dist(p, v), v['id']) for v in vlist.values() if v.get('lat') is not None and v.get('page') is not False), default=None)
    if best and best[0] <= 1.5: PV['p:' + p['id']] = 'v:' + best[1]
out['pv'] = dict(sorted(PV.items()))
json.dump(out, open(os.path.join(ROOT, 'data/uezd-map.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
cnt = collections.Counter(M.values())
print('uezd-map:', len(M), 'из', len(places) + len(V), '·', dict(src), '·', ', '.join(f"{U[k]['ru']} {n}" for k, n in cnt.most_common()))
