"""Найти деревню в нашей базе: волость 1909 г., уезд, место сайта (04.12.2026).

Индексация: каждую деревню документа сверять ЗДЕСЬ, а не в интернете и не «по памяти».
    python3 tools/najti_mesto.py Жемлы Гудзе "Stare Sioło"          # можно по-русски, по-белорусски, по-польски
    python3 tools/najti_mesto.py Заболотье --uezd Борисов           # только в этом уезде (id или часть названия)
    python3 tools/najti_mesto.py Заболотье --volost Смолевич        # только в этой волости 1909 г.
    python3 tools/najti_mesto.py Заболотье --ryadom 53.9,27.5        # отсортировать по расстоянию от точки (км)
Строка ответа: название · волость 1909 (✓ — есть в списке мест волости 1909 г., ~ — волость по соседям) · уезд · место сайта · точка.
Сначала смотреть в волости и уезде документа (и соседних). Нет совпадения или их несколько в одной волости — не угадывать:
новое место «название-документ», в индексе «(?)», спросить Артёма.
"""
import argparse, json, math, os, re, unicodedata

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda p: json.load(open(os.path.join(R, p), encoding='utf-8'))

TR = {'а': 'a', 'б': 'b', 'в': 'v', 'г': 'h', 'ґ': 'g', 'д': 'd', 'е': 'e', 'ё': 'e', 'є': 'e', 'ж': 'z', 'з': 'z', 'и': 'i', 'і': 'i', 'ї': 'i', 'й': 'j', 'к': 'k',
      'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u', 'ў': 'u', 'ф': 'f', 'х': 'h', 'ц': 'c', 'ч': 'c', 'ш': 's', 'щ': 's',
      'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'ju', 'я': 'ja', "'": '', '’': ''}


def norm(s):
    """Грубый ключ для сравнения кириллицы и латиницы: Żemły ≈ Жемлы, Wołkoguły ≈ Волкогулы."""
    s = (s or '').lower().replace('ł', 'l')
    s = re.sub(r'\s*\(\?\)', '', s)
    s = ''.join(TR.get(ch, ch) for ch in s)
    s = unicodedata.normalize('NFD', s).encode('ascii', 'ignore').decode()
    for a, b in (('sz', 's'), ('cz', 'c'), ('ch', 'h'), ('rz', 'z'), ('w', 'v'), ('g', 'h'), ('ia', 'ja'), ('ie', 'e'), ('io', 'jo'), ('iu', 'ju'), ('y', 'i'), ('o', 'a')):
        s = s.replace(a, b)
    s = re.sub(r'[^a-z]', '', s)
    return re.sub(r'(.)\1+', r'\1', s)


def km(a, b):
    p = math.pi / 180
    return 6371 * 2 * math.asin(math.sqrt(math.sin((b[0] - a[0]) * p / 2) ** 2 + math.cos(a[0] * p) * math.cos(b[0] * p) * math.sin((b[1] - a[1]) * p / 2) ** 2))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('names', nargs='+'); ap.add_argument('--uezd'); ap.add_argument('--volost'); ap.add_argument('--ryadom'); ap.add_argument('-n', type=int, default=12)
    a = ap.parse_args()
    VOL = J('data/spravochnik/volosti.json'); UEZ = J('data/spravochnik/uezdy.json'); V19 = J('data/spravochnik/volosti-1909-osm.json'); MV = J('data/mesta-vybor.json')
    def ids(arg, D):   # id или часть русского названия: --uezd Борисов, --volost Смолевич
        if not arg: return None
        if arg in D: return {arg}
        r = {k for k, x in D.items() if isinstance(x, dict) and norm(arg) in norm(x.get('ru', ''))}
        if not r: raise SystemExit(f'не найдено: {arg}')
        return r
    a.uezd, a.volost = ids(a.uezd, UEZ), ids(a.volost, VOL)
    osm_vol = {}
    for flag in ('s', 'n'):
        for vid, ids in V19[flag].items():
            for o in ids: osm_vol.setdefault(int(o), (vid, '✓' if flag == 's' else '~'))
    site_of = {int(k): v for k, v in MV['s'].items() if str(k).isdigit()}
    site_vol = {pl[2:]: vid for vid, x in VOL.items() if vid != '_' for pl in x.get('places', []) if pl.startswith('v:')}   # состав волостей сайта
    seen = set(); cand = []   # (ключи, ru, be, lat, lng, volost, flag, site)
    for p in MV['p']:
        if not isinstance(p[0], int):   # место сайта в общем списке: 'v:<id>'
            sid = str(p[0])[2:]; vol, fl = (site_vol[sid], '✓') if sid in site_vol else ('', '')
            cand.append(({norm(x) for x in [p[1], p[2]] + re.split(r'[;\s]+', p[8] if len(p) > 8 and p[8] else '') if x}, p[1], p[2], p[3], p[4], vol, fl, sid, '')); seen.add(sid)
            continue
        vol, fl = osm_vol.get(p[0], ('', ''))
        if site_of.get(p[0]) in site_vol: vol, fl = site_vol[site_of[p[0]]], '✓'
        if site_of.get(p[0]): seen.add(site_of[p[0]])
        cand.append(({norm(x) for x in [p[1], p[2]] + re.split(r'[;\s]+', p[8] if len(p) > 8 and p[8] else '') if x}, p[1], p[2], p[3], p[4], vol, fl, site_of.get(p[0], ''), f'o:{p[0]}'))
    for v in J('data/villages.json'):   # места сайта без точки OSM (новые, «название-документ»)
        if v['id'] in seen: continue
        nm = v.get('name') or {}
        keys = {norm(x) for x in [nm.get('ru'), nm.get('be'), nm.get('en')] + (v.get('alt') or '').split() if x}
        cand.append((keys, nm.get('ru', ''), nm.get('be', ''), v.get('lat'), v.get('lng'), site_vol.get(v['id'], ''), '✓' if v['id'] in site_vol else '', v['id'], ''))
    pt = tuple(map(float, a.ryadom.split(','))) if a.ryadom else None
    for q in a.names:
        k = norm(q); hits = []
        exact = any(k in c[0] for c in cand)   # точного нет — тогда похожие по началу слова
        for c in cand:
            if k not in c[0] and (exact or not (len(k) >= 5 and any(x[:5] == k[:5] and abs(len(x) - len(k)) <= 2 for x in c[0]))): continue
            uz = (VOL.get(c[5]) or {}).get('uezd', '')
            if a.uezd and uz not in a.uezd: continue
            if a.volost and c[5] not in a.volost: continue
            d = km(pt, (c[3], c[4])) if pt and c[3] is not None else None
            hits.append((d if d is not None else 1e9, c, uz))
        hits.sort(key=lambda h: (h[0], h[1][1]))
        print(f'— {q}: {len(hits)}' + (' (нет в базе: новое место «название-документ», спросить Артёма)' if not hits else ''))
        for d, c, uz in hits[:a.n]:
            vol = (VOL.get(c[5]) or {}).get('ru', c[5] or 'волость не определена')
            uzn = (UEZ.get(uz) or {}).get('ru', uz) if isinstance(UEZ.get(uz), dict) else uz
            pos = f'{c[3]:.4f},{c[4]:.4f}' if c[3] is not None else 'без точки'
            print(f'  {c[1]} / {c[2]} · {vol} {c[6]} · {uzn or "—"} · {("v:" + c[7]) if c[7] else c[8]} · {pos}' + (f' · {d:.0f} км' if d is not None and d < 1e9 else ''))
        if len(hits) > a.n: print(f'  … ещё {len(hits) - a.n}: сузить --uezd / --volost / --ryadom')


if __name__ == '__main__':
    main()
