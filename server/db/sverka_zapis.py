#!/usr/bin/env python3
"""Сверка «действия сервера = действия Apps Script» (03.12.2026, перенос записи, шаг «чтение»).

Открытые действия (person, vesti, okrecs, rating) — сервер спрашивает нынешний Apps Script и сравнивает поле в поле.
Закрытые (me — кошелёк каждого человека, admin, queue, appointInfo) — через служебное действие «sverka»
Apps Script: вход роботом janka-server (ID-токен Google, аудитория janka-sverka), без общих секретов.
Пока автор не вставил его в Apps Script, закрытая часть отвечает «auth» — так и пишется в отчёт.
Перед сверкой — свежая синхронизация таблицы правок, чтобы сравнивать одно состояние.
Отчёт — /srv/janka/sverka-zapis.json и вывод. Запуск: python sverka_zapis.py [otkrytye|zakrytye|vse]
"""
import json, re, subprocess, sys, time, urllib.request
sys.path.insert(0, '/opt/janka/api')
import zapis as ZP, listy as LS

DB = open('/etc/janka/db.env').read().split('=', 1)[1].strip()
cfg = open('/srv/janka/repo/assets/js/firebase-config.js', encoding='utf-8').read()
URL = re.search(r"JANKA_EDITS\s*=\s*'([^']+)'", cfg).group(1)
MODE = sys.argv[1] if len(sys.argv) > 1 else 'vse'
subprocess.run(['/opt/janka/venv/bin/python', '/opt/janka/db/sinhron.py'], capture_output=True, timeout=1800)
Z = ZP.z(DB)
diffs, notes = {}, []


def gs(payload, timeout=300):
    rq = urllib.request.Request(URL, data=json.dumps(payload).encode(), headers={'Content-Type': 'text/plain;charset=utf-8'})
    for i in range(3):
        try: return json.loads(urllib.request.urlopen(rq, timeout=timeout).read())
        except Exception as e:
            err = e; time.sleep(5)
    return {'ok': False, 'err': 'net', 'msg': str(err)[:200]}


def cmp(sec, path, a, b, out, ignore=()):
    if path.split('.')[-1] in ignore: return
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k in ignore: continue
            if k not in a: out.append(f'{path}.{k}: только на сервере = {json.dumps(b[k], ensure_ascii=False, default=str)[:120]}')
            elif k not in b: out.append(f'{path}.{k}: только в Apps Script = {json.dumps(a[k], ensure_ascii=False, default=str)[:120]}')
            else: cmp(sec, f'{path}.{k}', a[k], b[k], out, ignore)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b): out.append(f'{path}: длина Apps Script {len(a)} ≠ сервер {len(b)}'); return
        for i, (x, y) in enumerate(zip(a, b)): cmp(sec, f'{path}[{i}]', x, y, out, ignore)
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        if abs(a - b) > 1e-6: out.append(f'{path}: Apps Script {a} ≠ сервер {b}')
    elif a != b:
        out.append(f'{path}: Apps Script {json.dumps(a, ensure_ascii=False)[:100]} ≠ сервер {json.dumps(b, ensure_ascii=False, default=str)[:100]}')


def section(name, a, b, ignore=()):
    out = []; cmp(name, name, a, b, out, ignore); diffs[name] = out
    return out


people = [ZP.S(r[0]) for r in Z.R('Люди') if ZP.S(r[0])]
active = set()
for r in Z.R('Люди'):
    if ZP.S(r[6]).strip() or ZP.norm_rank(r[5]) != 'крестьянин': active.add(ZP.S(r[0]))
for sh, col in [('Правки', 11), ('Правки', 14), ('Операции', 1), ('Доступ', 1), ('Воспоминания', 6), ('Воспоминания', 7), ('Места', 6), ('Места', 8), ('Заявки', 3)]:
    for r in Z.R(sh):
        if ZP.S(r[col]): active.add(ZP.S(r[col]))
active = [u for u in dict.fromkeys(people) if u in active]

if MODE in ('otkrytye', 'vse'):
    # что за скрипт стоит сейчас: есть ли теги и удаление аккаунта (в присланной копии их нет)
    probe = gs({'action': 'byTag', 'tag': 'zzzz_net_takogo'})
    notes.append(f"Apps Script на byTag (без входа): {json.dumps(probe, ensure_ascii=False)[:150]}")
    for a, fn in [('vesti', Z.vesti), ('okrecs', Z.okrecs), ('rating', Z.rating)]:
        section(a, gs({'action': a}), fn())
    pa, pb = {}, {}
    for i in range(0, len(active), 20):
        part = active[i:i + 20]
        r = gs({'action': 'person', 'uids': part}); pa.update(r.get('people') or {})
        pb.update(Z.person({'uids': part})['people'])
    section('person', pa, pb)
    tags = sum(1 for p in pa.values() if 'tag' in p)
    notes.append(f'person: людей {len(pa)}, с полем tag в ответе Apps Script — {tags}')

if MODE in ('zakrytye', 'vse'):
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request
    cr = service_account.IDTokenCredentials.from_service_account_file('/etc/janka/sa.json', target_audience='janka-sverka'); cr.refresh(Request())
    tok = cr.token
    a = gs({'action': 'sverka', 'idToken': tok, 'what': 'admin'})
    if not a.get('ok'):
        notes.append(f"закрытая часть: Apps Script ответил {json.dumps(a, ensure_ascii=False)[:200]} — служебное действие sverka ещё не вставлено?")
    else:
        b = Z.admin()
        key = lambda p: p['uid'] + '|' + p['last']
        a['people'] = {key(p): p for p in a['people']}; b['people'] = {key(p): p for p in b['people']}
        section('admin', a, b, ignore=('editsUrl',))
        meA, meB = {}, {}
        for i in range(0, len(active), 200):
            part = active[i:i + 200]
            r = gs({'action': 'sverka', 'idToken': tok, 'what': 'me', 'uids': part}, timeout=600)
            for u, x in (r.get('res') or {}).items(): meA[u] = x; meB[u] = Z.me(u)
        section('me', meA, meB)
        rv = [u for u in active if Z.reviewer(u)]
        r = gs({'action': 'sverka', 'idToken': tok, 'what': 'queue', 'uids': rv})
        section('queue', r.get('res') or {}, {u: Z.queue(u) for u in rv})
        st = [u for u in active if Z.starosta_uezds(u)]
        r = gs({'action': 'sverka', 'idToken': tok, 'what': 'appoint', 'uids': st})
        section('appointInfo', r.get('res') or {}, {u: Z.appoint_info(u) for u in st})
        notes.append(f'me: людей {len(meA)}; queue: {len(rv)}; appointInfo: {len(st)}')

rep = {'zametki': notes, 'itog': {k: len(v) for k, v in diffs.items()}, 'podrobno': {k: v[:150] for k, v in diffs.items()}}
json.dump(rep, open('/srv/janka/sverka-zapis.json', 'w'), ensure_ascii=False, indent=1)
for n in notes: print('•', n)
for k, v in diffs.items():
    print(f'{k}: расхождений {len(v)}')
    for d in v[:25]: print('   ', d)
