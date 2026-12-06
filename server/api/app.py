"""API «Янки», шаг Э2 (03.12.2026): листы таблиц из базы — в том же виде, что gviz Google
(CSV, первая строка — заголовки, все поля в кавычках). Сайт спрашивает сначала здесь, при ошибке — Google.

GET /api/list?id=<таблица>&list=<лист>[&where=<буква> = '<значение>']  → CSV
GET /api/zdorove                                                     → состояние базы и синхронизации
"""
import csv, io, json, os, re
import psycopg
from psycopg_pool import ConnectionPool
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.gzip import GZipMiddleware
from starlette.responses import JSONResponse, Response
from starlette.routing import Route
from starlette.concurrency import run_in_threadpool
import poisk as PS

DB = open('/etc/janka/db.env').read().split('=', 1)[1].strip()
try:   # после перезапуска базы — новое соединение, а не ошибка 500 (04.12.2026; check — с psycopg_pool 3.2)
    pool = ConnectionPool(DB, min_size=1, max_size=8, open=True, check=ConnectionPool.check_connection)
except (TypeError, AttributeError):
    pool = ConnectionPool(DB, min_size=1, max_size=8, open=True)
# наружу — только открытые таблицы сайта (список server/backup/tablicy.txt); таблица правок (почты людей) — никогда
OPEN = {x.strip() for x in open('/opt/janka/backup/tablicy.txt') if x.strip()}
import vladenija as VL
import zapis as ZP
import vhod as VH
WHERE = re.compile(r"^\s*([A-Z]{1,2})\s*=\s*'((?:[^']|'')*)'\s*$")


def col_index(letters):
    n = 0
    for ch in letters: n = n * 26 + (ord(ch) - 64)
    return n - 1


async def sheet(request):
    q = request.query_params
    sid, lst, where = q.get('id', ''), q.get('list', ''), q.get('where', '')
    if not re.fullmatch(r'[A-Za-z0-9_-]{20,60}', sid) or not lst:
        return Response('bad request', status_code=400)
    if sid not in OPEN:
        return Response('not found', status_code=404)
    with pool.connection() as con, con.cursor() as cur:
        cur.execute("SELECT kolonki FROM listy WHERE istochnik=%s AND list=%s", (sid, lst))
        r = cur.fetchone()
        if not r: return Response('not found', status_code=404)
        cols = r[0]
        cur.execute("SELECT dannye FROM stroki WHERE istochnik=%s AND list=%s AND removed_at IS NULL ORDER BY nomer", (sid, lst))
        rows = [[d.get(c, '') for c in cols] for (d,) in cur.fetchall()]
    if where:
        m = WHERE.match(where)
        if not m: return Response('bad where', status_code=400)
        i, val = col_index(m.group(1)), m.group(2).replace("''", "'")
        rows = [x for x in rows if i < len(x) and x[i] == val]
    buf = io.StringIO(); w = csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator='\n')
    w.writerow(cols); w.writerows(rows)
    return Response(buf.getvalue(), media_type='text/csv; charset=utf-8', headers={'Cache-Control': 'no-store'})


async def zdorove(request):
    with pool.connection() as con, con.cursor() as cur:
        cur.execute("SELECT count(*) FROM stroki WHERE removed_at IS NULL"); n = cur.fetchone()[0]
        cur.execute("SELECT max(imported_at) FROM istochniki"); last = cur.fetchone()[0]
    s = {}
    if os.path.exists('/srv/janka/sync.json'): s = json.load(open('/srv/janka/sync.json'))
    return JSONResponse({'strok': n, 'poslednij_import': last.isoformat() if last else None, 'sinhronizacija': s})


async def poisk(request):
    q = request.query_params
    try: page, per = max(0, int(q.get('page', 0))), min(200, max(1, int(q.get('per', 50))))
    except ValueError: return Response('bad request', status_code=400)
    sens = q.get('sens', 'all') if q.get('sens') in ('exact', 'pre', 'all') else 'all'
    res = await run_in_threadpool(PS.get().search, q.get('q', '')[:200], q.get('pl', '')[:200], q.get('g', ''), q.get('u', ''), sens, page, per)
    return JSONResponse(res, headers={'Cache-Control': 'no-store'})


async def vladenija(request):
    return JSONResponse(await run_in_threadpool(VL.get, DB), headers={'Cache-Control': 'no-store'})


READ_OPEN = {'person', 'vesti', 'okrecs', 'rating', 'owners'}
READ_AUTH = {'me', 'queue', 'appointInfo', 'admin'}


def janka_do(d):
    """действия Apps Script (пока только чтение) — тот же протокол: {action, token, …} → JSON"""
    a = d.get('action') or 'edit'
    if a == 'owners': return VL.get(DB)
    Z = ZP.z(DB)
    if a == 'person': return Z.person(d)
    if a == 'vesti': return Z.vesti()
    if a == 'okrecs': return Z.okrecs()
    if a == 'rating': return Z.rating()
    u = VH.check_user(d.get('token'))
    if not u: return {'ok': False, 'err': 'auth'}
    uid = u['localId']
    if a == 'me': return Z.me(uid)
    if a == 'queue': return Z.queue(uid)
    if a == 'appointInfo': return Z.appoint_info(uid)
    if a == 'admin':
        if Z.rank(uid) != ZP.GK: return {'ok': False, 'err': 'forbidden'}
        return Z.admin()
    return {'ok': False, 'err': 'action', 'msg': 'на сервере пока только чтение'}


async def janka(request):
    try:
        b = await request.body()
        if len(b) > 200000: return JSONResponse({'ok': False, 'err': 'data'}, status_code=413)
        d = json.loads(b or b'{}')
        if not isinstance(d, dict): raise ValueError
    except ValueError:
        return JSONResponse({'ok': False, 'err': 'data'}, status_code=400)
    try:
        res = await run_in_threadpool(janka_do, d)
    except Exception as e:
        res = {'ok': False, 'err': 'server', 'msg': str(e)[:300]}
    return JSONResponse(res, headers={'Cache-Control': 'no-store'})


def tablica_do(d):
    """платная таблица (05.12.2026): файл или {ok:false, err}"""
    import tablica as TB
    with pool.connection() as con:
        return TB.get(con, d, ZP.z(DB))


async def tablica(request):
    try:
        b = await request.body()
        if len(b) > 20000: return JSONResponse({'ok': False, 'err': 'data'}, status_code=413)
        d = json.loads(b or b'{}')
        if not isinstance(d, dict): raise ValueError
    except ValueError:
        return JSONResponse({'ok': False, 'err': 'data'}, status_code=400)
    try:
        res = await run_in_threadpool(tablica_do, d)
    except Exception as e:
        res = {'ok': False, 'err': 'server', 'msg': str(e)[:300]}
    if 'file' not in res: return JSONResponse(res, headers={'Cache-Control': 'no-store'})
    from urllib.parse import quote
    return Response(res['file'], media_type=res['type'], headers={'Cache-Control': 'no-store', 'Content-Disposition': f"attachment; filename*=UTF-8''{quote(res['name'])}"})


# ---------- записи сайта (CSV) — только с сервера (05.12.2026, задача «скрыть копии записей», шаги 1–2) ----------
# GET /api/csv?f=data/…/x.csv&v=<версия сайта>. Пока всем (JANKA_OPEN); проверка доступа — потом, здесь.
# Копия репозитория /srv/janka/repo обновляется раз в 5 минут; новая версия сайта (v) — сразу (не чаще раза в 20 с).
import subprocess, threading, time
from starlette.responses import FileResponse
CSV_OK = re.compile(r'^data/[A-Za-z0-9_./-]+\.csv$')
_rf = {'v': '', 't': 0.0}
_rf_lock = threading.Lock()


def repo_fresh(v):
    if not v or v == _rf['v'] or time.time() - _rf['t'] < 20: return
    with _rf_lock:
        if v == _rf['v'] or time.time() - _rf['t'] < 20: return
        _rf['t'] = time.time()
        r = subprocess.run('git -C /srv/janka/repo fetch -q --depth=1 origin main && git -C /srv/janka/repo reset -q --hard origin/main', shell=True, timeout=60)
        if r.returncode == 0: _rf['v'] = v


async def csv_file(request):
    f = request.query_params.get('f', ''); v = request.query_params.get('v', '')[:40]
    if not CSV_OK.match(f) or '..' in f: return JSONResponse({'ok': False, 'err': 'data'}, status_code=400)
    try: await run_in_threadpool(repo_fresh, v)
    except Exception: pass
    p = os.path.realpath(os.path.join('/srv/janka/repo', f))
    if not p.startswith('/srv/janka/repo/data/') or not os.path.isfile(p): return JSONResponse({'ok': False, 'err': 'nofile'}, status_code=404)
    return FileResponse(p, media_type='text/csv; charset=utf-8', headers={'Cache-Control': 'no-cache'})


# ---------- достижения людей для «Управления» (05.12.2026): флажки flagi/<UID> → показанные ачивки «a:<id>» ----------
def nagrady_do(d):
    u = VH.check_user(d.get('token'))
    if not u: return {'ok': False, 'err': 'auth'}
    if ZP.z(DB).rank(u['localId']) != ZP.GK: return {'ok': False, 'err': 'forbidden'}
    with pool.connection() as con, con.cursor() as cur:
        cur.execute("SELECT id, dannye->'list' FROM fs_docs WHERE kol = 'flagi' AND udalen IS NULL")
        out = {}
        for uid, ls in cur.fetchall():
            a = [x[2:] for x in (ls or []) if isinstance(x, str) and x.startswith('a:')]
            if a: out[uid] = a
    return {'ok': True, 'nagrady': out}


async def nagrady(request):
    try: d = json.loads(await request.body() or b'{}')
    except ValueError: return JSONResponse({'ok': False, 'err': 'data'}, status_code=400)
    try: res = await run_in_threadpool(nagrady_do, d)
    except Exception as e: res = {'ok': False, 'err': 'server', 'msg': str(e)[:200]}
    return JSONResponse(res, headers={'Cache-Control': 'no-store'})


# ---------- вложения писем (06.12.2026): Excel, Word, сжатые картинки — server/api/vlozhenija.py ----------
def vlozhenie_do(d):
    import vlozhenija as VZ
    with pool.connection() as con:
        if d.get('op') == 'put': return VZ.put(con, d)
        if d.get('op') == 'get': return VZ.get(con, d)
    return {'ok': False, 'err': 'data'}


async def vlozhenie(request):
    try:
        b = await request.body()
        if len(b) > 7500000: return JSONResponse({'ok': False, 'err': 'big'}, status_code=413)
        d = json.loads(b or b'{}')
        if not isinstance(d, dict): raise ValueError
    except ValueError:
        return JSONResponse({'ok': False, 'err': 'data'}, status_code=400)
    try: res = await run_in_threadpool(vlozhenie_do, d)
    except Exception as e: res = {'ok': False, 'err': 'server', 'msg': str(e)[:200]}
    if 'file' not in res: return JSONResponse(res, headers={'Cache-Control': 'no-store'})
    from urllib.parse import quote
    return Response(res['file'], media_type=res['type'], headers={'Cache-Control': 'private, no-store', 'X-Content-Type-Options': 'nosniff',
                    'Content-Disposition': f"attachment; filename*=UTF-8''{quote(res['name'])}"})


async def poisk_geo(request):
    return JSONResponse(await run_in_threadpool(PS.geo), headers={'Cache-Control': 'no-store'})


app = Starlette(routes=[Route('/api/list', sheet), Route('/api/zdorove', zdorove), Route('/api/poisk', poisk), Route('/api/poisk/geo', poisk_geo), Route('/api/vladenija', vladenija), Route('/api/vlozhenie', vlozhenie, methods=['POST']), Route('/api/tablica', tablica, methods=['POST']), Route('/api/csv', csv_file), Route('/api/nagrady', nagrady, methods=['POST']), Route('/api/janka', janka, methods=['POST'])],
                middleware=[Middleware(GZipMiddleware, minimum_size=2000), Middleware(CORSMiddleware, allow_origins=['https://jankaby.com', 'https://www.jankaby.com', 'https://artemray.github.io', 'http://localhost:8765'], allow_methods=['GET', 'POST'])])
