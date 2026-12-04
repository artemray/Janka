#!/usr/bin/env python3
"""Перенос списков хозяйств 1925 и домохозяев 1926 «по деревням» (sx1925-<место> / sd1926-<место>, tools/spisok1926.py; --form 1925|1926) в документ дела по району
(шаблон tools/sx1925_rajon.py; решение автора 04.12.2026: одно дело = один район = одна таблица, из неё — ссылки на деревни).

Строки переходят в data/docs/sx1925r/<ф>-<оп>-<д>.csv с ТЕМИ ЖЕ ID (правки посетителей привязаны к ID); прежний CSV деревни
остаётся с одной шапкой — сервер помечает его строки снятыми (история версий сохраняется, двойников в поиске нет).
Отправители прежних документов переходят в документ дела. Документы с Google-таблицей (`sheet`) не переносятся:
их строки живут в базе по id таблицы — это задача серверного чата.

  python3 tools/sx1925_sobrat.py --delo "НАРБ, ф. 30, оп. 2, д. 1465" --rajon "Суражского района Витебского округа" \
      --rajon-be "Суражскі раён, Віцебская акруга" --rajon-en "Suraž district, Viciebsk okrug" \
      [--mesto <id> …]   — какие деревни (по умолчанию — все sx1925-<место>, у которых в CSV стоит это дело)
  Деревню со «шифр не указан» переносить только явно (--mesto <id>) и только когда автор подтвердил дело."""
import argparse, csv, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
ap = argparse.ArgumentParser()
ap.add_argument('--delo', required=True); ap.add_argument('--rajon', required=True)
ap.add_argument('--rajon-be', default=''); ap.add_argument('--rajon-en', default=''); ap.add_argument('--mesto', action='append', default=[])
ap.add_argument('--dry', action='store_true'); ap.add_argument('--form', default='1925', choices=['1925', '1926'])
a = ap.parse_args()
SH = '-'.join(re.findall(r'\d+', a.delo.split(',', 1)[1])[:3])
BASE, DIR = ('sd1926', 'sd1926r') if a.form == '1926' else ('sx1925', 'sx1925r')
CSV, MP = f'data/docs/{DIR}/{SH}.csv', f'data/docs/{DIR}/{SH}.json'
sys.path.insert(0, P('tools'))
HEAD = ['ID', 'Год', 'Населённый пункт', 'Место (id)', 'Фамилия', 'Имя', 'Семья и прочее', 'Как у автора', 'Лист', 'Дело', 'Сельсовет', 'Тип НП', 'Проверено',
        'Национальность', 'Имеет землю', 'Пользуется землёй', 'Полевой посев', 'Всего душ', 'Грамотных', 'Отсутствующих', 'Рабочих лошадей', 'Жеребят',
        'Рабочих волов', 'Коров', 'Тёлок и бычков', 'Свиней', 'Овец', 'Молотилок конных', 'Молотилок ручных', 'Веялок', 'Промыслы, ремёсла', 'Занятых лиц']
if a.form == '1926': HEAD = HEAD[:13]

todo = []   # (vid, doc, rows)
for f in sorted(os.listdir(P('data/villages'))):
    vid = f[:-5]; v = json.load(open(P('data/villages', f), encoding='utf-8'))
    for d in v.get('docs', []):
        if d.get('key') != f'{BASE}-{vid}': continue
        rows = [r for r in csv.DictReader(open(P(d['csv']['zhiteli']), encoding='utf-8')) if r.get('Место (id)') == vid]
        same = rows and all(r['Дело'] == a.delo for r in rows)
        if (a.mesto and vid in a.mesto) or (not a.mesto and same):
            if d.get('sheet'): print(f'{vid}: есть Google-таблица — не переношу (серверный чат)'); continue
            todo.append((vid, d, rows))
if not todo: sys.exit('нечего переносить')

old = list(csv.DictReader(open(P(CSV), encoding='utf-8'))) if os.path.exists(P(CSV)) else []
have = {r['ID'] for r in old}
META = json.load(open(P(MP), encoding='utf-8')) if os.path.exists(P(MP)) else {'delo': a.delo, 'rajon': {}, 'total': '', 'notes': [], 'senders': []}
add = []
body = lambda x: tuple(x.get(k, '') for k in HEAD[1:9])   # содержимое строки без ID и дела
known = {body(r) for r in old}
PFX = f"{'SD26R' if a.form == '1926' else 'SX25R'}-{SH.replace('-', '')}-"
nxt = max([int(r['ID'][len(PFX):]) for r in old if r['ID'].startswith(PFX) and r['ID'][len(PFX):].isdigit()] + [0])
for vid, d, rows in todo:
    for r in rows:
        if body(r) in known: continue   # такая строка в деле уже есть
        x = {k: r.get(k, '') for k in HEAD}
        if r['ID'] in have: nxt += 1; x['ID'] = f'{PFX}{nxt:04d}'   # повторная загрузка деревни: её новые ID совпали с перенесёнными
        known.add(body(x))
        x['Дело'] = a.delo; x['Проверено'] = r.get('Проверено') or 'да'   # прежние списки 1925/1926 набраны вручную
        add.append(x); have.add(x['ID'])
    for s in d.get('senders', []):
        if s not in META['senders']: META['senders'].append(s)
    print(f"{vid}: {len(rows)} строк ({d['csv']['zhiteli']}) → {CSV}")
if a.dry: sys.exit(0)

os.makedirs(P(f'data/docs/{DIR}'), exist_ok=True)
with open(P(CSV), 'w', encoding='utf-8', newline='') as f:
    fields = list(old[0].keys()) if old and len(old[0]) > len(HEAD) else HEAD   # дело уже пересобрано sx1925_rajon.py (полная шапка 1925) — шапку не укорачивать (04.12.2026)
    w = csv.DictWriter(f, fields, restval=''); w.writeheader(); w.writerows(old + add)
json.dump(META, open(P(MP), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for vid, d, rows in todo:
    p = d['csv']['zhiteli']; ids = {r['ID'] for r in rows}
    all_rows = list(csv.DictReader(open(P(p), encoding='utf-8'))); head = list(all_rows[0].keys()) if all_rows else next(csv.reader(open(P(p), encoding='utf-8')))
    with open(P(p), 'w', encoding='utf-8', newline='') as f:   # строки ушли в дело — в файле остаётся шапка (и чужие строки, если были)
        w = csv.DictWriter(f, head); w.writeheader(); w.writerows([r for r in all_rows if r['ID'] not in ids])
    vf = P('data/villages', vid + '.json'); v = json.load(open(vf, encoding='utf-8'))
    v['docs'] = [x for x in v['docs'] if x.get('key') != d['key']]
    open(vf, 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False, indent=1) + '\n')
cmd = [sys.executable, P('tools/sx1925_rajon.py'), '-', '--form', a.form, '--delo', a.delo, '--rajon', a.rajon] + \
      (['--rajon-be', a.rajon_be] if a.rajon_be else []) + (['--rajon-en', a.rajon_en] if a.rajon_en else [])
print(subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT).stdout.strip() or 'ошибка пересборки документа')
