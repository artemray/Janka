"""Сколько строк внесённых документов прислал каждый человек (для «Первых в Державе» на странице «Статут», 01.12.2026).

Источник — поле senders в data/parishes/<id>.json (кто прислал индекс, с uid аккаунта) и счётчики сайта:
  sec 'records' — метрические записи прихода (stats в places.json),
  sec 'lists'   — люди в списках прихожан (listStats),
  sec 'sostav'  — проиндексированные ревизии деревень прихода (villages.json, как счётчик на главной).
Без sec — как на странице прихода: метрики, если есть, иначе списки, иначе деревни.
Если за один раздел прислали несколько разных людей — строки делятся поровну (точнее данные не позволяют).
Пишет data/vnesli.json: {uid: строк}. Сервер (action rating) берёт его с сайта.
Запуск: python3 tools/vnesli.py (из корня репозитория) — при каждой выкладке новых документов.
"""
import json, glob, os

places = {p['id']: p for p in json.load(open('data/places.json'))}
villages = json.load(open('data/villages.json'))

def rev_rows(v):
    return sum((r.get('n') or (r.get('m') or 0) + (r.get('f') or 0)) for r in v.get('revisions', []) if r.get('state') == 'indexed' and not r.get('dup'))

out = {}
for f in sorted(glob.glob('data/parishes/*.json')):
    d = json.load(open(f))
    snd = [s for s in (d.get('senders') or []) if s.get('uid')]
    if not snd:
        continue
    pid = os.path.basename(f)[:-5]
    p = places.get(pid, {})
    n = {
        'records': sum((p.get('stats') or {}).values()),
        'lists': sum(l.get('people', 0) for l in (p.get('listStats') or [])) if isinstance(p.get('listStats'), list) else (p.get('listStats') or {}).get('people', 0),
        'sostav': sum(rev_rows(v) for v in villages if v.get('parish') == pid),
    }
    default = 'records' if d.get('records') else 'lists' if d.get('lists') else 'sostav'
    by = {}
    for s in snd:
        if s.get('n'):   # точное число строк этого человека (когда в приходе есть и чужие строки), 02.12.2026
            out[s['uid']] = out.get(s['uid'], 0) + int(s['n'])
            continue
        by.setdefault(s.get('sec') or default, set()).add(s['uid'])
    for sec, uids in by.items():
        for u in uids:
            out[u] = out.get(u, 0) + n.get(sec, 0) // len(uids)

json.dump(out, open('data/vnesli.json', 'w'), ensure_ascii=False, indent=0, sort_keys=True)
print(len(out), 'человек;', sorted(out.values(), reverse=True)[:5])
