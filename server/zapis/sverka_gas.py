#!/usr/bin/env python3
"""Сверка «скрипт в Node.js на сервере = Apps Script в Google» (03.12.2026). Код у них один и тот же,
сверяется прослойка: листы из базы, даты, кэш, проверка входа.

Перед сверкой: свежая синхронизация таблицы правок → проба (janka_proba) получает ту же таблицу правок.
Открытые действия (person, vesti, okrecs, rating, owners) — один и тот же запрос в оба места.
Закрытые (me по каждому человеку, admin, queue, appointInfo) — служебное действие «sverka» (робот janka-server,
ID-токен Google); пока автор не вставил его в Apps Script, Google отвечает «auth» — это пишется в отчёт.
Отчёт — /srv/janka/sverka-gas.json и вывод."""
import json, re, subprocess, sys, time, urllib.request

cfg = open('/srv/janka/repo/assets/js/firebase-config.js', encoding='utf-8').read()
GAS = re.search(r"JANKA_EDITS\s*=\s*'([^']+)'", cfg).group(1)
NODE = 'http://127.0.0.1:8200/'
MODE = sys.argv[1] if len(sys.argv) > 1 else 'vse'
subprocess.run(['/opt/janka/venv/bin/python', '/opt/janka/db/sinhron.py'], capture_output=True, timeout=1800)
print(subprocess.run(["/opt/janka/zapis/proba-obnovit.sh"], capture_output=True, text=True).stdout.strip(), flush=True)
diffs, notes = {}, []
LIVE = open('/etc/janka/db.env').read().split('=', 1)[1].strip()
SQL = """SELECT DISTINCT e.value FROM stroki s, jsonb_each_text(s.dannye) e
 WHERE s.istochnik = '1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g' AND s.removed_at IS NULL
   AND ((s.list <> 'Люди' AND e.key IN ('UID', 'Рассмотрел (UID)', 'Автор (UID)'))
     OR (s.list = 'Люди' AND e.key = 'UID' AND (coalesce(s.dannye->>'Сословие', '') <> '' OR coalesce(s.dannye->>'Владения', '') <> '')))
   AND e.value ~ '^[A-Za-z0-9]{10,40}$' ORDER BY 1"""
ACTIVE = subprocess.run(['psql', LIVE, '-XAt', '-c', SQL], capture_output=True, text=True).stdout.split()


def post(url, payload, timeout=600):
    rq = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={'Content-Type': 'text/plain;charset=utf-8'})
    err = None
    for i in range(3):
        try: return json.loads(urllib.request.urlopen(rq, timeout=timeout).read())
        except Exception as e: err = e; time.sleep(5)
    return {'ok': False, 'err': 'net', 'msg': str(err)[:200]}


def both(payload): return post(GAS, payload), post(NODE, payload)


def cmp(path, a, b, out):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a: out.append(f'{path}.{k}: только на сервере = {json.dumps(b[k], ensure_ascii=False)[:120]}')
            elif k not in b: out.append(f'{path}.{k}: только в Google = {json.dumps(a[k], ensure_ascii=False)[:120]}')
            else: cmp(f'{path}.{k}', a[k], b[k], out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b): out.append(f'{path}: длина Google {len(a)} ≠ сервер {len(b)}')
        for i, (x, y) in enumerate(zip(a, b)): cmp(f'{path}[{i}]', x, y, out)
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        if abs(a - b) > 1e-9: out.append(f'{path}: Google {a} ≠ сервер {b}')
    elif a != b:
        out.append(f'{path}: Google {json.dumps(a, ensure_ascii=False)[:100]} ≠ сервер {json.dumps(b, ensure_ascii=False)[:100]}')


MAIL = re.compile(r'[^\s"@]+@[^\s"@]+\.[A-Za-z]{2,}')


def section(name, a, b):
    out = []; cmp(name, a, b, out)
    out = [MAIL.sub('•@•', x) for x in out]   # почты — никогда в журнал (журнал задачи GitHub открытый)
    diffs[name] = out
    print(time.strftime('%H:%M:%S'), name, 'расхождений', len(out), flush=True)


ow_g, ow_n = both({'action': 'owners'})
section('owners', ow_g, ow_n)
notes.append(f'людей с делами: {len(ACTIVE)}')

if MODE in ('otkrytye', 'vse'):
    probe = post(GAS, {'action': 'byTag', 'tag': 'zzzz_net_takogo'})
    notes.append(f"Google на byTag без входа: {json.dumps(probe, ensure_ascii=False)[:150]}")
    for a in ['vesti', 'okrecs', 'rating']:
        g, n = both({'action': a}); section(a, g, n)
    # person — все, кто есть в правках и «Людях» с владениями; Node отдаёт тот же список людей
    people = ACTIVE
    pa, pb = {}, {}
    for i in range(0, len(people), 20):
        g, n = both({'action': 'person', 'uids': people[i:i + 20]})
        pa.update(g.get('people') or {}); pb.update(n.get('people') or {})
    section('person', pa, pb)
    notes.append(f"person: людей {len(pa)}; с полем tag у Google — {sum(1 for p in pa.values() if 'tag' in p)}")

if MODE in ('zakrytye', 'vse'):
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request
    cr = service_account.IDTokenCredentials.from_service_account_file('/etc/janka/sa.json', target_audience='janka-sverka'); cr.refresh(Request())
    tok = cr.token
    g, n = both({'action': 'sverka', 'idToken': tok, 'what': 'admin'})
    if not g.get('ok'):
        notes.append(f"закрытая часть: Google ответил {json.dumps(g, ensure_ascii=False)[:160]} (служебное действие sverka ещё не вставлено?); сервер: ok={n.get('ok')} {n.get('err', '')}")
    else:
        for x in (g, n): x['people'] = {p['uid'] + '|' + p['last']: p for p in x.get('people', [])}
        section('admin', g, n)
        lst = ACTIVE
        ma, mb = {}, {}
        for i in range(0, len(lst), 200):
            g, n = both({'action': 'sverka', 'idToken': tok, 'what': 'me', 'uids': lst[i:i + 200]})
            ma.update(g.get('res') or {}); mb.update(n.get('res') or {})
        section('me', ma, mb)
        for w in ['queue', 'appoint']:
            g, n = both({'action': 'sverka', 'idToken': tok, 'what': w, 'uids': lst})
            section(w, {k: v for k, v in (g.get('res') or {}).items() if v.get('ok')}, {k: v for k, v in (n.get('res') or {}).items() if v.get('ok')})
        notes.append(f'me: людей {len(ma)}')

rep = {'zametki': notes, 'itog': {k: len(v) for k, v in diffs.items()}, 'podrobno': {k: v[:200] for k, v in diffs.items()}}
json.dump(rep, open('/srv/janka/sverka-gas.json', 'w'), ensure_ascii=False, indent=1)
for x in notes: print('•', x)
for k, v in diffs.items():
    print(f'{k}: расхождений {len(v)}')
    for d in v[:20]: print('   ', d)
