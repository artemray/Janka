#!/usr/bin/env python3
"""Страницы документов (решение автора 29.11.2026): data/dokumenty.json (список) и data/docs/meta/<id>.json (по документу).

Документ = вкладка страницы места (ревизия года, инвентарь года, дело о переходе, список Анищенко). Для каждого:
описание, источники, скачивание, места документа с числом записей, записи без места и листы:
по колонкам «Лист» и «Другие листы» — какие листы (или кадры) дела есть в индексе и каких нет.
Всего листов в деле — из «Источников» («857 л.»); только тогда пропуски показываются как недостающие листы (дела о переходе),
   иначе — лишь какие листы есть в индексе (выписки по деревням: «пропуски» там — другие деревни, не недостающие сканы).
Запускается из tools/added.py."""
import json, glob, os, re, csv, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
OUT = P('data/docs/meta'); os.makedirs(OUT, exist_ok=True)

def doc_id(d, vid):
    k = d['key']
    if k.startswith('ani-') and k.endswith('-' + vid): k = k[:-(len(vid) + 1)]
    return k

_csv = {}
def rows(path):
    if path not in _csv:
        try: _csv[path] = list(csv.DictReader(open(P(path), encoding='utf-8')))
        except FileNotFoundError: _csv[path] = []
    return _csv[path]

def in_doc(d, r, f):
    v = r.get(f['col']) or ''
    ok = any(x in f['vals'] for x in v.split(' ')) if d['type'] == 'conv' else v in f['vals']
    return ok and (not f.get('year') or (r.get('Год') or r.get('Ревизия') or '') == str(f['year']))

def year_ok(d, r):
    f = d.get('filter') or {}
    return not f.get('year') or (r.get('Год') or r.get('Ревизия') or '') == str(f['year'])

CIPH = re.compile(r'(\d{2,4})-(\d{1,3})-(\d{1,6})')
def leaf_bits(text, default):
    """«НИАБ 333-9-30, кадр geno-dbase 794» → ('333-9-30', 'кадр', {794}); «342об, 343» → (default, 'л', {342, 343})"""
    t = text or ''; m = CIPH.search(t)
    delo = '-'.join(m.groups()) if m else default
    if m: t = t[:m.start()] + t[m.end():]
    unit = 'кадр' if 'кадр' in t else 'л'
    t = re.sub(r'geno-dbase|DGS\s*\d+|плёнка\s*\d+', ' ', t)
    t = re.sub(r'до\s+\d+', ' ', t)                       # «подписки до 452» — не листы записи
    nums = set()
    def rng(m):
        a, b = int(m.group(1)), int(m.group(2))
        nums.update(range(a, b + 1) if a <= b <= a + 60 else {a, b}); return ' '
    t = re.sub(r'(\d+)\s*(?:об|а)?\s*[–—-]\s*(\d+)', rng, t)
    for n in re.findall(r'(?<![\d.])(\d{1,4})(?![\d.])', t): nums.add(int(n))
    return delo, unit, {n for n in nums if 0 < n < 5000}

def ranges(s):
    out = []
    for n in sorted(s):
        if out and n == out[-1][1] + 1: out[-1][1] = n
        else: out.append([n, n])
    return out

def total_of(sources, delo):
    if not delo: return None
    f, o, dd = delo.split('-')
    for s in sources or []:
        if re.search(rf'ф\.\s*{f}\D.*оп\.\s*{o}\D.*д\.\s*{dd}(?!\d)', s.get('code', '')) or s.get('code', '').endswith(delo):
            m = re.search(r'(\d+)\s*л\.', s.get('leaves', '') or '')
            if m: return int(m.group(1))
    return None

def default_delo(d):
    srcs = d.get('sources') or []
    codes = {'-'.join(m.groups()) for s in srcs for m in [re.search(r'ф\.\s*(\d+),\s*оп\.\s*(\d+),\s*д\.\s*(\d+)', s.get('code', ''))] if m}
    return codes.pop() if len(codes) == 1 else ''

docs, members = {}, collections.defaultdict(list)
for f in sorted(glob.glob(P('data/villages/*.json'))):
    v = json.load(open(f, encoding='utf-8'))
    for d in v.get('docs', []):
        i = doc_id(d, v['id'])
        if i not in docs:
            docs[i] = {k: d.get(k) for k in ('key', 'type', 'kind', 'dir', 'title', 'tab', 'tabShort', 'year', 'subtitle', 'description', 'sources', 'downloads', 'csv', 'sheet', 'sheetTab', 'sheetWhere', 'srcWhere', 'sheetShared', 'sheetByYear', 'local', 'srcNote', 'srcYear', 'leavesWord', 'kindWord') if d.get(k) is not None}
            docs[i]['filter'] = {k: d['filter'][k] for k in ('col', 'year') if k in (d.get('filter') or {})}
        members[i].append((v['id'], d))

# публикации Анищенко без точного места (tools/ani_vse.py, решение 02.12.2026): страница документа есть, мест на карте нет
_bez = P('data/docs/ani/bez-mest.json')
for d in (json.load(open(_bez, encoding='utf-8')) if os.path.exists(_bez) else []):
    if d['key'] not in docs:
        docs[d['key']] = {k: v for k, v in d.items() if k != 'pub'}
        members[d['key']] = [(None, d)]

index = []
for i, meta in docs.items():
    csvp = (meta.get('csv') or {}).get('zhiteli')
    R = [r for r in rows(csvp) if year_ok(members[i][0][1], r)] if csvp else []
    places, hit = [], set()
    for vid, d in members[i]:
        if vid is None: continue
        f = d.get('filter') or {}
        n = 0
        for j, r in enumerate(R):
            if f.get('col') and in_doc(d, r, f): n += 1; hit.add(j)
        places.append({'id': vid, 'n': n, 'vals': f.get('vals') or [], 'as': (d.get('placeInfo') or {}).get('as') if isinstance(d.get('placeInfo'), dict) else None})
    places.sort(key=lambda x: -x['n'])
    namecol = next((c for c in ('Населённый пункт', 'Место', 'Место (норм.)') if R and c in R[0]), None)
    un = [r for j, r in enumerate(R) if j not in hit]
    unplaced = {'n': len(un), 'names': collections.Counter((r.get(namecol) or '').strip() or '—' for r in un).most_common(12) if namecol else []}
    # листы
    dflt = default_delo(meta) or (meta['key'][4:] if meta['key'].startswith('per-') else '')
    groups = collections.defaultdict(set)
    for r in R:
        for col in ('Лист', 'Другие листы', 'Лист · стр.', 'Кадр'):
            if r.get(col):
                delo, unit, nums = leaf_bits(r[col], dflt)
                if col == 'Кадр': unit = 'кадр'
                if nums: groups[(delo, unit)] |= nums
    leaves = []
    for (delo, unit), have in sorted(groups.items()):
        tot = total_of(meta.get('sources'), delo) if unit == 'л' else None
        lo, hi = (1, max(tot, max(have))) if tot else (min(have), max(have))
        gaps = ranges(set(range(lo, hi + 1)) - have)
        leaves.append({'delo': delo, 'unit': unit, 'total': tot, 'from': lo, 'to': hi, 'have': ranges(have), 'gaps': gaps, 'nHave': len(have), 'nGap': sum(b - a + 1 for a, b in gaps)})
    # владельцы документа — кто прислал индекс (uid аккаунта): правят его источники и записи сразу (решение автора 02.12.2026)
    owners = sorted({x['uid'] for vid, d in members[i] for x in (d.get('senders') or []) if x.get('uid')})
    meta.update({'id': i, 'n': len(R), 'places': places, 'unplaced': unplaced, 'leaves': leaves, 'owners': owners})
    json.dump(meta, open(os.path.join(OUT, i + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    index.append({'id': i, 'type': meta['type'], 'title': meta.get('title'), 'year': meta.get('year'), 'n': len(R), 'places': len(places),
                  'gaps': sum(l['nGap'] for l in leaves if l['total'])})
    if i.startswith('ani-'):   # раздел публикаций Анищенко (dokument.html?pub=ani): название документа у автора, тип
        mm = re.match(r'«(.*?)»\.', (meta.get('description') or {}).get('ru', ''))
        index[-1].update({'name': mm.group(1) if mm else i[4:], 'tab': meta.get('tab')})
for f in glob.glob(os.path.join(OUT, '*.json')):
    if os.path.basename(f)[:-5] not in docs: os.remove(f)
index.sort(key=lambda x: (str(x.get('year')), x['id']))
json.dump(index, open(P('data/dokumenty.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
# счётчик записей на главной (решение 02.12.2026): метрики и списки прихожан храмов + все строки документов (с местом и без);
# пересчитывается при каждом выпуске (zagruzka.py vypusk → added.py → dokumenty.py)
_pl = json.load(open(P('data/places.json'), encoding='utf-8'))
_met = sum(sum((p.get('stats') or {}).values()) for p in _pl)
_pri = sum(l.get('people') or 0 for p in _pl for l in ([p['listStats']] if isinstance(p.get('listStats'), dict) else (p.get('listStats') or [])))
_doc = sum(x['n'] for x in index)
json.dump({'total': _met + _pri + _doc, 'metriki': _met, 'prihozhane': _pri, 'dokumenty': _doc}, open(P('data/schetchik.json'), 'w', encoding='utf-8'))
print('счётчик записей:', _met + _pri + _doc)
c = collections.Counter(x['type'] for x in index)
print('dokumenty:', len(index), dict(c), '· с пропусками листов:', sum(1 for x in index if x['gaps']))
