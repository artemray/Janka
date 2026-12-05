"""Карточка деревни на карте: документы места, которых нет в villages.json → revisions (05.12.2026).

Импорты списков по делу района (домохозяева 1926, хозяйства 1925, школьная перепись 1927, сельхозперепись 1916 …)
кладут документ в data/villages/<id>.json, но не в revisions — карточка на карте и фильтр лет их не видели.
Запускается из added.py после dokumenty.py: число записей места — из data/docs/meta/<документ>.json.
Уже существующие строки revisions не трогает; документы объединённых мест (ключ с @) и списки прихожан (ani-) пропускает.
"""
import glob, json, os, re

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
HH = ('sd1926', 'sx1925', 'sx1916')   # строка = хозяйство
V = json.load(open(R + 'data/villages.json', encoding='utf-8'))
by = {v['id']: v for v in V}
meta = {}
add = 0; touched = set()
for f in sorted(glob.glob(R + 'data/villages/*.json')):
    w = json.load(open(f, encoding='utf-8')); v = by.get(w.get('id'))
    if not v: continue
    have = {r.get('key') for r in v.get('revisions') or []}
    for d in w.get('docs') or []:
        k = d.get('key') or ''
        if not k or '@' in k or k.startswith('ani-') or k in have: continue
        if any(h.startswith(k) for h in have if h): continue
        if k not in meta:
            try: meta[k] = json.load(open(R + f'data/docs/meta/{k}.json', encoding='utf-8'))
            except Exception: meta[k] = None
        m = meta[k]
        if not m: continue
        n = next((p.get('n') for p in m.get('places') or [] if p.get('id') == v['id']), None)
        if not n: continue
        y = str(d.get('year') or m.get('year') or '')
        yi = int(y) if re.fullmatch(r'\d{4}', y) else y
        tab = d.get('tab') or m.get('tab') or {}
        lab = {l: (tab.get(l, '')[:1].lower() + tab.get(l, '')[1:]) for l in ('ru', 'be', 'en')} if tab else None
        r = {'key': k, 'year': yi, 'kind': 'list', 'state': 'indexed', 'n': n}
        if k.split('-')[0] in HH: r['households'] = n
        if lab and all(lab.values()): r['label'] = lab
        v.setdefault('revisions', []).append(r); have.add(k); add += 1; touched.add(v['id'])
if add:
    for v in V:
        if v['id'] in touched: v['revisions'].sort(key=lambda r: int(re.search(r'\d{4}', str(r.get('year'))).group()) if re.search(r'\d{4}', str(r.get('year'))) else 0)
    json.dump(V, open(R + 'data/villages.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('revizii_svod: добавлено в карточки', add)
