"""Проверка мест документа перед загрузкой (решение автора 04.12.2026, после склейки Старины):
1. Адрес НОВОГО места — «название-волость» (волость 1909 известна) или «название-документ» (не известна): `staryna-smilavickaja`,
   `staryna-cmk-inv-1779`. Сервер называет места, добавленные с карты, голым названием (`staryna`) — с такими адресами
   новые места сайта не совпадут. Совпадение с уже существующим адресом — ошибка.
2. Привязка к СУЩЕСТВУЮЩЕМУ месту, у которого ближайшее другое место документа дальше 30 км, — спросить, то ли место
   (разбросанные имения — ключи, «полесские деревни» — проходят: рядом с каждой деревней есть свои соседи по документу).
3. В 15 км от какого-нибудь места документа есть другое место сайта с тем же названием — не выбирать молча, спросить.
Найдено — печатает и останавливает загрузку; проверено человеком (чат спросил Артёма) — флаг `--mesta-ok`.
Используется: tools/rs_import.py (через zagruzka.py vnesti --vid rs|inv|perepis), tools/mesta_ruchnye.py."""
import json, math, os, re, statistics, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def slug(s):
    s = (s or '').lower()
    return re.sub(r'-+', '-', re.sub(r'[^a-z0-9]+', '-', s)).strip('-')


def km(a, b):
    return math.hypot((a[0] - b[0]) * 111.2, (a[1] - b[1]) * 111.2 * math.cos(math.radians(a[0])))


def proverit(places, doc, ok=False):
    """places: [{'id', 'ru', 'lat', 'lng', 'volost'}] — места документа после сопоставления (новые и существующие).
    doc: ключ документа (суффикс адреса без волости). Возвращает список замечаний; при замечаниях и без ok — выход."""
    V = json.load(open(os.path.join(R, 'data/villages.json'), encoding='utf-8'))
    have = {v['id']: v for v in V}
    def pt(p):
        if p.get('lat') is not None: return (p['lat'], p['lng'])
        v = have.get(p['id']); return (v['lat'], v['lng']) if v and v.get('lat') is not None else None
    P = [(p['id'], pt(p)) for p in places]; P = [(i, q) for i, q in P if q]
    bad = []
    for p in places:
        pid, v = p['id'], have.get(p['id'])
        if v is None or p.get('new'):   # новое место — правило адреса
            base = pid.rsplit('-', 1)[0] if '-' in pid else pid
            okv = p.get('volost') and pid.endswith('-' + slug(p['volost']))
            dk = p.get('doc') or doc
            okd = dk and pid.endswith('-' + slug(dk))
            if not (okv or okd):
                sug = f"{base}-{slug(p['volost'])}" if p.get('volost') else f"{base}-{slug(dk or 'документ')}"
                bad.append(f"новое место «{p.get('ru', pid)}»: адрес {pid} — нужен «название-волость» или «название-документ», например {sug}")
            continue
        q = pt(p); others = [x for i, x in P if i != pid]
        if q and len(others) >= 2:
            d = min(km(q, x) for x in others)
            if d > 30:
                bad.append(f"«{p.get('ru', pid)}» → {pid} ({(v.get('region') or {}).get('ru', '')}) — ближайшее другое место документа в {d:.0f} км: то ли место?")
        nm = (v.get('name') or {}).get('ru', '').strip().lower()
        if nm and P:
            ids = {i for i, _ in P}
            dist = lambda x: min(km(q2, (x['lat'], x['lng'])) for _, q2 in P)
            near = [x for x in V if x['id'] != pid and x['id'] not in ids and (x.get('name') or {}).get('ru', '').strip().lower() == nm and x.get('lat') is not None and dist(x) <= 15]
            if near:
                bad.append(f"«{p.get('ru', pid)}» → {pid}: рядом с местами документа есть ещё {', '.join(x['id'] + ' (' + str(round(dist(x))) + ' км)' for x in near)} — какое из них?")
    if bad:
        print('Проверка мест (tools/mesta_proverka.py):')
        for b in bad: print('  • ' + b)
        if not ok:
            sys.exit('Загрузка остановлена. Поправьте места в конфиге или, если всё верно (спросили Артёма), повторите с --mesta-ok.')
        print('  (--mesta-ok: принято как есть)')
    return bad
