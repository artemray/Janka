#!/usr/bin/env python3
"""Разовая отладка репетиции: куда ушли правки (живая таблица или проба) и журнал сервера записи. Без почт и сумм."""
import subprocess
LIVE = open('/etc/janka/db.env').read().split('=', 1)[1].strip()
PROBA = LIVE.rsplit('/', 1)[0] + '/janka_proba'
P = "'1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g'"


def q(db, sql):
    r = subprocess.run(['psql', db, '-XAt', '-F', ' | ', '-c', sql], capture_output=True, text=True)
    return (r.stdout + r.stderr).strip()


for nm, db in [('живая база (зеркало Google)', LIVE), ('проба (сервер записи)', PROBA)]:
    print(f'== {nm}: правки с VIC-K-0046 / KJK-S-0101 / PGS-K-0149')
    print(q(db, f"SELECT nomer, dannye->>'Статус', dannye->>'Запись', dannye->>'Поле', left(dannye->>'Пометка', 50), dannye->>'Дата' FROM stroki WHERE istochnik={P} AND list='Правки' AND removed_at IS NULL AND dannye->>'Запись' IN ('VIC-K-0046','KJK-S-0101','PGS-K-0149') ORDER BY nomer"))
print('== журнал сервера записи (проба), за 3 часа, кроме выдуманных людей')
print(q(PROBA, "SELECT id, to_char(t AT TIME ZONE 'Europe/Belgrade','HH24:MI'), action, left(coalesce(uid,''),4), status, ms, (SELECT string_agg(x->>'list' || ' +' || (x->>'add') || ' ~' || (x->>'upd'), ', ') FROM jsonb_array_elements(izmeneno) x), otvet->>'ok', otvet->>'err' FROM zapis_zhurnal WHERE t > now() - interval '3 hours' AND coalesce(uid,'') NOT LIKE 'proba%' ORDER BY id DESC LIMIT 60"))
print('== письма и воспоминания в базе пробы, изменённые за 3 часа (кто — не выдуманный)')
print(q(PROBA, "SELECT kol, left(id,6), versija, to_char(izmenen AT TIME ZONE 'Europe/Belgrade','HH24:MI'), left(coalesce(kto,''),4), udalen IS NOT NULL FROM fs_docs WHERE izmenen > now() - interval '3 hours' AND coalesce(kto,'') NOT LIKE 'proba%' AND kto <> 'перенос' ORDER BY izmenen"))
print('== журнал Caddy: запросы к /api/gas за 3 часа (число)')
print(subprocess.run("sudo journalctl -u caddy --since '-3h' 2>/dev/null | grep -c '/api/gas' ; sudo journalctl -u janka-zapis --since '-3h' --no-pager 2>/dev/null | tail -5", shell=True, capture_output=True, text=True).stdout.strip())
print('== Firestore (живой) и своя база: письма и воспоминания за последние 3 часа')
import json, time, urllib.request
from google.oauth2 import service_account
from google.auth.transport.requests import Request
cr = service_account.Credentials.from_service_account_file('/etc/janka/sa.json', scopes=['https://www.googleapis.com/auth/datastore']); cr.refresh(Request())
B = 'https://firestore.googleapis.com/v1/projects/janka-9fc86/databases/(default)/documents'
for col, fld in [('letters', 'createdAt'), ('stories', 'createdAt'), ('stories', 'reviewedAt')]:
    n, fresh, tok = 0, 0, ''
    while True:
        j = json.loads(urllib.request.urlopen(urllib.request.Request(f'{B}/{col}?pageSize=300' + (f'&pageToken={tok}' if tok else ''), headers={'Authorization': 'Bearer ' + cr.token}), timeout=60).read())
        for d in j.get('documents', []):
            n += 1; ts = (d.get('fields', {}).get(fld) or {}).get('timestampValue', '')
            if ts and ts[:19] > time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(time.time() - 3 * 3600)): fresh += 1
        tok = j.get('nextPageToken', '')
        if not tok: break
    print(f'  Firestore {col}: всего {n}, с {fld} за 3 часа: {fresh}')
for db, nm in [(LIVE, 'живая база'), (PROBA, 'проба')]:
    print(f'  {nm}:', q(db, "SELECT string_agg(kol || ' ' || c, ', ') FROM (SELECT kol, count(*) c FROM fs_docs WHERE udalen IS NULL GROUP BY kol) x"))
    print(f'  {nm}, изменено за 3 часа:', q(db, "SELECT string_agg(kol || ' v' || versija || ' ' || left(coalesce(kto,''),4), ', ') FROM fs_docs WHERE izmenen > now() - interval '3 hours' AND kol <> 'dedichy'"))
