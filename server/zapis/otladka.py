#!/usr/bin/env python3
"""Разовая отладка сверки: скарбовая книга (hist) людей из аргументов — Google и сервер рядом, плюс их строки «Операций» и «Доступа» в зеркале.
Без почт и без чужих данных в выводе: только даты, суммы и первые слова «за что»."""
import json, re, subprocess, sys, urllib.request
from google.oauth2 import service_account
from google.auth.transport.requests import Request

cfg = open('/srv/janka/repo/assets/js/firebase-config.js', encoding='utf-8').read()
GAS = re.search(r"JANKA_EDITS\s*=\s*'([^']+)'", cfg).group(1)
LIVE = open('/etc/janka/db.env').read().split('=', 1)[1].strip()
uids = sys.argv[1:]
PROBA = LIVE.rsplit('/', 1)[0] + '/janka_proba'
if uids[:1] == ['knjaz']:   # великий князь — UID берём из «Людей», в репозиторий не пишем
    uids = subprocess.run(['psql', LIVE, '-XAt', '-c', "SELECT dannye->>'UID' FROM stroki WHERE istochnik='1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g' AND list='Люди' AND removed_at IS NULL AND trim(dannye->>'Сословие') IN ('великий князь','князь','составитель') LIMIT 1"], capture_output=True, text=True).stdout.split()
    print('== журнал пробы за 2 часа (действие, статус, что записано, ответ)')
    print(subprocess.run(['psql', PROBA, '-XAt', '-F', ' | ', '-c', "SELECT id, to_char(t AT TIME ZONE 'Europe/Belgrade','HH24:MI'), action, CASE WHEN uid = ANY(ARRAY[" + ','.join("'" + u + "'" for u in uids) + "]) THEN 'князь' WHEN uid LIKE 'proba%' THEN 'проба' WHEN uid='' THEN '—' ELSE left(uid,4) END, status, ms, (SELECT string_agg(x->>'list' || ' +' || (x->>'add') || ' ~' || (x->>'upd'), ', ') FROM jsonb_array_elements(izmeneno) x), otvet->>'ok', otvet->>'err', left(zhurnal, 150) FROM zapis_zhurnal WHERE t > now() - interval '2 hours' AND coalesce(uid,'') NOT LIKE 'proba%' ORDER BY id"], capture_output=True, text=True).stdout)
cr = service_account.IDTokenCredentials.from_service_account_file('/etc/janka/sa.json', target_audience='janka-sverka'); cr.refresh(Request())


def post(url, p):
    rq = urllib.request.Request(url, data=json.dumps(p).encode(), headers={'Content-Type': 'text/plain;charset=utf-8'})
    return json.loads(urllib.request.urlopen(rq, timeout=300).read())


p = {'action': 'sverka', 'idToken': cr.token, 'what': 'me', 'uids': uids}

g, n = post(GAS, p).get('res', {}), post('http://127.0.0.1:8200/', p).get('res', {})
for u in uids:
    print('==', u[:4])
    a0, b0 = g.get(u) or {}, n.get(u) or {}
    for k in sorted(set(a0) | set(b0)):
        if k != 'hist' and a0.get(k) != b0.get(k): print(f'  {k}: Google {json.dumps(a0.get(k), ensure_ascii=False)[:150]} | сервер {json.dumps(b0.get(k), ensure_ascii=False)[:150]}')
    hg, hn = (g.get(u) or {}).get('hist', []), (n.get(u) or {}).get('hist', [])
    for i in range(max(len(hg), len(hn))):
        a = hg[i] if i < len(hg) else {}; b = hn[i] if i < len(hn) else {}
        f = lambda h: f"{h.get('date', '')} {h.get('coins', '')} {str(h.get('why', ''))[:28]}"
        print(f"  {i:2} G: {f(a):48} | S: {f(b)}{'' if a == b else '   ≠'}")
    for lst, col in [('Операции', 'Дата'), ('Доступ', 'Дата')]:
        sql = f"""SELECT nomer, dannye->>'{col}', dannye->>'Гроши', left(coalesce(dannye->>'За что', dannye->>'Что', ''), 28) FROM stroki
                 WHERE istochnik='1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g' AND list='{lst}' AND removed_at IS NULL AND dannye->>'UID' = '{u}' ORDER BY nomer"""
        out = subprocess.run(['psql', LIVE, '-XAt', '-F', ' | ', '-c', sql], capture_output=True, text=True).stdout.strip()
        if out: print(f'  зеркало «{lst}»:'); print('   ', out.replace('\n', '\n    '))
