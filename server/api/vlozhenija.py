"""Вложения писем (06.12.2026, решение автора): Excel, Word и сжатые картинки в «Почте».
POST /api/vlozhenie  {token, op:'put', name, type, b64}  → {ok, id, name, type, size}
POST /api/vlozhenie  {token, op:'get', id}               → файл (только загрузившему и участникам письма с этим файлом)
Хранится в базе (таблица vlozhenija) — значит, и в ночных копиях. Ничего не удаляется."""
import base64, hashlib, re, secrets
import vhod as VH

MAX = 5 * 1024 * 1024               # 5 МБ на файл (решение автора 06.12.2026)
DAY_N, DAY_MB = 60, 150             # в сутки на человека
ID = re.compile(r'^[A-Za-z0-9]{20}$')
# тип по имени → MIME и проверка начала файла
TYPES = {
    'xlsx': ('application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', b'PK'),
    'xls': ('application/vnd.ms-excel', b'\xd0\xcf\x11\xe0'),
    'docx': ('application/vnd.openxmlformats-officedocument.wordprocessingml.document', b'PK'),
    'doc': ('application/msword', b'\xd0\xcf\x11\xe0'),
    'webp': ('image/webp', b'RIFF'),
    'jpg': ('image/jpeg', b'\xff\xd8\xff'),
    'jpeg': ('image/jpeg', b'\xff\xd8\xff'),
    'png': ('image/png', b'\x89PNG'),
}


def ext(name):
    m = re.search(r'\.([A-Za-z0-9]{2,5})$', name or '')
    return m.group(1).lower() if m else ''


def clean_name(name):
    n = re.sub(r'[\x00-\x1f/\\:*?"<>|]+', '_', str(name or '')).strip()[:120]
    return n or 'file'


def put(con, d):
    u = VH.check_user(d.get('token'))
    if not u: return {'ok': False, 'err': 'auth'}
    name = clean_name(d.get('name')); e = ext(name)
    if e not in TYPES: return {'ok': False, 'err': 'type'}
    try: raw = base64.b64decode(str(d.get('b64') or ''), validate=True)
    except Exception: return {'ok': False, 'err': 'data'}
    if not raw: return {'ok': False, 'err': 'data'}
    if len(raw) > MAX: return {'ok': False, 'err': 'big'}
    mime, magic = TYPES[e]
    if not raw.startswith(magic) or (e == 'webp' and raw[8:12] != b'WEBP'): return {'ok': False, 'err': 'type'}
    uid = u['localId']
    with con.cursor() as cur:
        cur.execute("SELECT count(*), coalesce(sum(razmer), 0) FROM vlozhenija WHERE uid = %s AND sozdan > now() - interval '1 day'", (uid,))
        n, sz = cur.fetchone()
        if n >= DAY_N or sz + len(raw) > DAY_MB * 1024 * 1024: return {'ok': False, 'err': 'limit'}
        fid = ''.join(secrets.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789') for _ in range(20))
        cur.execute("INSERT INTO vlozhenija (id, uid, imja, tip, razmer, sha, dannye) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    (fid, uid, name, mime, len(raw), hashlib.sha256(raw).hexdigest(), raw))
    con.commit()
    return {'ok': True, 'id': fid, 'name': name, 'type': mime, 'size': len(raw)}


def get(con, d):
    u = VH.check_user(d.get('token'))
    if not u: return {'ok': False, 'err': 'auth'}
    fid = str(d.get('id') or '')
    if not ID.match(fid): return {'ok': False, 'err': 'data'}
    uid = u['localId']
    with con.cursor() as cur:
        cur.execute("SELECT uid, imja, tip, dannye FROM vlozhenija WHERE id = %s AND udalen IS NULL", (fid,))
        r = cur.fetchone()
        if not r: return {'ok': False, 'err': 'nofile'}
        if r[0] != uid:
            cur.execute("""SELECT 1 FROM fs_docs WHERE kol = 'letters' AND udalen IS NULL
                             AND dannye->'files' @> %s::jsonb AND (dannye->>'fromUid' = %s OR dannye->>'toUid' = %s) LIMIT 1""",
                        ('[{"id": "%s"}]' % fid, uid, uid))
            if not cur.fetchone(): return {'ok': False, 'err': 'forbidden'}
    return {'file': bytes(r[3]), 'name': r[1], 'type': r[2]}


def owner_of(con, ids):
    """для правил писем (fs.js): {id: uid} по списку id"""
    with con.cursor() as cur:
        cur.execute("SELECT id, uid FROM vlozhenija WHERE id = ANY(%s) AND udalen IS NULL", (list(ids),))
        return dict(cur.fetchall())
