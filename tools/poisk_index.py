"""Указатель документов мест для поиска: data/poisk-docs.json.
Поиск раньше открывал JSON каждого места (≈190 файлов, ≈7 МБ), чтобы узнать, какие документы в нём есть.
Теперь — один небольшой файл. Запускается из tools/added.py (перед каждой выкладкой)."""
import json, os
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..') + '/'
V = json.load(open(R + 'data/villages.json', encoding='utf-8'))
out = {}
for v in V:
    if not v.get('page'): continue
    if all(str(r.get('key', '')).startswith(('ani-', 'per-')) for r in v.get('revisions', [])): continue
    f = R + f"data/villages/{v['id']}.json"
    if not os.path.exists(f): continue
    for d in json.load(open(f, encoding='utf-8')).get('docs', []):
        if d.get('type') in ('list', 'conv'): continue
        k = d['csv']['zhiteli']
        e = out.setdefault(k, {'sheet': d.get('sheet') or '', 'local': bool(d.get('local')), 'sheetByYear': bool(d.get('sheetByYear')), 'vs': []})
        if d.get('sheetTab') and not d.get('sheetWhere'): e['tab'] = d['sheetTab']   # общая таблица: свой лист записей
        e['vs'].append({'v': v['id'], 'type': d['type'], 'year': d.get('year'), 'filter': d['filter']})
json.dump([dict(k=k, **e) for k, e in out.items()], open(R + 'data/poisk-docs.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('poisk-docs:', len(out), 'документов,', sum(len(e['vs']) for e in out.values()), 'привязок к местам,', os.path.getsize(R + 'data/poisk-docs.json') // 1024, 'КБ')
