#!/usr/bin/env python3
"""Двойники мест (04.12.2026): одна деревня под двумя адресами.
  o:<узел OSM>, ставший местом сайта (data/mesta-vybor.json, поле s)            → v:<место сайта>
  v:<новое место> из листа «Новые места», чей узел OSM потом стал местом сайта  → v:<место сайта>
  mesta_dubli.py proba — только показать, где в базе встречаются двойники (без имён, почт и UID).
"""
import json, re, subprocess, sys
from collections import Counter, defaultdict

LIVE = open('/etc/janka/db.env').read().split('=', 1)[1].strip()
P = '1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g'
REPO = '/srv/janka/repo/'


def q(sql):
    r = subprocess.run(['psql', LIVE, '-XAt', '-v', 'ON_ERROR_STOP=1', '-c', sql], capture_output=True, text=True)
    if r.returncode: raise SystemExit('psql: ' + r.stderr.strip()[:500])
    return r.stdout.strip()


def lit(s): return "'" + str(s).replace("'", "''") + "'"


def sheet(name):
    kol = json.loads(q(f"SELECT coalesce(array_to_json(kolonki),'[]') FROM listy WHERE istochnik='{P}' AND list={lit(name)}") or '[]')
    rows = json.loads(q(f"SELECT coalesce(json_agg(json_build_array(nomer, dannye) ORDER BY nomer), '[]') FROM stroki "
                        f"WHERE istochnik='{P}' AND list={lit(name)} AND removed_at IS NULL") or '[]')
    return kol, rows


def alias_map():
    S = json.load(open(REPO + 'data/mesta-vybor.json', encoding='utf-8')).get('s', {})
    A = {'o:' + o: 'v:' + v for o, v in S.items()}
    kol, rows = sheet('Новые места')
    np = {}
    for n, d in rows:
        v = [str(d.get(k, '') or '') for k in kol]
        o, t = v[1].replace('o:', ''), v[2]
        if not re.fullmatch(r'v:[a-z0-9-]+', t): continue
        np[t] = o
        if o and o in S and t != 'v:' + S[o]: A[t] = 'v:' + S[o]
    return A, np, S


TOK = re.compile(r'\b(o:\d+|v:[a-z0-9-]+)')
if __name__ == '__main__':
    A, NP, S = alias_map()
    print(f'двойников-адресов: {len(A)} (узлов OSM — {sum(1 for k in A if k[0] == "o")}, новых мест — {sum(1 for k in A if k[0] == "v")}); «Новых мест» всего {len(NP)}')
    print('  новые места → место сайта:', ', '.join(f'{k[2:]}→{v[2:]}' for k, v in A.items() if k[0] == 'v')[:1500])
    # новые места без узла OSM, у которых тот же адрес-основа, что у места сайта (возможные двойники — только показать)
    V = json.load(open(REPO + 'data/villages.json', encoding='utf-8'))
    site = {v['id'] for v in V}
    sus = [t for t, o in NP.items() if not o and re.sub(r'-\d+$', '', t[2:]) in site and t[2:] not in site]
    print('  новые места без OSM с похожим адресом (проверить глазами):', ', '.join(x[2:] for x in sus)[:800])
    print('== где встречаются двойники (лист · колонка: сколько ячеек; примеры)')
    for lst in q(f"SELECT string_agg(list, '|' ORDER BY list) FROM listy WHERE istochnik='{P}'").split('|'):
        kol, rows = sheet(lst); c, ex = Counter(), defaultdict(set)
        for n, d in rows:
            for k in kol:
                for t in TOK.findall(str(d.get(k, '') or '')):
                    if t in A: c[k] += 1; ex[k].add(f'{t}→{A[t][2:]}')
        for k in c: print(f'  {lst} · {k}: {c[k]}; ' + ', '.join(sorted(ex[k])[:12]))
    for kol_ in q("SELECT string_agg(DISTINCT kol, '|') FROM fs_docs").split('|'):
        rows = json.loads(q(f"SELECT coalesce(json_agg(dannye), '[]') FROM fs_docs WHERE kol={lit(kol_)} AND udalen IS NULL") or '[]')
        c, ex = 0, set()
        for d in rows:
            for t in TOK.findall(json.dumps(d, ensure_ascii=False)):
                if t in A: c += 1; ex.add(f'{t}→{A[t][2:]}')
        if c: print(f'  хранилище {kol_}: {c}; ' + ', '.join(sorted(ex)[:12]))
    # владения: двойник и место сайта у разных людей?
    kol, rows = sheet('Люди'); own = defaultdict(set)
    for n, d in rows:
        ls = [x.strip() for x in str(d.get(kol[6], '') or '').split(',') if x.strip()]
        for t in ls: own[A.get(t, t)].add(d.get(kol[0]))
    both = [c for c in own if len(own[c]) > 1 and c[0] == 'v' and any(A.get(k) == c for k in A)]
    print('== владения: мест, где после слияния окажется больше одного держателя:', len(both), ', '.join(x[2:] for x in both[:30]))
