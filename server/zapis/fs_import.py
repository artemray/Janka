#!/usr/bin/env python3
"""Перенос писем, воспоминаний и прав из Firestore в свою базу (fs_docs) — 03.12.2026.
Робот janka-server читает коллекции letters, stories, dedichy, admins целиком (Firestore REST) и записывает их в базу
теми же id; меняется только то, что изменилось (новая версия), исчезнувшее в Firestore помечается удалённым.
Повторяемо: в день переключения — последний прогон. Печатает только числа.
  fs_import.py [proba|zhivaja|obe] [novye]
  novye — после переключения: дописать только документы, которых в базе ещё нет (письма со старых страниц в Firestore),
          не трогая того, что уже поменял сервер. Удалённым помечается только перенесённое (kto = «перенос»)."""
import datetime as dt, json, subprocess, sys, urllib.request
from google.oauth2 import service_account
from google.auth.transport.requests import Request

LIVE = open('/etc/janka/db.env').read().split('=', 1)[1].strip()
DBS = {'zhivaja': LIVE, 'proba': LIVE.rsplit('/', 1)[0] + '/janka_proba'}
which = sys.argv[1] if len(sys.argv) > 1 else 'obe'
targets = [DBS[which]] if which in DBS else list(DBS.values())
NOVYE = 'novye' in sys.argv[2:]
cr = service_account.Credentials.from_service_account_file('/etc/janka/sa.json', scopes=['https://www.googleapis.com/auth/datastore']); cr.refresh(Request())
BASE = 'https://firestore.googleapis.com/v1/projects/janka-9fc86/databases/(default)/documents'


def from_rest(x):
    if not isinstance(x, dict): return None
    if 'stringValue' in x: return x['stringValue']
    if 'integerValue' in x: return int(x['integerValue'])
    if 'doubleValue' in x: return x['doubleValue']
    if 'booleanValue' in x: return x['booleanValue']
    if 'timestampValue' in x:
        t = dt.datetime.fromisoformat(x['timestampValue'].replace('Z', '+00:00'))
        return {'__ts': int(round(t.timestamp() * 1000))}
    if 'nullValue' in x: return None
    if 'arrayValue' in x: return [from_rest(v) for v in x['arrayValue'].get('values', [])]
    if 'mapValue' in x: return {k: from_rest(v) for k, v in x['mapValue'].get('fields', {}).items()}
    if 'referenceValue' in x: return x['referenceValue']
    if 'geoPointValue' in x: return x['geoPointValue']
    return None


def docs(col):
    out, tok = {}, ''
    while True:
        rq = urllib.request.Request(f'{BASE}/{col}?pageSize=300' + (f'&pageToken={tok}' if tok else ''), headers={'Authorization': 'Bearer ' + cr.token})
        j = json.loads(urllib.request.urlopen(rq, timeout=120).read())
        for d in j.get('documents', []): out[d['name'].rsplit('/', 1)[1]] = {k: from_rest(v) for k, v in d.get('fields', {}).items()}
        tok = j.get('nextPageToken', '')
        if not tok: return out


def lit(s): return "'" + str(s).replace("'", "''") + "'"


data = {c: docs(c) for c in ['letters', 'stories', 'dedichy', 'admins']}
for db in targets:
    subprocess.run(['psql', db, '-q', '-v', 'ON_ERROR_STOP=1', '-f', '/opt/janka/zapis/schema.sql'], check=True, capture_output=True)
    rep = []
    for col, ds in data.items():
        sql = ['BEGIN;']
        for i, d in ds.items():
            if NOVYE: sql.append(f"SELECT fs_zapisat({lit(col)}, {lit(i)}, {lit(json.dumps(d, ensure_ascii=False))}::jsonb, 'перенос') WHERE NOT EXISTS (SELECT 1 FROM fs_docs WHERE kol = {lit(col)} AND id = {lit(i)});")
            else: sql.append(f"SELECT fs_zapisat({lit(col)}, {lit(i)}, {lit(json.dumps(d, ensure_ascii=False))}::jsonb, 'перенос');")
        ids = ', '.join(lit(i) for i in ds) or "''"
        if not NOVYE: sql.append(f"SELECT fs_udalit(kol, id, 'перенос') FROM fs_docs WHERE kol = {lit(col)} AND udalen IS NULL AND kto = 'перенос' AND id NOT IN ({ids});")
        sql.append('COMMIT;')
        subprocess.run(['psql', db, '-q', '-v', 'ON_ERROR_STOP=1'], input='\n'.join(sql), text=True, check=True, capture_output=True)
        n = subprocess.run(['psql', db, '-XAt', '-c', f"SELECT count(*) FROM fs_docs WHERE kol = {lit(col)} AND udalen IS NULL"], capture_output=True, text=True).stdout.strip()
        rep.append(f'{col}: Firestore {len(ds)}, в базе {n}')
    print(('проба' if db.endswith('janka_proba') else 'живая база') + ' — ' + '; '.join(rep), flush=True)
