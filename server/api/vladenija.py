"""Владельцы мест и храмов из базы (03.12.2026, этап Э3) — перенос owners() из Apps Script (tools/pravki-apps-script.gs) 1:1:
дедичи, калятары, державцы, старосты, правки названий и точек мест, новые места, состав приходов и волостей.
Источник — зеркало таблицы «Янка — правки посетителей» в базе (обновляется каждые 5 минут).
Пока это только чтение: записывает по-прежнему Apps Script в таблицу.
"""
import datetime as dt, json, os, re, time
from zoneinfo import ZoneInfo
TZ = ZoneInfo('America/Los_Angeles')   # часовой пояс таблицы правок (время в «Вестях» — тихоокеанское)
import psycopg

PRAVKI = '1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g'
GK = 'великий князь'
PF = {'ru': 'название ru', 'be': 'название be', 'en': 'название en', 'pt': 'точка', 'merge': 'объединить', 'link': 'привязка'}
_cache = {'t': 0, 'v': None}
_os = {'mt': 0, 'v': {}}
REPO = os.environ.get('JANKA_REPO', '/srv/janka/repo')


def osm_site():
    """узлы OSM, ставшие местами сайта (data/mesta-vybor.json, поле s): {osm: id места} — одна деревня, один адрес (04.12.2026)"""
    f = os.path.join(REPO, 'data/mesta-vybor.json')
    try:
        mt = os.path.getmtime(f)
        if mt != _os['mt']: _os['v'] = json.load(open(f, encoding='utf-8')).get('s') or {}; _os['mt'] = mt
    except Exception: pass
    return _os['v']


def S(v):
    if v is None: return ''
    if isinstance(v, float) and v.is_integer(): v = int(v)
    return str(v)


def norm_rank(v):
    v = S(v).strip()
    if v in (GK, 'князь', 'составитель'): return GK
    if v in ('староста', 'державца'): return v
    if v in ('шляхтич', 'доверенный'): return 'шляхтич'
    return 'крестьянин'


def sheet(cur, name):
    """строки листа как массивы по порядку колонок (как getValues().slice(1) — без пустых строк)"""
    cur.execute("SELECT kolonki FROM listy WHERE istochnik=%s AND list=%s", (PRAVKI, name))
    r = cur.fetchone()
    if not r: return None
    cols = r[0]
    cur.execute("SELECT dannye FROM stroki WHERE istochnik=%s AND list=%s AND removed_at IS NULL ORDER BY nomer", (PRAVKI, name))
    return [[d.get(c, '') for c in cols] + [''] * 30 for (d,) in cur.fetchall()]


def num(x):
    try:
        f = float(S(x).strip())
        return f if f == f and abs(f) != float('inf') else None
    except ValueError:
        return None


def build(db):
    with psycopg.connect(db) as con, con.cursor() as cur:
        L = sheet(cur, 'Люди') or []
        E = sheet(cur, 'Правки') or []
        M = sheet(cur, 'Места')
        N = sheet(cur, 'Новые места')
        SP = sheet(cur, 'Состав приходов')
        SV = sheet(cur, 'Состав волостей')
        V = sheet(cur, 'Воспоминания')
    # новые места (newPlaces)
    by, osm = {}, {}
    for r in N or []:
        o, v = re.sub('^o:', '', S(r[1])), re.sub('^v:', '', S(r[2]))
        if (o and not re.fullmatch(r'\d+', o)) or not re.fullmatch('[a-z0-9-]+', v): continue
        by[v] = {'osm': o, 'ru': S(r[3]), 'be': S(r[4]), 'en': S(r[5]), 'lat': num(r[6]) or None, 'lng': num(r[7]) or None, 'why': S(r[10])}
        if o: osm[o] = v
        st = osm_site().get(o) if o else None
        if st and st != v: by[v]['merge'] = 'v:' + st   # узел OSM потом стал местом сайта — двойник (04.12.2026)
    OS = osm_site()
    def toV(t):   # как toV в Apps Script: o: места сайта и двойники — адресом места сайта
        t = S(t); m = re.fullmatch(r'o:(\d+)', t)
        if m:
            if OS.get(m.group(1)): return 'v:' + OS[m.group(1)]
            v = osm.get(m.group(1)); return toV('v:' + v) if v else t
        m = re.fullmatch(r'v:([a-z0-9-]+)', t); n = by.get(m.group(1)) if m else None
        return n['merge'] if n and n.get('merge') else t
    # принятые правки (acceptedBy через editGroups)
    groups, order = {}, []
    for r in E:
        k = '|'.join([S(r[0]), S(r[3]), S(r[11])])
        if k not in groups: groups[k] = []; order.append(k)
        groups[k].append(r)
    acc = {}
    for k in order:
        st = [S(r[1]).strip() or 'новая' for r in groups[k]]
        s = 'внесено' if 'внесено' in st else 'новая' if ('новая' in st or 'внести' in st) else 'сомнительно' if 'сомнительно' in st else 'отклонено'
        if s == 'внесено':
            g = next((r for r in groups[k] if S(r[1]).strip() == 'внесено'), groups[k][0]); u = S(g[11])
            acc[u] = acc.get(u, 0) + 1
    # люди и владения
    o, kal, people = {}, {}, {}
    for r in L:
        st = norm_rank(r[5])
        if st == 'крестьянин': continue
        uid = S(r[0]); ls = [toV(x.strip()) for x in S(r[6]).split(',') if x.strip()]
        if not ls: continue
        for t in ls:
            o.setdefault(t, uid)
            if t[0] == 'p': kal.setdefault(t, []).append(uid)
        since = ''
        if re.match(r'\d{4}-\d\d-\d\d', S(r[3])):   # как Utilities.formatDate(дата, 'GMT', 'yyyy-MM-dd'): время таблицы → Гринвич
            try: since = dt.datetime.fromisoformat(S(r[3])).replace(tzinfo=TZ).astimezone(dt.timezone.utc).strftime('%Y-%m-%d')
            except ValueError: since = S(r[3])[:10]
        people[uid] = {'name': S(r[1])[:80], 'rank': st, 'sex': S(r[7]), 'lands': ls, 'accepted': acc.get(uid, 0), 'since': since}
    gk = next((S(r[0]) for r in L if norm_rank(r[5]) == GK), '')
    # правки названий и точек (placesMap)
    live = lambda r: S(r[7]).strip() not in ('новая', 'отклонено')
    places = {}
    for r in M or []:
        t, f, v = S(r[1]), S(r[2]), S(r[4])
        if not t or not live(r): continue
        e = places.setdefault(t, {})
        if f == PF['pt']:
            xs = [num(x) for x in v.split(',')]
            if len(xs) == 2 and all(x is not None for x in xs): e['lat'], e['lng'] = xs
            else: e.pop('lat', None); e.pop('lng', None)
        elif f == PF['merge']:
            if re.fullmatch('v:[a-z0-9-]+', v) and v != t: e['merge'] = v
            else: e.pop('merge', None)
        else:
            for k, name in PF.items():
                if name == f: e[k] = v
    # места OSM на карте (osmList)
    os_ = {}   # порядок — как Object.keys в Apps Script: владения, «Места», «Воспоминания»
    for t in o:
        if re.fullmatch(r'o:\d+', t): os_[t] = 1
    for r in M or []:
        if re.fullmatch(r'o:\d+', S(r[1])) and live(r): os_[S(r[1])] = 1
    for r in V or []:
        if re.fullmatch(r'o:\d+', S(r[2])) and S(r[3]).strip() == 'подтверждено': os_[S(r[2])] = 1
    # состав приходов (sostavMap)
    last = {}
    for r in SP or []:
        p, t = S(r[1]), toV(S(r[3]))
        if p and t: last[p + '|' + t] = [S(r[2]).strip(), S(r[4])]
    sostav = {}
    for k, (op, nm) in last.items():
        p, t = k.split('|', 1); e = sostav.setdefault(p, {'add': {}, 'del': []})
        if op == 'убрана': e['del'].append(t)
        else: e['add'][t] = nm
    # состав волостей (volostMap)
    lastv, okv = {}, {}
    for i, r in enumerate(SV or []):
        w, t = re.sub('^w:', '', S(r[1])), toV(S(r[3]))
        if not (w and t): continue
        if S(r[2]).strip() == 'проверена': okv[t] = w; continue   # «Верно» не меняет состав (04.12.2026)
        lastv[w + '|' + t] = [i, S(r[2]).strip(), S(r[4])]
    vol = {'add': {}, 'del': {}, 'names': {}, 'ok': okv}
    for k in sorted(lastv, key=lambda k: lastv[k][0]):
        w, t = k.split('|', 1); _, op, nm = lastv[k]
        if op == 'убрана':
            if vol['add'].get(t) == w: del vol['add'][t]
            vol['del'][t] = w
        else:
            vol['add'][t] = w
            if vol['del'].get(t) == w: del vol['del'][t]
            if nm: vol['names'][t] = nm
    os_ = {t: 1 for t in os_ if not OS.get(t[2:])}   # узел, ставший местом сайта, отдельной точкой не выводится
    return {'ok': True, 'owners': o, 'kal': kal, 'people': people, 'places': places, 'osm': list(os_), 'newp': by,
            'gk': gk, 'sostav': sostav, 'volosti': vol, 'src': 'база'}


def get(db, ttl=600):
    """пересчёт, как только таблица правок в базе изменилась (сервер записи пишет — новое место, владение видно сразу), иначе раз в 10 мин"""
    with psycopg.connect(db) as con, con.cursor() as cur:
        cur.execute("SELECT max(imported_at) FROM listy WHERE istochnik=%s", (PRAVKI,)); ver = cur.fetchone()[0]
    if _cache['v'] is None or _cache.get('ver') != ver or time.time() - _cache['t'] > ttl:
        _cache['v'] = build(db); _cache['t'] = time.time(); _cache['ver'] = ver
    return _cache['v']
