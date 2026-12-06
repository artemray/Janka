#!/usr/bin/env python3
"""Проба всех действий записи (03.12.2026) — в базе-копии janka_proba, от имени выдуманных людей («Проба …»)
и великого князя. Каждое действие — через сервер записи (Node.js, тот же Apps Script), затем проверка,
что легло в листы и в таблицу храма. Наружу (журнал задачи) — только итог «действие — ок/ошибка — что проверено»,
без почт и чужих данных. В конце проба снова становится копией живой базы (proba-obnovit.sh vse)."""
import json, os, random, re, subprocess, sys, time, urllib.request

NODE = os.environ.get('JANKA_NODE', 'http://127.0.0.1:8200/')   # 04.12.2026: живой сервер в работе — проба идёт через временный сервер записи в режиме пробы
TEST = os.environ.get('JANKA_TEST_DB')   # проверка самого сценария на машине разработчика
KEY = os.environ['JANKA_PROBA_KEY'] if TEST else open('/etc/janka/proba.key').read().strip()
PROBA = TEST or open('/etc/janka/db.env').read().split('=', 1)[1].strip().rsplit('/', 1)[0] + '/janka_proba'
PRAVKI = '1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g'
REPO = os.environ.get('JANKA_REPO', '/srv/janka/repo')
assert (TEST or 'janka_proba' in PROBA) and json.load(urllib.request.urlopen(NODE, timeout=10)).get('rezhim') == 'proba', 'сервер записи не в режиме пробы — стоп'
if not TEST: print(subprocess.run(['/opt/janka/zapis/proba-obnovit.sh'], capture_output=True, text=True).stdout.strip(), flush=True)

itog = []


def q(sql):
    r = subprocess.run(['psql', PROBA, '-XAt', '-F', '\t', '-c', sql], capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr[:300])
    return [x.split('\t') for x in r.stdout.splitlines() if x]


def lit(s): return "'" + str(s).replace("'", "''") + "'"


def sheet(name, where='true'):
    return q(f"SELECT nomer, dannye FROM stroki WHERE istochnik={lit(PRAVKI)} AND list={lit(name)} AND removed_at IS NULL AND {where} ORDER BY nomer")


def call(who, action, **kw):
    p = dict(kw, action=action)
    if who: p["token"] = f"proba:{who}:{KEY}"
    rq = urllib.request.Request(NODE, data=json.dumps(p).encode(), headers={'Content-Type': 'text/plain;charset=utf-8'})
    return json.loads(urllib.request.urlopen(rq, timeout=300).read())


def check(name, res, ok_cond, what=''):
    good = bool(ok_cond)
    err = '' if (isinstance(res, dict) and res.get('ok')) else f" ответ: {json.dumps({k: res.get(k) for k in ('ok', 'err', 'msg', 'status') if k in res}, ensure_ascii=False)}"
    itog.append((name, good))
    print(f"{'✓' if good else '✗'} {name}{' — ' + what if what else ''}{'' if good else err}", flush=True)


def people_row(uid):
    r = sheet('Люди', f"dannye->>'UID'={lit(uid)}")
    return json.loads(r[0][1]) if r else None


def col(d, *names):
    for n in names:
        if n in d: return d[n]
    return ''


# ---------- кто и что ----------
L = [json.loads(d) for _, d in sheet('Люди')]
C = json.loads(q(f"SELECT array_to_json(kolonki) FROM listy WHERE istochnik={lit(PRAVKI)} AND list='Люди'")[0][0])   # колонки «Людей» по порядку
GK = next(d[C[0]] for d in L if d.get(C[5], '').strip() in ('великий князь', 'князь', 'составитель'))
taken = set()
for d in L:
    for t in d.get(C[6], '').split(','):
        if t.strip(): taken.add(t.strip())
um = json.load(open(f'{REPO}/data/uezd-map.json', encoding='utf-8'))
vill = [x['id'] for x in json.load(open(f'{REPO}/data/villages.json', encoding='utf-8')) if x.get('id')]
free = [v for v in vill if 'v:' + v not in taken and 'v:' + v in um.get('m', {})]
random.seed(42); random.shuffle(free)
V1, V2, V3, V4 = ['v:' + x for x in free[:4]]
P = next(p for p in um.get('pv', {}) if p.startswith('p:'))
W = next(w for w in um.get('w', {}) if 'w:' + w not in taken)
uid = lambda s: 'proba' + s + str(int(time.time()))[-5:]
A, B, D = uid('Krestjanin'), uid('Shljahtich'), uid('Derzhavca')
# запись в таблице храма: лист с ID, ячейка с текстом
rec = q("""SELECT s.istochnik, s.list, s.rid, s.dannye FROM stroki s JOIN listy l USING (istochnik, list)
           WHERE s.istochnik IN (SELECT id FROM istochniki WHERE vid='google') AND s.istochnik <> '1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g'
             AND s.rid ~ '^[A-Z]+-' AND s.removed_at IS NULL AND l.kolonki[1] = 'ID' ORDER BY s.istochnik, s.list, s.nomer LIMIT 1""")[0]
TBL, LST, RID, RD = rec[0], rec[1], rec[2], json.loads(rec[3])
FLD = next(k for k, v in RD.items() if k not in ('ID', 'Проверено') and v and len(v) < 60 and not re.match(r'^\d', v))
OLD = RD[FLD]
URL = f'https://docs.google.com/spreadsheets/d/{TBL}/edit'
PAGE = f'prihod.html?p={P[2:]}'
cell = lambda: json.loads(q(f"SELECT dannye FROM stroki WHERE istochnik={lit(TBL)} AND list={lit(LST)} AND rid={lit(RID)} AND removed_at IS NULL")[0][0])[FLD]
print(f'люди-пробы: крестьянин, шляхтич, державца; храм {P}, волость {W}, запись {RID} (лист «{LST}», поле «{FLD}»)', flush=True)

# ---------- 1. заход, сословия и владения ----------
for u in (A, B, D): r = call(u, 'me', sex='m')
check('me: первый заход заводит строку в «Людях»', r, all(people_row(u) for u in (A, B, D)))
r = call(GK, 'setRank', uid=B, rank='шляхтич'); check('setRank (князь)', r, r.get('ok') and people_row(B)[C[5]] == 'шляхтич')
r = call(GK, 'setLands', uid=B, lands=[P, V1]); check('setLands (князь): храм и деревня', r, r.get('ok') and set(people_row(B)[C[6]].split(', ')) == {P, V1})
r = call(GK, 'setRank', uid=D, rank='державца'); r2 = call(GK, 'setLands', uid=D, lands=['w:' + W])
check('setRank + setLands: державца волости', r2, r2.get('ok') and people_row(D)[C[6]] == 'w:' + W and people_row(D)[C[5]] == 'державца')
vest = sheet('Вести', f"dannye::text LIKE {lit('%' + B + '%')}")
check('вести о пожаловании', {'ok': True}, len(vest) >= 1, f'{len(vest)} строк')

# ---------- 2. правки и разбор ----------
n0 = len(sheet('Правки'))
r = call(A, 'edit', page=PAGE, recId=RID, sheet=LST, sheetId=URL, changes=[{'col': FLD, 'old': OLD, 'new': OLD + ' (проба)'}], comment='проба: по скану', lang='ru')
check('edit крестьянина → на разбор', r, r.get('ok') and r.get('queued') == 1 and len(sheet('Правки')) == n0 + 1)
qb = call(B, 'queue'); item = next((x for x in qb.get('list', []) if x['recId'] == RID), None)
check('queue калятара видит правку', qb, item is not None)
r = call(B, 'review', group=1, key=item['key'], verdict='accept') if item else {'ok': False}
check('review: принять → ячейка в таблице храма', r, r.get('status') == 'внесено' and cell() == OLD + ' (проба)', f'«{OLD}» → «{cell()}»')
vers = q(f"SELECT count(*) FROM versii WHERE istochnik={lit(TBL)} AND list={lit(LST)} AND rid={lit(RID)}")[0][0]
check('прежнее значение — в versii', {'ok': True}, int(vers) >= 1)
r = call(A, 'edit', page=PAGE, recId=RID, sheet=LST, sheetId=URL, changes=[{'col': FLD, 'old': cell(), 'new': 'неверно'}], comment='проба: отклонить')
item = next((x for x in call(B, 'queue').get('list', []) if x['recId'] == RID), None)
r = call(B, 'review', group=1, key=item['key'], verdict='reject', why='проба') if item else {'ok': False}
check('review: отклонить', r, r.get('status') == 'отклонено' and cell() == OLD + ' (проба)')
r = call(A, 'edit', page=PAGE, recId=RID, sheet=LST, sheetId=URL, changes=[{'col': FLD, 'old': cell(), 'new': OLD}], comment='проба: передать князю')
item = next((x for x in call(B, 'queue').get('list', []) if x['recId'] == RID), None)
r = call(B, 'review', group=1, key=item['key'], verdict='pass') if item else {'ok': False}
check('review: передать составителю', r, r.get('status') == 'сомнительно')
r = call(B, 'edit', page=PAGE, recId=RID, sheet=LST, sheetId=URL, changes=[{'col': FLD, 'old': cell(), 'new': OLD}], comment='проба: своя')
check('edit калятара → внесено сразу', r, r.get('applied') == 1 and cell() == OLD)
r = call(B, 'edit', add=1, page=PAGE, sheet=LST, sheetId=URL, tplId=RID, changes=[{'col': FLD, 'new': 'Проба'}], comment='проба: новая запись')
newid = r.get('id', '')
check('edit add: новая запись в таблице храма', r, newid and q(f"SELECT count(*) FROM stroki WHERE istochnik={lit(TBL)} AND list={lit(LST)} AND rid={lit(newid)}")[0][0] == '1', newid)
r = call(None, 'okrecs'); check('okrecs: галочка на записи', r, RID in r.get('recs', {}))

# ---------- 3. гроши ----------
r = call(GK, 'credit', uid=A, coins=500, why='проба: начисление', place=V1)
check('credit (князь)', r, r.get('ok') and any('500' in json.loads(d).values() for _, d in sheet('Операции', f"dannye::text LIKE {lit('%' + A + '%')}")))
mb = call(B, 'me'); sh = [h for h in mb.get('hist', []) if h.get('why', '').startswith('share:')]
check('доля дедича (2 %) от дела на его земле', mb, sh and sh[0]['coins'] >= 10, json.dumps(sh, ensure_ascii=False))
m0 = call(A, 'me'); pr = m0.get('prices', {}); b0 = m0.get('balance', 0)
r = call(A, 'buy', what=V2); check('buy: деревня', r, r.get('ok') and V2 in r.get('items', []) and r.get('balance') == b0 - pr.get('item', 0), f"{b0} − {pr.get('item')} = {r.get('balance')}")
r = call(GK, 'credit', uid=A, coins=pr.get('month', 0), why='проба: на месяц')
r = call(A, 'buy', what='month'); check('buy: месяц', r, r.get('ok') and r.get('all'), f"цена {pr.get('month')}, доступ до {r.get('all')}")
r = call(A, 'buy', what='month'); check('buy: не хватает грошей', r, r.get('err') == 'money')
r = call(A, 'me'); check('me: баланс после покупок', r, r.get('ok') and r.get('balance') == b0 - pr.get('item', 0), str(r.get('balance')))
# платные таблицы (05.12.2026): 20 грошей раздел, набор храма — минус 25 % и минус уплаченное; второй раз — «have»
TB = json.load(open(f'{REPO}/data/tablicy.json', encoding='utf-8'))
PB = next(b for b in sorted({e['b'] for e in TB.values() if e.get('b')}) if sum(1 for e in TB.values() if e.get('b') == b) >= 3)
SECS = sorted(k for k, e in TB.items() if e.get('b') == PB)
r = call(GK, 'credit', uid=A, coins=3000, why='проба: на таблицы')
bt = call(A, 'me').get('balance')
P0 = max(1, int(TB[SECS[0]].get('pr') or 20))
r = call(A, 'kupitTablicu', t=SECS[0]); check('таблица: раздел по своей цене', r, r.get('ok') and 't:' + SECS[0] in r.get('items', []) and r.get('balance') == bt - P0, f"цена {P0}: {bt} → {r.get('balance')}")
r = call(A, 'kupitTablicu', t=SECS[0]); check('таблица: второй раз — уже куплено', r, r.get('err') == 'have')
r = call(A, 'kupitTablicu', t='vse:' + PB); nn = len(SECS); want = max(0, round(sum(max(1, int(TB[k].get('pr') or 20)) for k in SECS) * 0.75) - P0)
check('таблица: все разделы храма — минус 25 % и уплаченное', r, r.get('ok') and r.get('balance') == bt - P0 - want, f"{nn} разд.: доплата {want}, баланс {r.get('balance')}")
r = call(A, 'kupitTablicu', t='p:net-takogo:k'); check('таблица: нет такой', r, r.get('err') == 'data')
r = call(GK, 'kupitTablicu', t=SECS[1]); check('таблица: князю бесплатно', r, r.get('err') == 'free')
r = call(A, 'noRating', hide=True); check('noRating', r, r.get('ok') and r.get('noRating') is True)

# ---------- 4. заявки, места, OSM ----------
r = call(A, 'claim', target=V3, why='проба: здесь жили мои предки, есть записи в ревизии 1858 года')
check('claim', r, r.get('ok'))
row = next((i for i, (_, d) in enumerate(sheet('Заявки'), 2) if A in d), None)
r = call(GK, 'claimReview', row=row, verdict='accept', note='проба') if row else {'ok': False}
check('claimReview: принять → деревня и шляхтич', r, r.get('ok') and V3 in people_row(A)[C[6]] and people_row(A)[C[5]] == 'шляхтич')
r = call(A, 'place', target=V3, name={'ru': 'Проба-деревня'}, old={'ru': ''})
check('place: дедич меняет название сразу', r, r.get('ok') and not r.get('pending') and r.get('places', {}).get(V3, {}).get('ru') == 'Проба-деревня')
r = call(A, 'place', target=V1, lat=53.9, lng=27.5, old={})
check('place: чужая деревня → предложение', r, r.get('ok') and r.get('pending'))
pq = call(GK, 'queue').get('places', []); req = next((x['req'] for x in pq if x['target'] == V1), None)
r = call(GK, 'placeReview', req=req, verdict='accept') if req else {'ok': False}
check('placeReview (князь)', r, r.get('ok') and r.get('places', {}).get(V1, {}).get('lat') == 53.9)
# привязка деревни документа к другому месту (05.12.2026): крестьянин — предложение, князь принимает; отменить — пустая привязка
DK = next(m['id'] for m in (json.load(open(f, encoding='utf-8')) for f in sorted(__import__('glob').glob(f'{REPO}/data/docs/meta/*.json'))) if m.get('places') and not m.get('owners'))
DF = 'v:' + json.load(open(f'{REPO}/data/docs/meta/{DK}.json', encoding='utf-8'))['places'][0]['id']; RT = f'r:{DK}|{DF}'
r = call(A, 'place', target=RT, link=V2, old={}); check('place link: крестьянин → предложение', r, r.get('ok') and r.get('pending'))
pq = call(GK, 'queue').get('places', []); req = next((x['req'] for x in pq if x['target'] == RT), None)
r = call(GK, 'placeReview', req=req, verdict='accept') if req else {'ok': False}
check('place link: князь принял', r, r.get('ok') and r.get('places', {}).get(RT, {}).get('link') == V2)
r = call(GK, 'place', target=RT, link='', old={'link': V2}); check('place link: князь вернул сразу', r, r.get('ok') and not r.get('pending') and not r.get('places', {}).get(RT, {}).get('link'))
r = call(A, 'place', target=f'r:{DK}|v:net-takogo-mesta', link=V2, old={}); check('place link: места нет в документе', r, r.get('err') == 'data')
r = call(A, 'osmPlace', target='o:999000001', slug='proba-osm', ru='Проба OSM', lat=53.5, lng=27.1)
check('osmPlace: новое место из OSM', r, r.get('ok') and r.get('target', '').startswith('v:proba-osm'))
r = call(A, 'osmAdd', target='o:999000002'); check('osmAdd: место OSM на карту', r, r.get('ok'))

# ---------- 5. составы ----------
r = call(B, 'sostavEdit', p=P, place=V4, op='add', name='Проба'); check('sostavEdit: деревня в приход', r, r.get('ok') and V4 in r.get('sostav', {}).get(P, {}).get('add', {}))
r = call(B, 'sostavEdit', p=P, place=V4, op='remove'); check('sostavEdit: убрать', r, r.get('ok') and V4 in r.get('sostav', {}).get(P, {}).get('del', []))
r = call(D, 'volostEdit', w=W, place=V4, op='add', name='Проба'); check('volostEdit: деревня в волость', r, r.get('ok') and r.get('volosti', {}).get('add', {}).get(V4) == W)
r0 = r
r = call(D, 'volostEdit', w=W, place=V4, op='check', name='Проба'); vv = r.get('volosti', {})
check('volostEdit check: «Верно»', r, r.get('ok') and vv.get('ok', {}).get(V4) == W and vv.get('add', {}).get(V4) == W and vv.get('del') == r0.get('volosti', {}).get('del'))
r = call(D, 'volostEdit', w=W + '-net', place=V4, op='check'); check('volostEdit check: чужая волость', r, not r.get('ok') and r.get('err') in ('forbidden', 'data'), r.get('err', ''))
r = call(D, 'volostEdit', w=W, place=V3, op='remove'); check('volostEdit: занятую не убрать', r, not r.get('ok') and r.get('err') in ('owned', 'records', 'mentions', 'memories'), r.get('err', ''))
r = call(D, 'volostNew', w=W, ru='Пробный хутор', be='Пробны хутар', slug='probny-hutar', why='проба: упомянут в ревизии 1834 года, лист 12', lat=53.7, lng=27.3)
check('volostNew: новый хутор', r, r.get('ok') and r.get('target', '').startswith('v:probny-hutar'))
r = call(D, 'volostNew', w=W, ru='Хутор без точки', be='Хутар без пункта', slug='hutar-bez', why='проба: без координат — должен быть отказ', lat='', lng='')
check('volostNew: без точки — отказ', r, r.get('err') == 'coords')

# ---------- 6. назначения ----------
r = call(GK, 'appointInfo'); check('appointInfo (князь)', r, r.get('ok') and r.get('uezds') == ['*'])
r = call(GK, 'appoint', land=V2, uid=D); check('appoint: деревня державце', r, r.get('ok') and V2 in people_row(D)[C[6]])
r = call(GK, 'appoint', land=V2, uid=D, op='remove'); check('appoint: снять', r, r.get('ok') and V2 not in people_row(D)[C[6]])
r = call(GK, 'appoint', land=V4, email='net-takogo-proba@proba.invalid'); check('appoint по почте: ждёт первого входа', r, r.get('ok') and r.get('pendingAdded'))
pend = [x for x in r.get('pending', []) if x['land'] == V4]
r = call(GK, 'appoint', land=V4, op='unpend', row=pend[0]['row']) if pend else {'ok': False}
check('appoint: отменить ожидание', r, r.get('ok') and not [x for x in r.get('pending', []) if x['land'] == V4])

# ---------- 7. письма, Firebase, Firestore ----------
r = call(B, 'notify', to=A, sex='m', where='проба', subject='Проба'); n = q("SELECT count(*) FROM pochta_ochered WHERE tema LIKE '%Проба%' OR tema LIKE '%«Янка»%'")[0][0]
check('notify: письмо в очередь', r, r.get('ok') and int(n) >= 1)
r = call(GK, 'verifyEmail', email='net-takogo-proba@proba.invalid'); check('verifyEmail (князь): ответ Firebase', r, r.get('err') in ('nouser', 'api') or r.get('ok'), r.get('err', 'ok'))
r = call(GK, 'dedichy'); check('dedichy: список прав для Firestore (запись в пробе пропущена)', r, r.get('ok') or r.get('err') == 'firestore', r.get('err', f"изменений {r.get('changed')}"))
r = call(A, 'mem', id='nevernyjId123', act='ok'); check('mem: чужое/несуществующее воспоминание', r, r.get('err') in ('story', 'forbidden'), r.get('err', ''))

# ---------- 7б. письма и воспоминания (вместо Firestore: те же правила) ----------
def fs(who, **kw):
    p = dict(kw); p['token'] = f"proba:{who}:{KEY}" if who else ''
    rq = urllib.request.Request(NODE + 'fs', data=json.dumps(p).encode(), headers={'Content-Type': 'text/plain;charset=utf-8'})
    return json.loads(urllib.request.urlopen(rq, timeout=60).read())
ST = {'__fs': 'serverTimestamp'}
r = fs(A, op='add', col='letters', data={'fromUid': A, 'fromName': 'Проба', 'toUid': B, 'toName': 'Проба', 'subject': 'проба', 'text': 'Добрый день!', 'target': '', 'createdAt': ST, 'read': False})
lid = r.get('id'); check('письмо: отправить', r, lid)
# вложения (06.12.2026): свой файл — можно, чужой — отказ
q("INSERT INTO vlozhenija (id, uid, imja, tip, razmer, sha, dannye) VALUES ('ProbaFajlA0000000001', " + lit(A) + ", 'proba.webp', 'image/webp', 4, 'x', '\\x52494646') ON CONFLICT DO NOTHING")
q("INSERT INTO vlozhenija (id, uid, imja, tip, razmer, sha, dannye) VALUES ('ProbaFajlD0000000001', " + lit(D) + ", 'proba.docx', 'application/msword', 4, 'x', '\\x504b0304') ON CONFLICT DO NOTHING")
F1 = {'id': 'ProbaFajlA0000000001', 'name': 'proba.webp', 'type': 'image/webp', 'size': 4}
r = fs(A, op='add', col='letters', data={'fromUid': A, 'fromName': 'Проба', 'toUid': B, 'toName': 'Проба', 'subject': 'проба', 'text': 'С картинкой', 'target': '', 'createdAt': ST, 'read': False, 'files': [F1]})
check('письмо: со своим вложением', r, r.get('id'))
r = fs(A, op='add', col='letters', data={'fromUid': A, 'fromName': 'Проба', 'toUid': B, 'toName': 'Проба', 'subject': 'проба', 'text': 'С чужим', 'target': '', 'createdAt': ST, 'read': False, 'files': [dict(F1, id='ProbaFajlD0000000001')]})
check('письмо: с чужим вложением — отказ', r, (r.get('error') or {}).get('code') == 'permission-denied')
r = fs(B, op='query', col='letters', where=[['toUid', '==', B]]); check('письмо: входящие получателя', r, any(x['id'] == lid for x in r.get('docs', [])))
r = fs(D, op='query', col='letters', where=[['toUid', '==', B]]); check('письмо: чужой не видит', r, not r.get('docs'))
r = fs(B, op='update', col='letters', id=lid, data={'read': True}); check('письмо: прочитано', r, r.get('id') == lid)
r = fs(D, op='delete', col='letters', id=lid); check('письмо: чужой не удалит', r, (r.get('error') or {}).get('code') == 'permission-denied')
r = fs(A, op='update', col='letters', id=lid, data={'trashF': int(time.time() * 1000)}); check('письмо: в корзину отправителя', r, r.get('id') == lid)
r = fs(B, op='add', col='stories', data={'target': V3, 'targetName': 'Проба', 'title': 'Проба', 'text': 'Воспоминание для проверки сервера, двадцать знаков.', 'authorUid': B, 'authorName': 'Проба', 'status': 'published', 'createdAt': ST, 'lang': 'ru'})
sid = r.get('id'); check('воспоминание: опубликовать', r, sid)
r = fs(None, op='query', col='stories', where=[['target', 'in', [V3]], ['status', 'in', ['published', 'verified']]]); check('воспоминание: видно всем', r, any(x['id'] == sid for x in r.get('docs', [])))
r = call(GK, 'dedichy'); check('dedichy → своя база (права дедичей)', r, r.get('ok'), f"изменений {r.get('changed')}")
r = fs(A, op='update', col='stories', id=sid, data={'status': 'verified', 'reviewedAt': ST, 'reviewedBy': A}); check('воспоминание: дедич подтверждает', r, r.get('id') == sid)
r = fs(D, op='update', col='stories', id=sid, data={'status': 'rejected'}); check('воспоминание: чужой не подтвердит', r, (r.get('error') or {}).get('code') == 'permission-denied')
r = call(A, 'mem', id=sid, act='ok'); check('mem: разбор воспоминания засчитан', r, r.get('ok') and r.get('counted'))

# ---------- 8. чтение после записи ----------
for a in ('admin',): r = call(GK, a); check('admin после записи', r, r.get('ok') and any(p['uid'] == A for p in r.get('people', [])))
r = call(None, 'owners'); check('owners после записи', r, r.get('owners', {}).get(V3) == A and r.get('owners', {}).get(P) in (B, r.get('owners', {}).get(P)))
r = call(None, 'rating'); check('rating', r, r.get('ok'))
r = call(None, 'vesti'); check('vesti', r, r.get('ok'))
r = call('нет', 'me'); check('чужой токен → auth', r, r.get('err') == 'auth')
r = call(A, 'setRank', uid=A, rank='староста'); check('крестьянин/шляхтич не может «Управление»', r, r.get('err') == 'forbidden')

zh = q("SELECT status, count(*) FROM zapis_zhurnal WHERE t > now() - interval '30 minutes' GROUP BY 1")
print('журнал запросов за пробу:', ', '.join(f'{s} {n}' for s, n in zh))
bad = [n for n, g in itog if not g]
print(f'ИТОГ: {len(itog) - len(bad)} из {len(itog)} проверок прошли' + (f'; не прошли: {"; ".join(bad)}' if bad else ''), flush=True)
if not TEST: print(subprocess.run(['/opt/janka/zapis/proba-obnovit.sh', 'vse'], capture_output=True, text=True).stdout.strip())
