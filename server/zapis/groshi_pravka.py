#!/usr/bin/env python3
"""Пересчёт грошей за списки избирателей (04.12.2026, задача claude/zadacha-servera-rak-1935-35-groshi.md).

  groshi_pravka.py proba            — только показать: строки «Операций» двух отправителей с 01.12.2026,
                                      итоги по ним, «Проверено» у Красного и rak-1938 в базе.
  groshi_pravka.py zhivaja ПЛАН     — применить план (JSON): {"upd": {"<номер>": {"coins": N, "rows": N, "why": "…"}},
                                      "del": [номера], "provereno_pusto": [[исток, лист], …]}
Правка — новая версия строки (zapis_primenit), удаление — пометка; отрицательных операций не добавляется.
Журнал задач публичный: отправители — буквами А/В, почты, имена и UID не печатаются.
"""
import json, re, subprocess, sys

LIVE = open('/etc/janka/db.env').read().split('=', 1)[1].strip()
P = '1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g'
KRS = '1BLY1geGkFbVuNJs9AfIV_95hAMXMp-Tkws9gqyNHAYA'
WHO = {'6vP46rmwgZXZnmPARF6NnbkVKwu2': 'А', 'Ubr4orV1t7V6wDzytFByJT41rqA2': 'В'}


def q(sql):
    r = subprocess.run(['psql', LIVE, '-XAt', '-v', 'ON_ERROR_STOP=1', '-c', sql], capture_output=True, text=True)
    if r.returncode: raise SystemExit('psql: ' + r.stderr.strip()[:500])
    return r.stdout.strip()


def lit(s): return "'" + str(s).replace("'", "''") + "'"


def mask(s):
    s = re.sub(r'[^\s"@]+@[^\s"@]+\.[A-Za-z]{2,}', '•@•', str(s))
    for w in ('Анатол', 'Анисько', 'Влад', 'Слав'): s = re.sub(w + r'\w*', '•', s)
    return s


kol = json.loads(q(f"SELECT array_to_json(kolonki) FROM listy WHERE istochnik='{P}' AND list='Операции'"))
K = {i: k for i, k in enumerate(kol)}   # A дата, B uid, C кто, D гроши, E за что, F кто внёс, G место, H строк


def ops():
    out = json.loads(q(f"SELECT coalesce(json_agg(json_build_array(nomer, dannye) ORDER BY nomer), '[]') FROM stroki "
                       f"WHERE istochnik='{P}' AND list='Операции' AND removed_at IS NULL") or '[]')
    return [(n, [str(d.get(k, '') or '') for k in kol]) for n, d in out]


def itogi(tag):
    print(f'== итоги {tag}')
    for uid, b in WHO.items():
        mine = [v for _, v in ops() if v[1] == uid]
        print(f'  {b}: операций {len(mine)}, грошей {sum(int(v[3] or 0) for v in mine if re.fullmatch(r"-?\d+", v[3] or ""))}, '
              f'«Строк» {sum(int(v[7] or 0) for v in mine if (v[7] or "").isdigit())}, минусов {sum(1 for v in mine if (v[3] or "").startswith("-"))}')


def provereno(ist, lst):
    k = json.loads(q(f"SELECT coalesce(array_to_json(kolonki),'[]') FROM listy WHERE istochnik={lit(ist)} AND list={lit(lst)}") or '[]')
    pk = next((c for c in k if c.lower().startswith('проверено')), None)
    if not pk: return k, None, 0, 0
    n = q(f"SELECT count(*), count(*) FILTER (WHERE coalesce(dannye->>{lit(pk)},'')<>'') FROM stroki "
          f"WHERE istochnik={lit(ist)} AND list={lit(lst)} AND removed_at IS NULL").split('|')
    return k, pk, int(n[0]), int(n[1])


mode = sys.argv[1] if len(sys.argv) > 1 else 'proba'
if mode == 'proba':
    print('колонки «Операций»:', ' | '.join(kol))
    print('== строки А/В с 01.12.2026 (№ · дата · кто · гроши · строк · место · за что)')
    for n, v in ops():
        if v[1] in WHO and v[0] >= '2026-12-01':
            print(f'  {n} · {v[0][:16]} · {WHO[v[1]]} · {v[3]} · {v[7]} · {v[6]} · {mask(v[4])[:140]}')
    itogi('сейчас')
    print('== «Проверено» в базе')
    for ist, lst in json.loads(q("SELECT coalesce(json_agg(json_build_array(istochnik, list) ORDER BY 1,2), '[]') FROM listy "
                                 f"WHERE istochnik={lit(KRS)} OR istochnik ILIKE '%krs-1935%' OR istochnik ILIKE '%rak-1938%'") or '[]'):
        k, pk, n, f = provereno(ist, lst)
        print(f'  {ist[:60]} / {lst}: строк {n}, «{pk}» заполнено {f}' if pk else f'  {ist[:60]} / {lst}: нет колонки «Проверено» ({len(k)} колонок)')
elif mode == 'zhivaja':
    plan = json.load(open(sys.argv[2]))
    cur = dict(ops())
    upd, dele = [], []
    for n, ch in plan.get('upd', {}).items():
        v = list(cur[int(n)])
        if 'coins' in ch: v[3] = str(ch['coins'])
        if 'rows' in ch: v[7] = str(ch['rows'])
        if 'why' in ch: v[4] = ch['why']
        upd.append({'n': int(n), 'd': {kol[i]: v[i] for i in range(len(kol))}})
        print(f'  правка {n}: {WHO.get(v[1], "?")} · {cur[int(n)][3]} → {v[3]} · строк {cur[int(n)][7]} → {v[7]}')
    for n in plan.get('del', []):
        if int(n) not in cur: raise SystemExit(f'нет строки {n}')
        dele.append(int(n)); print(f'  пометка удаления {n}: {WHO.get(cur[int(n)][1], "?")} · {cur[int(n)][3]}')
    listy = [{'ist': P, 'list': 'Операции', 'kolonki': kol, 'add': [], 'upd': upd, 'del': dele}] if (upd or dele) else []
    for ist, lst in plan.get('provereno_pusto', []):
        k, pk, n, f = provereno(ist, lst)
        if not pk or not f: print(f'  {lst}: нечего менять'); continue
        rows = json.loads(q(f"SELECT json_agg(json_build_array(nomer, dannye) ORDER BY nomer) FROM stroki WHERE istochnik={lit(ist)} "
                            f"AND list={lit(lst)} AND removed_at IS NULL AND coalesce(dannye->>{lit(pk)},'')<>''"))
        for r in rows: r[1][pk] = ''
        listy.append({'ist': ist, 'list': lst, 'kolonki': k, 'add': [], 'upd': [{'n': a, 'd': d} for a, d in rows], 'del': []})
        print(f'  {lst}: «{pk}» → пусто у {len(rows)} строк')
    zh = {'action': 'groshi_pravka', 'uid': 'server', 'ms': 0, 'zapros': {'zadacha': 'zadacha-servera-rak-1935-35-groshi'},
          'otvet': {'ok': True}, 'izmeneno': [{'ist': 'правки' if l['ist'] == P else l['ist'], 'list': l['list'], 'upd': len(l['upd']), 'del': len(l['del'])} for l in listy],
          'log': 'пересчёт грошей за списки избирателей (слово автора 04.12.2026)'}
    body = json.dumps({'listy': listy, 'pochta': [], 'zh': zh}, ensure_ascii=False)
    assert '$gp$' not in body
    r = subprocess.run(['psql', LIVE, '-XAt', '-v', 'ON_ERROR_STOP=1'], input=f"SELECT zapis_primenit($gp${body}$gp$::jsonb);", capture_output=True, text=True)
    print('журнал записи №', r.stdout.strip() if not r.returncode else 'ошибка: ' + r.stderr.strip()[:300])
    itogi('после')
    for ist, lst in plan.get('provereno_pusto', []):
        k, pk, n, f = provereno(ist, lst); print(f'  {lst}: строк {n}, «{pk}» заполнено {f}')
