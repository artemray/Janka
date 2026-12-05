#!/usr/bin/env python3
"""Исправить место (колонка G) у строк «Операций» (05.12.2026: начисление за список 1874 записано Груздову, а список — у Оборка).

  operacii_mesto.py ПЛАН.json   ПЛАН: {"why": "часть текста «За что»", "old": "p:…", "new": "p:…", "n": ожидаемое число строк, "s": "дата с (ГГГГ-ММ-ДД)"}
Правка — новая версия строки (zapis_primenit), суммы не трогаются. Нашлось не n строк — ничего не меняет.
Журнал задач публичный: печатаются только номера строк, суммы и места.
"""
import json, subprocess, sys

LIVE = open('/etc/janka/db.env').read().split('=', 1)[1].strip()
P = '1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g'


def q(sql):
    r = subprocess.run(['psql', LIVE, '-XAt', '-v', 'ON_ERROR_STOP=1', '-c', sql], capture_output=True, text=True)
    if r.returncode: raise SystemExit('psql: ' + r.stderr.strip()[:500])
    return r.stdout.strip()


plan = json.load(open(sys.argv[1]))
kol = json.loads(q(f"SELECT array_to_json(kolonki) FROM listy WHERE istochnik='{P}' AND list='Операции'"))
rows = json.loads(q(f"SELECT coalesce(json_agg(json_build_array(nomer, dannye) ORDER BY nomer), '[]') FROM stroki "
                    f"WHERE istochnik='{P}' AND list='Операции' AND removed_at IS NULL") or '[]')
A, E, G = kol[0], kol[4], kol[6]
hit = [(n, d) for n, d in rows if str(d.get(G) or '').strip() == plan['old'] and plan['why'] in str(d.get(E) or '')
       and str(d.get(A) or '') >= plan.get('s', '')]
print(f"найдено строк: {len(hit)} (ждали {plan['n']}) — " + ', '.join(f"№{n} · {d.get(kol[3])} · {d.get(G)}" for n, d in hit))
if plan.get('check'):   # только посмотреть: сколько строк с этим текстом и на каком месте
    print('проверка:', ', '.join(f"№{n} · {d.get(kol[3])} · {d.get(G)}" for n, d in rows if plan['why'] in str(d.get(E) or '') and str(d.get(A) or '') >= plan.get('s', '')))
    raise SystemExit(0)
if len(hit) != plan['n']: raise SystemExit('число строк не сходится — ничего не меняю')
upd = []
for n, d in hit:
    d = dict(d); d[G] = plan['new']; upd.append({'n': n, 'd': d})
zh = {'action': 'operacii_mesto', 'uid': 'server', 'ms': 0, 'zapros': {'old': plan['old'], 'new': plan['new']}, 'otvet': {'ok': True},
      'izmeneno': [{'ist': 'правки', 'list': 'Операции', 'upd': len(upd), 'del': 0}], 'log': 'место начисления исправлено (слово автора)'}
body = json.dumps({'listy': [{'ist': P, 'list': 'Операции', 'kolonki': kol, 'add': [], 'upd': upd, 'del': []}], 'pochta': [], 'zh': zh}, ensure_ascii=False)
assert '$om$' not in body
r = subprocess.run(['psql', LIVE, '-XAt', '-v', 'ON_ERROR_STOP=1'], input=f"SELECT zapis_primenit($om${body}$om$::jsonb);", capture_output=True, text=True)
print('журнал записи №', r.stdout.strip() if not r.returncode else 'ошибка: ' + r.stderr.strip()[:300])
after = json.loads(q(f"SELECT coalesce(json_agg(dannye), '[]') FROM stroki WHERE istochnik='{P}' AND list='Операции' AND removed_at IS NULL AND nomer IN ({','.join(str(n) for n, _ in hit)})"))
print('место теперь:', [x.get(G) for x in after])
