#!/usr/bin/env python3
"""Ночная копия закрытых данных «Янки» роботом-читателем Google (служебный аккаунт janka-server).

  • таблица «Янка — правки посетителей» (люди, гроши, владения, правки, вести…) — xlsx со всеми листами;
  • Firestore: воспоминания (stories), письма (letters), права дедичей (dedichy) — JSON;
  • список аккаунтов Firebase Authentication (UID, имя, почта, даты) — JSON.

Ключ робота — /etc/janka/sa.json (кладёт задача GitHub из секрета GOOGLE_SA_KEY).
Результат — /srv/janka/backup/zakrytye/<дата>/ (только для владельца сервера; наружу уходит зашифрованным).
"""
import datetime as dt, json, os, sys, urllib.request, urllib.parse
from google.oauth2 import service_account
from google.auth.transport.requests import Request

KEY = '/etc/janka/sa.json'
PRAVKI = '1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g'
SCOPES = ['https://www.googleapis.com/auth/drive.readonly', 'https://www.googleapis.com/auth/datastore',
          'https://www.googleapis.com/auth/cloud-platform', 'https://www.googleapis.com/auth/firebase']
if not os.path.exists(KEY):
    print('нет ключа робота (/etc/janka/sa.json) — пропускаю закрытые данные'); sys.exit(0)
cred = service_account.Credentials.from_service_account_file(KEY, scopes=SCOPES); cred.refresh(Request())
PROJ = json.load(open(KEY))['project_id']
OUT = f"/srv/janka/backup/zakrytye/{dt.date.today().isoformat()}"; os.makedirs(OUT, exist_ok=True)
otchet, oshibki = {}, []


def get(url, data=None):
    rq = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None,
                                headers={'Authorization': 'Bearer ' + cred.token, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(rq, timeout=300) as r:
        return r.read()


# 1. таблица правок
try:
    b = get(f'https://www.googleapis.com/drive/v3/files/{PRAVKI}/export?mimeType=' +
            urllib.parse.quote('application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'))
    assert b[:2] == b'PK', 'не xlsx'
    open(f'{OUT}/pravki-posetitelej.xlsx', 'wb').write(b); otchet['таблица правок, байт'] = len(b)
except Exception as e:
    oshibki.append(f'таблица правок: {e}')

# 2. Firestore — все документы коллекций (постранично)
for col in ['stories', 'letters', 'dedichy', 'admins']:
    try:
        docs, tok = [], ''
        while True:
            url = f'https://firestore.googleapis.com/v1/projects/{PROJ}/databases/(default)/documents/{col}?pageSize=300' + (f'&pageToken={tok}' if tok else '')
            j = json.loads(get(url)); docs += j.get('documents', []); tok = j.get('nextPageToken')
            if not tok: break
        json.dump(docs, open(f'{OUT}/firestore-{col}.json', 'w'), ensure_ascii=False)
        otchet[f'firestore {col}'] = len(docs)
    except Exception as e:
        oshibki.append(f'firestore {col}: {e}')

# 3. аккаунты Firebase Authentication
try:
    users, tok = [], ''
    while True:
        url = f'https://identitytoolkit.googleapis.com/v1/projects/{PROJ}/accounts:batchGet?maxResults=1000' + (f'&nextPageToken={tok}' if tok else '')
        j = json.loads(get(url)); users += j.get('users', []); tok = j.get('nextPageToken')
        if not tok or not j.get('users'): break
    keep = ('localId', 'displayName', 'email', 'emailVerified', 'photoUrl', 'createdAt', 'lastLoginAt', 'disabled', 'providerUserInfo')
    json.dump([{k: u.get(k) for k in keep if k in u} for u in users], open(f'{OUT}/auth-akkaunty.json', 'w'), ensure_ascii=False)
    otchet['аккаунтов'] = len(users)
except Exception as e:
    oshibki.append(f'аккаунты: {e}')

os.system(f'chmod -R go-rwx {OUT}')
json.dump({'otchet': otchet, 'oshibki': oshibki}, open(f'{OUT}/otchet.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps({'otchet': otchet, 'oshibki': oshibki}, ensure_ascii=False))
