#!/usr/bin/env python3
"""Точки карты (data/spravochnik/osm-mesta.tsv) → волости 1909 г. — часть в рабочей папке.

Списки населённых мест 1909 г. собираются и сопоставляются с точками в браузере (tools/volosti1909-brauzer.js);
сюда переносится только результат ENC → work/volosti1909/enc-<губ>.txt (в репозиторий work/ не попадает).

  python3 tools/volosti1909.py <губ> UEZD1,UEZD2,…   (id уездов губернии из volosti.json, напр. minski,borysouski,…)

Шаги: разбор ENC (номер строки osm-mesta.tsv → узел), снятие «по соседям» у границы губернии (рядом места сайта из
волостей других губерний), снятие волостей, совпавших где-то далеко (их земля сейчас вне Беларуси: ≤5 точек и > 90 км
от центра уезда), запись data/spravochnik/volosti-1909-osm.json (s — по списку, n — по соседям; другие губернии в
файле сохраняются), места сайта без волости — в волость их точки (volosti.json places; по соседям — ещё и provierit).
Места, уже стоящие в волости, не трогаются: расхождения выводятся автору (work/volosti1909/rashozhdenija-<губ>.txt).
После — python3 tools/uezdy.py.
"""
import csv, json, math, os, re, sys, collections, statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
TSV = P('data/spravochnik/osm-mesta.tsv')
OUT = P('data/spravochnik/volosti-1909-osm.json')

BE2RU = str.maketrans({'і': 'и', 'ў': 'в', 'э': 'е', 'ё': 'е', "'": '', '’': '', 'ʼ': ''})
DROP = re.compile(r'(^|\s)(большие|большая|большой|большое|малые|малая|малый|малое|малыя|вялікія|вялікая|вялікі|вялікае|'
                  r'малы|малае|старые|старая|старый|старое|новые|новая|новый|новое|старыя|стары|новыя|новы|новае|'
                  r'великие|великое|великий|великая|\d+|i|ii|iii|iv|и|ии|иии|первые|вторые)(?=\s|$)')


def skel(s):
    """Ключ названия (как в браузере): бел./рус. буквы, аканье, мягкие знаки, удвоения."""
    s = re.sub(r'\(.*?\)', ' ', s.lower()).translate(BE2RU)
    s = re.sub(r'\s+', ' ', re.sub(r'[^а-я0-9a-z ]', ' ', s)).strip()
    t = s.replace('ь', '').replace('ъ', '').replace('й', 'и')
    t = re.sub(r'[ао]', 'а', t); t = re.sub(r'[еяиы]', 'е', t); t = re.sub(r'(.)\1+', r'\1', t)
    return t.replace('дз', 'д').replace('ц', 'т').replace('ч', 'т')


def keys(name):
    srt = lambda s: ' '.join(sorted(skel(s).split()))
    n = name.lower().translate(BE2RU).replace('-', ' ')
    np_ = re.sub(r'\(.*?\)', ' ', n)
    out = {srt(np_)}
    m, prev = np_, None
    while m != prev:
        prev, m = m, DROP.sub(' ', m)
    if m.strip() and m.strip() != np_.strip():
        out.add('~' + srt(m))
    par = re.search(r'\((.*?)\)', name)
    if par:
        out.add(srt(par.group(1)))
    return {k for k in out if k.strip('~ ')}


def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    return 6371 * math.hypot((lo2 - lo1) * math.cos((la1 + la2) / 2), la2 - la1)


def load_osm():
    rows = []
    with open(TSV, encoding='utf-8') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            ks = set()
            for c in ('name', 'name:ru', 'name:be', 'name:be-tarask', 'old_name', 'old_name:ru', 'old_name:be', 'alt_name', 'alt_name:ru', 'alt_name:be'):
                for v in (r.get(c) or '').split(';'):
                    if v.strip():
                        ks |= keys(v.strip())
            rows.append({'id': r['osm_id'], 'lat': float(r['lat']), 'lng': float(r['lon']), 'place': r['place'], 'keys': ks})
    return rows


def main(gub, MG):
    wd = P('work/volosti1909')
    lines = open(TSV, encoding='utf-8').read().split('\n')
    R = {}
    for line in open(os.path.join(wd, f'enc-{gub}.txt'), encoding='utf-8').read().strip().split('\n'):
        v, rest = line.split(':', 1)
        for kind, part in zip('sn', rest.split('|')):
            p = 0
            for d in filter(None, part.split(',')):
                p += int(d, 36); R[lines[p].split('\t')[0]] = [v, kind]
    print('из браузера:', len(R), dict(collections.Counter(k for v, k in R.values())))
    W = json.loads(open(P('data/spravochnik/volosti.json'), encoding='utf-8').read())
    U = json.load(open(P('data/uezd-map.json'), encoding='utf-8'))
    osm = {o['id']: o for o in load_osm()}
    co = {}
    for x in json.load(open(P('data/villages.json'), encoding='utf-8')): co['v:' + x['id']] = (x.get('lat'), x.get('lng'), x['name']['ru'])
    for x in json.load(open(P('data/places.json'), encoding='utf-8')): co['p:' + x['id']] = (x.get('lat'), x.get('lng'), x['name']['ru'])
    # у границы губернии: «по соседям» снимается, если рядом места сайта из волостей других губерний
    anch = [(osm[i]['lat'], osm[i]['lng'], v) for i, (v, k) in R.items() if k == 's']
    anch += [(co[t][0], co[t][1], w) for t, w in U['mw'].items() if W[w]['uezd'] not in MG and t in co and co[t][0] is not None]
    G = collections.defaultdict(list)
    for a in anch: G[(int(a[0] * 20), int(a[1] * 12))].append(a)
    for i, (v, k) in list(R.items()):
        if k != 'n': continue
        o = osm[i]; near = []
        for a in (-1, 0, 1):
            for b in (-1, 0, 1): near += G.get((int(o['lat'] * 20) + a, int(o['lng'] * 12) + b), [])
        near = sorted((km((o['lat'], o['lng']), (x[0], x[1])), x[2]) for x in near)[:6]
        if near and (W[near[0][1]]['uezd'] not in MG or 2 * sum(W[w]['uezd'] not in MG for d, w in near) >= len(near)): del R[i]
    # волости, совпавшие далеко от своего уезда
    by = collections.defaultdict(list)
    for i, (v, k) in R.items():
        if k == 's': by[v].append(osm[i])
    cen = {v: (st.median(o['lat'] for o in a), st.median(o['lng'] for o in a)) for v, a in by.items()}
    uz = collections.defaultdict(list)
    for v, c in cen.items(): uz[W[v]['uezd']].append(c)
    ucen = {u: (st.median(c[0] for c in a), st.median(c[1] for c in a)) for u, a in uz.items()}
    bad = {v for v, a in by.items() if len(a) <= 5 and km(cen[v], ucen[W[v]['uezd']]) > 90}
    R = {i: x for i, x in R.items() if x[0] not in bad}
    print('сняты волости вне Беларуси:', sorted(bad), '· осталось', len(R), dict(collections.Counter(k for v, k in R.values())))
    # справочник
    old = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {'s': {}, 'n': {}}
    mine = {w for w, x in W.items() if w != '_' and x['uezd'] in MG}
    res = {'s': {w: a for w, a in old['s'].items() if w not in mine}, 'n': {w: a for w, a in old['n'].items() if w not in mine}}
    # точка на границе губерний уже стоит в волости другой губернии: «по списку» там — наше снимаем; у нас «по списку», там «по соседям» — снимаем там
    other = {i: (w, k) for k in 'sn' for w, a in res[k].items() for i in a}
    clash = collections.Counter()
    for i, (v, k) in list(R.items()):
        o = other.get(int(i))
        if not o: continue
        if o[1] == 's' or k == 'n': del R[i]; clash['оставлено за другой губернией'] += 1
        else: res['n'][o[0]].remove(int(i)); clash['снято у другой губернии'] += 1
    if clash: print('граница губерний:', dict(clash))
    for i, (v, k) in R.items(): res[k].setdefault(v, []).append(int(i))
    gotovo = sorted(set(re.findall(r'[А-ЯЁ][а-яё]+ая', old.get('_', '').split('Готово:')[-1])) | {gub}) if 'Готово:' in old.get('_', '') else [gub]
    out = {'_': 'Точки карты (узлы OSM из osm-mesta.tsv) → волость 1909 г. (id из volosti.json). s — название есть в списке населённых мест '
                'волости 1909 г.; n — в списке не найдено, волость по соседним точкам (проверить). Правки державцев (лист «Состав волостей») — поверх. '
                'Собрано tools/volosti1909.py. Готово: ' + ', '.join(gotovo) + '.',
           's': {w: sorted(a) for w, a in sorted(res['s'].items())}, 'n': {w: sorted(a) for w, a in sorted(res['n'].items())}}
    open(OUT, 'w', encoding='utf-8').write(json.dumps(out, ensure_ascii=False, separators=(',', ':')).replace('],"', '],\n"') + '\n')
    # места сайта
    Gs = collections.defaultdict(list)
    for o in osm.values(): Gs[(int(o['lat'] * 50), int(o['lng'] * 30))].append(o)
    stat = collections.Counter(); diff = []
    PRF = P('data/spravochnik/volosti-proverit.json')   # раздел «Проверить волости 1909 г.» в «Управлении»
    PR = json.load(open(PRF, encoding='utf-8')) if os.path.exists(PRF) else {'_': '', 't': {}}
    for t, (la, lo, n) in co.items():
        if la is None: continue
        ks = keys(n); best, bd = None, 9
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for o in Gs.get((int(la * 50) + a, int(lo * 30) + b), []):
                    if o['id'] not in R: continue
                    d = km((la, lo), (o['lat'], o['lng']))
                    same = bool({k.lstrip('~') for k in ks} & {j.lstrip('~') for j in o['keys']})
                    if d < (1.5 if same else 0.4) and d < bd: best, bd = o, d
        if not best: continue
        v, k = R[best['id']]
        if t in U['mw']:
            if U['mw'][t] != v and W[U['mw'][t]]['uezd'] in MG: diff.append(f"{n} | {W[U['mw'][t]]['ru']} → {W[v]['ru']}{' (по соседям)' if k == 'n' else ''}")
            continue
        if U['m'].get(t) and U['m'][t] not in MG: continue
        if t not in W[v].setdefault('places', []): W[v]['places'].append(t); stat[k] += 1
        if k == 'n' and t not in W[v].setdefault('provierit', []): W[v]['provierit'].append(t); PR['t'].setdefault(t, {'w': v, 'why': 'n'})
    if 'provierit' not in W['_']:
        W['_'] = W['_'].rstrip() + ' provierit — места, поставленные в волость по соседям (в списке 1909 г. не найдены), проверить.'
    open(P('data/spravochnik/volosti.json'), 'w', encoding='utf-8').write(json.dumps(W, ensure_ascii=False, indent=1))
    open(PRF, 'w', encoding='utf-8').write(json.dumps(PR, ensure_ascii=False, indent=0))
    open(os.path.join(wd, f'rashozhdenija-{gub}.txt'), 'w', encoding='utf-8').write('\n'.join(sorted(diff)) + '\n')
    print('места сайта в волости: по списку', stat['s'], '· по соседям', stat['n'], '· расхождений с сайтом', len(diff))


if __name__ == '__main__':
    main(sys.argv[1], set(sys.argv[2].split(',')))
