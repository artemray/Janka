#!/usr/bin/env python3
"""Синхронизация каждые 5 минут (03.12.2026): какие Google-таблицы сайта изменились (Drive API, modifiedTime,
робот-читатель) — те скачиваются целиком и переимпортируются в базу тем же импортом без потерь
(изменённые строки — новая версия, прежняя — в «versii»). Состояние — /srv/janka/sync.json.
"""
import datetime as dt, json, os, sys, tempfile, urllib.request
from google.oauth2 import service_account
from google.auth.transport.requests import Request
import psycopg
sys.path.insert(0, os.path.dirname(__file__))
import import_syroe as I

ST = '/srv/janka/sync.json'
# свежая копия репозитория сайта: указатель поиска (data/poisk/idx.json) и справочники обновляются при каждой выкладке
import subprocess
subprocess.run('git -C /srv/janka/repo fetch -q --depth=1 origin main && git -C /srv/janka/repo reset -q --hard origin/main', shell=True)
ids = [x.strip() for x in open('/opt/janka/backup/tablicy.txt') if x.strip()]
PRAVKI = '1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g'   # таблица правок (люди, гроши, владения) — закрытая, робот читает по доступу
ids.append(PRAVKI)
cred = service_account.Credentials.from_service_account_file('/etc/janka/sa.json', scopes=['https://www.googleapis.com/auth/drive.readonly']); cred.refresh(Request())
st = json.load(open(ST)) if os.path.exists(ST) else {'mod': {}}
mod, changed, err = st.get('mod', {}), [], []


def get(url):
    rq = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + cred.token})
    with urllib.request.urlopen(rq, timeout=120) as r: return r.read()


RABOTA = os.path.exists('/etc/janka/zapis-rezhim') and open('/etc/janka/zapis-rezhim').read().strip() == 'rabota'
if RABOTA: ids = []   # после переключения главная копия — база (пишет сервер записи); Google-таблицы — архив, не переимпортируются
for sid in ids:
    try:
        m = json.loads(get(f'https://www.googleapis.com/drive/v3/files/{sid}?fields=modifiedTime&supportsAllDrives=true'))['modifiedTime']
    except Exception as e:
        err.append(f'{sid}: {e}'); continue
    if mod.get(sid) == m: continue
    if sid not in mod and sid != PRAVKI:   # первый запуск — запоминаем время, данные уже в базе из ночного импорта
        mod[sid] = m; continue
    try:
        b = get(f'https://www.googleapis.com/drive/v3/files/{sid}/export?mimeType=application%2Fvnd.openxmlformats-officedocument.spreadsheetml.sheet')
        with tempfile.NamedTemporaryFile(suffix='.xlsx') as f:
            f.write(b); f.flush()
            with psycopg.connect(I.DB) as con, con.cursor() as cur:
                I.NOW = dt.datetime.now(dt.timezone.utc)
                rep = I.load(cur, sid, 'google', '', I.sheets_xlsx(f.name)); con.commit()
        mod[sid] = m; changed.append({sid: {k: v for k, v in rep.items() if v['novyh'] or v['izmeneno'] or v['ischezlo']}})
    except Exception as e:
        err.append(f'{sid}: {e}')

# новые и изменённые CSV репозитория (документы, загруженные пакетом: храм без таблицы, local) — в базу сразу,
# а не ночью; тогда и указатель поиска пересобирается в ближайшие 5 минут (первая загрузка на сервер, 03.12.2026)
import glob, time
t0 = st.get('repo_t') or (time.time() - 6 * 3600)   # первый запуск — то, что выложено за последние 6 часов
fl = [f for f in glob.glob('/srv/janka/repo/data/**/*.csv', recursive=True) if os.path.getmtime(f) > t0]   # git reset меняет время только у изменённых файлов
st['repo_t'] = time.time()
if fl:
    with psycopg.connect(I.DB) as con, con.cursor() as cur:
        I.NOW = dt.datetime.now(dt.timezone.utc)
        for f in fl:
            rel = os.path.relpath(f, '/srv/janka/repo')
            try: I.load(cur, rel, 'repo', '', I.sheets_csv(f)); con.commit()
            except Exception as e: con.rollback(); err.append(f'{rel}: {e}')
    changed.append({'repo': len(fl)})

last_chg = ''
if RABOTA:   # записи меняет сервер записи — указатель поиска пересобирается, когда строки в базе изменились
    with psycopg.connect(I.DB) as con, con.cursor() as cur:
        cur.execute("SELECT max(changed_at)::text FROM stroki WHERE istochnik <> %s", (PRAVKI,)); last_chg = cur.fetchone()[0] or ''
    if last_chg != st.get('stroki_changed', ''): changed.append({'baza': last_chg})
json.dump({'stroki_changed': last_chg or st.get('stroki_changed', ''), 'repo_t': st.get('repo_t'), 'mod': mod, 'proverka': dt.datetime.now(dt.timezone.utc).isoformat(), 'izmeneno': changed[-20:], 'oshibki': err[:20]}, open(ST + '.tmp', 'w'), ensure_ascii=False)
os.replace(ST + '.tmp', ST)
if changed or err: print(json.dumps({'izmeneno': changed, 'oshibki': err}, ensure_ascii=False))

# в базе что-то изменилось — пересобрать указатель поиска (по правилам сайта, из базы)
if any(PRAVKI not in c for c in changed) or not os.path.exists('/srv/janka/poisk/idx.json'):   # таблица правок на поиск не влияет
    r = subprocess.run(['/opt/janka/venv/bin/python', '/opt/janka/poisk/stroit.py'], capture_output=True, text=True, timeout=1800)
    print((r.stdout + r.stderr).strip()[-500:])
