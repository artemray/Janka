"""Поиск по записям на сервере (03.12.2026) — та же логика, что в assets/js/poisk.js и common.js
(norm, words, lev, makeMatcher, levelOf, группы 0–3), чтобы выдача не изменилась.

Указатель — тот же data/poisk/idx.json из репозитория (/srv/janka/repo); перечитывается, когда файл обновился.
Строки отдаются в формате указателя (массив), их вид (ссылка, название места, тип) собирает сайт, как раньше.
"""
import json, os, re, threading, unicodedata
from bisect import bisect_left
from rapidfuzz.distance import Levenshtein

REPO = '/srv/janka/repo'
IDX_DB = '/srv/janka/poisk/idx.json'   # из базы (server/poisk/stroit.py) — главный
IDX_REPO = f'{REPO}/data/poisk/idx.json'   # из репозитория — запасной
IDX = IDX_DB if os.path.exists(IDX_DB) else IDX_REPO
CYR = {'а': 'a', 'б': 'b', 'в': 'v', 'г': 'h', 'ґ': 'g', 'д': 'd', 'е': 'e', 'ё': 'e', 'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'i', 'і': 'i', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u', 'ў': 'u', 'ф': 'f', 'х': 'ch', 'ц': 'c', 'ч': 'ch', 'ш': 'sh', 'щ': 'shch', 'ъ': '', 'ы': 'i', 'ь': '', 'э': 'e', 'ю': 'iu', 'я': 'ia', 'ѣ': 'e'}
CYR_RE = re.compile('[а-яёіўґѣ]')
COMB = re.compile('[̀-ͯ]')
SPLIT = re.compile('[^a-z0-9]+')


def norm(s):
    s = CYR_RE.sub(lambda m: CYR.get(m.group(0), m.group(0)), str(s).lower())
    s = s.replace('ł', 'l'); s = re.sub('rz|ż|ź', 'zh', s); s = s.replace('sz', 'sh').replace('cz', 'ch')
    s = COMB.sub('', unicodedata.normalize('NFD', s))
    return s.replace('w', 'v').replace('g', 'h').replace('j', 'i').replace('y', 'i').replace('x', 'ks')


def words(s):
    return [w for w in SPLIT.split(norm(s)) if len(w) > 1]


def lev_ok(w, q):
    """как в JS: (q.length > 3 && lev(w, q) <= (q.length > 6 ? 2 : 1)); lev = 9 при разнице длин > 2"""
    if len(q) <= 3 or abs(len(w) - len(q)) > 2: return False
    k = 2 if len(q) > 6 else 1
    return Levenshtein.distance(w, q, score_cutoff=k) <= k


def join_alt(a):
    return ' '.join(a) if isinstance(a, list) else ('' if a is None else ','.join(a) if isinstance(a, tuple) else str(a))


class Index:
    def __init__(self):
        self.mtime = None; self.lock = threading.Lock(); self.load()

    def fresh(self):
        global IDX
        if IDX != IDX_DB and os.path.exists(IDX_DB): IDX = IDX_DB; self.mtime = None
        try:
            if os.path.getmtime(IDX) != self.mtime:
                with self.lock:
                    if os.path.getmtime(IDX) != self.mtime: self.load()
        except FileNotFoundError:
            pass

    def load(self):
        mt = os.path.getmtime(IDX)
        X = json.load(open(IDX, encoding='utf-8')); X['_src'] = 'база' if IDX == IDX_DB else 'репозиторий'
        places = json.load(open(f'{REPO}/data/places.json', encoding='utf-8'))
        try: vills = json.load(open(f'{REPO}/data/villages.json', encoding='utf-8'))
        except Exception: vills = []
        U = json.load(open(f'{REPO}/data/uezd-map.json', encoding='utf-8'))
        pw = {}
        for x in places: pw['p:' + x['id']] = words(' '.join([x['name'].get('ru', ''), x['name'].get('be', ''), x['name'].get('en', ''), join_alt(x.get('alt'))]))
        for x in vills: pw['v:' + x['id']] = words(' '.join([x['name'].get('ru', ''), x['name'].get('be', ''), x['name'].get('en', ''), join_alt(x.get('alt'))]))
        P, R = X['P'], X['R']
        n = len(R)
        inv_m, inv_2, inv_l = {}, {}, {}
        uz, gub = [''] * n, [''] * n
        gubOf = lambda u: (U['u'].get(u, {}).get('gub') or {}).get('ru', '')
        for i, r in enumerate(R):
            ref = P[r[2]] if r[2] < len(P) else ''
            for w in set(r[9].split()) if r[9] else (): inv_m.setdefault(w, []).append(i)
            for w in set(r[12].split()) if len(r) > 12 and r[12] else (): inv_2.setdefault(w, []).append(i)
            for w in set((r[10].split() if r[10] else []) + pw.get(ref, [])): inv_l.setdefault(w, []).append(i)
            if ref[:2] in ('p:', 'v:'):
                u = U['m'].get(ref, ''); uz[i] = u; gub[i] = gubOf(u) if u else ''
        geo = {'g': {}, 'u': {}}
        for i in range(n):
            if uz[i]:
                geo['u'][uz[i]] = geo['u'].get(uz[i], 0) + 1
                if gub[i]: geo['g'][gub[i]] = geo['g'].get(gub[i], 0) + 1
        self.X, self.R, self.n = X, R, n
        self.inv_m, self.inv_2, self.inv_l = inv_m, inv_2, inv_l
        self.vm = sorted(set(inv_m) | set(inv_2)); self.vl = sorted(inv_l)
        self.uz, self.gub, self.geo, self.gubOf = uz, gub, geo, gubOf
        self.mtime = mt

    def cand(self, q, vocab, fuzzy_contains=True):
        """слово словаря → уровень: 0 — совпало, 1 — начинается с q, 2 — содержит q или похоже (опечатка)"""
        out = {}
        i = bisect_left(vocab, q)
        while i < len(vocab) and vocab[i].startswith(q):
            out[vocab[i]] = 0 if vocab[i] == q else 1; i += 1
        for w in vocab:
            if w in out: continue
            if (fuzzy_contains and q in w) or lev_ok(w, q): out[w] = 2
        return out

    def search(self, q, pl, g, u, sens, page, per):
        self.fresh()
        qt, pt = words(q), words(pl)
        n = self.n
        keep = None
        if pt:   # makeMatcher по словам места строки (+ название храма/места)
            for t in pt:
                s = set()
                for w in self.cand(t, self.vl):
                    s.update(self.inv_l[w])
                keep = s if keep is None else keep & s
                if not keep: break
            keep = keep or set()
        if g or u:
            ok = lambda i: (not u or self.uz[i] == u) and (not g or self.gub[i] == g)
            keep = {i for i in (keep if keep is not None else range(n)) if ok(i)}
        groups = [[], [], [], []]
        if not qt:
            groups[0] = sorted(keep) if keep is not None else []
        else:
            bm, ba = None, None   # лучший уровень по каждому слову запроса: только главные лица / вместе с восприемниками
            for t in qt:
                cm = self.cand(t, self.vm)
                dm, da = {}, {}
                for w, lv in cm.items():
                    for i in self.inv_m.get(w, ()):
                        if lv < dm.get(i, 3): dm[i] = lv
                        if lv < da.get(i, 3): da[i] = lv
                    for i in self.inv_2.get(w, ()):
                        if lv < da.get(i, 3): da[i] = lv
                if bm is None: bm, ba = dm, da
                else:
                    bm = {i: max(v, dm[i]) for i, v in bm.items() if i in dm}
                    ba = {i: max(v, da[i]) for i, v in ba.items() if i in da}
            for i, la in ba.items():
                if keep is not None and i not in keep: continue
                l0 = bm.get(i, 3)
                if l0 == 0: groups[0].append(i)
                elif la == 0: groups[1].append(i)
                elif la < 3: groups[la + 1].append(i)
            for x in groups: x.sort()
        cnt = [len(x) for x in groups]
        maxL = 1 if sens == 'exact' else 2 if sens == 'pre' else 3
        hits = [(gi, i) for gi in range(maxL + 1) for i in groups[gi]]
        total = len(hits); self._last = hits
        sl = hits[page * per: page * per + per]
        K, P = self.X['K'], self.X['P']
        rows = [[gi, K[r[0]], P[r[2]], r[1], r[3], r[4], r[5], r[6], r[7], r[8], r[11] if len(r) > 11 else '', r[13] if len(r) > 13 else ''] for gi, r in ((gi, self.R[i]) for gi, i in sl)]   # [группа, ключ, место, тип, дата, сверено, a, b, c, лист, e, ID]
        return {'cnt': cnt, 'total': total, 'page': page, 'per': per, 'rows': rows, 'built': self.X.get('built'), 'src': self.X.get('_src')}


IDXOBJ = None


def get():
    global IDXOBJ
    if IDXOBJ is None: IDXOBJ = Index()
    return IDXOBJ


def geo():
    x = get(); x.fresh()
    return {'g': x.geo['g'], 'u': x.geo['u'], 'built': x.X.get('built')}
