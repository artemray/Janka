#!/usr/bin/env python3
"""Церковные книги в имеющийся храм (02.12.2026): метрические книги (крещения, браки, погребения), брачные обыски,
списки прихожан / исповедные ведомости. Обычно запускается через tools/zagruzka.py, сам по себе — так же.

Записи — как в файле отправителя: ничего не переводим и не исправляем, только обрезаем пробелы по краям.
Колонки файла сопоставляются с колонками запасной копии храма по названиям (синонимы ниже). Если колонка файла
не узнана — скрипт останавливается и называет её: --map "Колонка файла=Колонка сайта" или --skip "Колонка файла".
--map (02.12.2026): колонку файла можно назвать номером («#11=…», с 1 — если заголовки повторяются, например «Комментарий»);
несколько колонок файла в одну колонку сайта — склеиваются через пробел в порядке файла («Имя отца», «Отчество отца»,
«Фамилия отца» → «Отец»); «=+Новая колонка» — новая колонка в конце таблицы (у старых строк пусто; заголовок в
Google-таблицу дописывается по подсказке zagruzka.py). Ещё отправители: --also "Имя|uid|f" (в senders храма).
«Примечание», «Искомые фамилии» и рабочие пометки отбрасываются сами (в публичное не выводятся).
Ручная индексация — «Проверено = да», ИИ (--ai) — пусто.

Пишет: data/parishes/<храм>/<раздел>.csv (дописывает, ID продолжает), stats/years/lists в data/places.json,
sources/senders в data/parishes/<храм>.json; новые строки для Google-таблицы храма — OUT/<храм>-novye.xlsx
(по листу на раздел, без заголовка, колонки в порядке таблицы). Последней строкой печатает JSON для zagruzka.py."""
import argparse, collections, csv, json, os, re, sys
import openpyxl

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(R, *a)

# раздел: (файл, буква ID, лист Google-таблицы, ключ stats, слова для названий листов файла, заголовок по умолчанию)
RAZDEL = {
    'kreshchenija': ('kreshchenija', 'K', 'Крещения', 'b', ('крещ', 'рожд', 'родивш', 'chrz', 'urodz', 'birth', 'bapt'),
                     'ID,№,Лист,Дата,Год,Пол,Имя ребёнка,Имя при миропомазании,Отец,Мать,Фамилия (как в книге),Деревня / откуда кумовья,Восприемник,Восприемница,Дата рождения,Проверено'),
    'braki': ('braki', 'B', 'Браки', 'm', ('брак', 'венч', 'шлюб', 'ślub', 'slub', 'marr'),
              'ID,№,Лист,Дата,Год,Жених,Отец жениха,Жених: М/В,Невеста,Отец невесты,Невеста: Д/В,Жених откуда,Невеста откуда,Свидетели,Священник,Проверено'),
    'pogrebenija': ('pogrebenija', 'P', 'Погребения', 'd', ('погреб', 'смерт', 'умер', 'памер', 'zgon', 'death', 'burial'),
                    'ID,№,Лист,Дата,Год,Пол,Умерший,Возраст,Деревня,Дата погребения,Причина смерти,Где погребён,Проверено'),
    'obyski': ('obyski', 'O', 'Брачные обыски', 'o', ('обыск',),
               'ID,№,Лист,Дата,Год,Вид (обыск / расписка),Жених,Жених: возраст,"Жених: сословие, вера",Невеста,Невеста: возраст,"Невеста: сословие, вера",Жених откуда,Невеста откуда,Поручители,Проверено'),
    'prisoedinenija': ('prisoedinenija', 'J', 'Присоединившиеся', 'j', ('присоедин', 'далуч', 'convert'),   # часть 4 метрической книги (05.12.2026)
                       'ID,№,Лист,Дата,Год,Пол,Присоединившийся,Звание и прежнее вероисповедание,Возраст,Свидетели,Проверено'),
    'prihozhane': ('prihozhane-{god}', 'S', 'Прихожане', None, ('прихож', 'испов', 'парафі', 'spis'),
                   'ID,№ м.,№ ж.,Двор,Населённый пункт,Как написано,Сословие,Имя,Отчество,Фамилия (в записи),Фамилия двора,Отношение к главе,Возраст,Пол,Лист,Проверено'),
}
# синонимы: колонка сайта → как её называют в присланных файлах (сравнение без регистра, ё=е, без знаков)
SYN = {
    '№': ['№', 'номер', 'n', 'nr', '№ записи', '№ п/п', 'no'], '№ в книге': ['№ в книге'], '№ м.': ['№ м', 'муж №', '№ муж'], '№ ж.': ['№ ж', 'жен №', '№ жен'],
    'Лист': ['лист', 'л', 'листы', 'страница', 'стр', 'страницы', 'karta', 'folio'], 'Кадр': ['кадр', 'скан', 'изображение', 'image'],
    'Дата': ['дата', 'дата записи', 'дата крещения', 'дата венчания', 'дата брака', 'дата смерти', 'дата обыска', 'data'],
    'Год': ['год', 'rok', 'year'], 'Пол': ['пол', 'płeć', 'sex'],
    'Имя ребёнка': ['имя', 'имя ребенка', 'ребенок', 'крещаемый', 'новорожденный', 'imię', 'imie'], 'Имя при миропомазании': ['миропомазание', 'имя при миропомазании'],
    'Отец': ['отец', 'ojciec', 'родители отец'], 'Мать': ['мать', 'matka'], 'Фамилия (как в книге)': ['фамилия', 'nazwisko'],
    'Деревня / откуда кумовья': ['деревня', 'населенный пункт', 'место', 'откуда', 'место жительства', 'wieś', 'miejscowość'],
    'Восприемник': ['восприемник', 'крестный', 'крестный отец', 'кум', 'восприемники'], 'Восприемница': ['восприемница', 'крестная', 'крестная мать', 'кума'],
    'Дата рождения': ['дата рождения', 'родился', 'рожден'], 'Сословие родителей': ['сословие', 'сословие родителей'], 'Сословие (как в книге)': ['сословие'],
    'Жених': ['жених', 'pan młody', 'имя жениха'], 'Отец жениха': ['отец жениха'], 'Жених: М/В': ['жених м/в', 'жених холост/вдов', 'жених вдовец'],
    'Невеста': ['невеста', 'имя невесты', 'panna młoda'], 'Отец невесты': ['отец невесты'], 'Невеста: Д/В': ['невеста д/в', 'невеста девица/вдова', 'невеста вдова'],
    'Жених откуда': ['жених откуда', 'откуда жених', 'место жениха', 'жених деревня'], 'Невеста откуда': ['невеста откуда', 'откуда невеста', 'место невесты', 'невеста деревня'],
    'Свидетели': ['свидетели', 'поручители', 'świadkowie'], 'Священник': ['священник', 'ксендз', 'кто венчал', 'кто крестил'],
    'Умерший': ['умерший', 'умершая', 'имя', 'имя умершего', 'фио', 'zmarły'], 'Возраст': ['возраст', 'лет', 'лета', 'wiek'],
    'Деревня': ['деревня', 'населенный пункт', 'место', 'откуда', 'место жительства'], 'Дата погребения': ['дата погребения', 'погребен'],
    'Причина смерти': ['причина смерти', 'причина', 'от чего умер'], 'Где погребён': ['где погребен', 'кладбище', 'место погребения'],
    'Вид (обыск / расписка)': ['вид', 'обыск/расписка', 'вид документа'], 'Жених: возраст': ['жених возраст', 'возраст жениха'], 'Невеста: возраст': ['невеста возраст', 'возраст невесты'],
    'Жених: сословие, вера': ['жених сословие', 'сословие жениха', 'жених сословие вера'], 'Невеста: сословие, вера': ['невеста сословие', 'сословие невесты', 'невеста сословие вера'],
    'Поручители': ['поручители', 'свидетели'],
    'Присоединившийся': ['присоединившийся', 'присоединившаяся', 'кто присоединен', 'имя'], 'Звание и прежнее вероисповедание': ['звание и прежнее вероисповедание', 'прежнее вероисповедание', 'звание вероисповедание'],
    'Двор': ['двор', 'дом', '№ двора', 'дым'], 'Населённый пункт': ['населенный пункт', 'деревня', 'место', 'селение'], 'Как написано': ['как написано', 'запись', 'дословно', 'текст'],
    'Сословие': ['сословие'], 'Имя': ['имя'], 'Имя (польск.)': ['имя', 'имя польск'], 'Отчество': ['отчество'],
    'Фамилия (в записи)': ['фамилия', 'фамилия в записи'], 'Фамилия двора': ['фамилия двора'], 'Фамилия двора (рус.)': ['фамилия двора', 'фамилия двора рус'],
    'Фамилия (польск.)': ['фамилия польск'], 'Отношение к главе': ['отношение к главе', 'родство', 'вид родства', 'кем приходится'],
}
DROP = ('примечан', 'искомые', 'пометк', 'комментар для', 'служебн')   # в публичное не выводятся
norm = lambda s: re.sub(r'\s+', ' ', re.sub(r'[^\w/№ ]', ' ', str(s or '').lower().replace('ё', 'е'))).strip()
S = lambda v: '' if v is None else re.sub(r'\.0$', '', str(v)).strip() if not hasattr(v, 'strftime') else v.strftime('%Y-%m-%d')



def add_sender(PJ, o):
    """Отправитель в senders храма без повторов (03.12.2026): тот же человек (uid или имя) с тем же видом записей
    второй раз не добавляется — годы в «что» расширяются (1747–1770 + 1788–1802 → 1747–1802)."""
    S = PJ.setdefault('senders', [])
    me = o.get('uid') or o['name']
    for x in S:
        if (x.get('uid') or x['name']) != me or x.get('sec') != o.get('sec'): continue
        def yrs(t): return [int(y) for y in re.findall(r'\b(1[5-9]\d\d|20\d\d)\b', t)]
        def base(t): return re.sub(r',?\s*\d{4}(–\d{4})?$', '', t).strip()
        if base(x['what']['ru']) != base(o['what']['ru']): continue
        y = yrs(x['what']['ru']) + yrs(o['what']['ru'])
        if y:
            r = str(min(y)) if min(y) == max(y) else f'{min(y)}–{max(y)}'
            x['what'] = {k: base(x['what'][k]) + (', ' if k == 'en' else ' ') + r for k in ('ru', 'be', 'en')}
        return
    S.append(o)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('xlsx'); ap.add_argument('--prihod', required=True); ap.add_argument('--vid', required=True, choices=['metriki', 'obyski', 'prihozhane'])
    ap.add_argument('--razdel', default='', help='kreshchenija|braki|pogrebenija|prisoedinenija — если в файле один лист без понятного названия')
    ap.add_argument('--god', default='', help='год списка прихожан'); ap.add_argument('--list', default='', help='лист файла (по умолчанию все)')
    ap.add_argument('--map', action='append', default=[]); ap.add_argument('--skip', action='append', default=[])
    ap.add_argument('--ai', action='store_true'); ap.add_argument('--delo', default=''); ap.add_argument('--link', default='')
    ap.add_argument('--sender', required=True); ap.add_argument('--uid', default=''); ap.add_argument('--sex', default='m')
    ap.add_argument('--also', action='append', default=[], help='ещё отправитель: "Имя|uid|m/f" (индекс прислали вдвоём)')
    ap.add_argument('--start', type=int, default=0, help='следующий номер ID, если в Google-таблице строк больше, чем в запасной копии')
    ap.add_argument('--out', default='/tmp/zagruzka'); ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    pj = P('data/parishes', a.prihod + '.json')
    if not os.path.exists(pj): sys.exit(f'нет храма {a.prihod} (data/parishes/{a.prihod}.json): новый храм заводится по разделу «Добавление церкви / костёла»')
    PJ = json.load(open(pj, encoding='utf-8'))
    if a.vid == 'prihozhane' and not a.god: sys.exit('для списка прихожан нужен --god')
    MAP = dict(x.split('=', 1) for x in a.map); SKIP = {norm(x) for x in a.skip}
    NEWC = [v[1:] for v in MAP.values() if v.startswith('+')]   # новые колонки сайта (в конце таблицы)
    MAP = {k: v.lstrip('+') for k, v in MAP.items()}

    wb = openpyxl.load_workbook(a.xlsx, data_only=True)
    sheets = [wb[a.list]] if a.list else [ws for ws in wb.worksheets if ws.max_row > 1]
    def razdel_of(ws):
        if a.vid == 'obyski': return 'obyski'
        if a.vid == 'prihozhane':   # в файле в формате сайта есть и «Как пользоваться», «Места», «Находки»… — берём только лист прихожан
            if len(sheets) == 1 or any(w in ws.title.lower() for w in RAZDEL['prihozhane'][4]): return 'prihozhane'
            return None
        if a.razdel: return a.razdel
        n = ws.title.lower()
        for k in ('kreshchenija', 'braki', 'pogrebenija', 'prisoedinenija'):
            if any(w in n for w in RAZDEL[k][4]): return k
        if len(sheets) == 1: sys.exit(f'лист «{ws.title}»: раздел не понятен — дайте --razdel kreshchenija|braki|pogrebenija')
        return None   # служебный лист («Как пользоваться», «Сводка») — пропускаем
    done, xl_rows, uniq, maplog, skipped_sheets = collections.OrderedDict(), {}, set(), [], []
    for ws in sheets:
        rz = razdel_of(ws)
        if not rz: skipped_sheets.append(ws.title); continue
        fname, letter, gsheet, _, _, dflt = RAZDEL[rz]
        fname = fname.format(god=a.god)
        path = P('data/parishes', a.prihod, fname + '.csv')
        if os.path.exists(path):
            with open(path, encoding='utf-8') as f: rows = list(csv.reader(f))
            head, old = rows[0], rows[1:]
        else: head, old = next(csv.reader([dflt])), []
        had_cols = len(head)
        grid = [list(r) for r in ws.iter_rows(values_only=True)]
        hi = next(i for i, r in enumerate(grid) if sum(1 for c in r if S(c)) >= 4)   # строка заголовков — первая, где заполнено 4+ ячеек (сверху бывают заголовок файла и пометки; 03.12.2026)
        H = [S(h) for h in grid[hi]]; body = [r + [None] * (len(H) - len(r)) for r in grid[hi + 1:]]
        # сопоставление колонок
        m, used = {}, set()
        # ссылки на кадры (FamilySearch, EAIS…) — в «Лист» через «; »: на сайте лист становится кликабельным (решение автора 04.12.2026, Турин)
        def is_link_col(j):
            vs = [S(r[j]) for r in body if S(r[j]) and S(r[j]).replace('\xa0', '').strip()]
            return bool(vs) and sum(1 for v in vs if re.match(r'^\s*https?://', v)) >= 0.8 * len(vs)
        LINKC = [j for j, h in enumerate(H) if 'Лист' in head and f'#{j + 1}' not in MAP and h not in MAP and norm(h) not in SKIP and is_link_col(j)]
        for j, h in enumerate(H):
            if not h or j in LINKC: continue
            if f'#{j + 1}' in MAP: m[j] = MAP[f'#{j + 1}']; continue
            if h in MAP: m[j] = MAP[h]; continue
            nh = norm(h)
            if nh in SKIP or any(w in nh for w in DROP) or not any(S(r[j]) for r in body): continue
            hit = next((t for t in head if norm(t) == nh), None)
            hit = hit or next((t for t in head if t not in used and nh in [norm(x) for x in SYN.get(t, [])]), None)
            if hit: m[j] = hit; used.add(hit)
        for j, h in enumerate(H):   # второй проход: заголовок содержит синоним («Дата крещения (ст. ст.)»)
            if j in m or not h: continue
            nh = norm(h)
            if nh in SKIP or any(w in nh for w in DROP) or not any(S(r[j]) for r in body): continue
            cands = sorted(((len(norm(x)), t) for t in head if t not in used for x in SYN.get(t, []) + [t] if len(norm(x)) > 2 and norm(x) in nh), reverse=True)
            if cands: m[j] = cands[0][1]; used.add(cands[0][1])
        bad = [h for j, h in enumerate(H) if h and j not in m and j not in LINKC and norm(h) not in SKIP and not any(w in norm(h) for w in DROP) and any(S(r[j]) for r in body)]
        if bad: sys.exit(f'лист «{ws.title}»: не узнаны колонки {bad}. Колонки сайта: {head}. Дайте --map "Колонка файла=Колонка сайта" или --skip "Колонка файла"')
        for t in m.values():
            if t not in head and t in NEWC: head = head + [t]
        if any(t not in head for t in m.values()): sys.exit(f'в --map колонки не из таблицы сайта: {[t for t in m.values() if t not in head]} (новая колонка — «=+Название»)')
        old = [r + [''] * (len(head) - len(r)) for r in old]
        maplog.append(f'{ws.title}→{gsheet}: ' + '; '.join([f'{H[j]}→{t}' for j, t in m.items() if H[j] != t] + [f'{H[j] or "#" + str(j + 1)}→Лист (ссылка)' for j in LINKC]))
        # ID
        pfx = next((re.match(r'^(.*-)\d+$', r[0]).group(1) for r in old if r and re.match(r'^.*-\d+$', r[0] or '')), None)
        if not pfx:
            any_id = next((r[0] for f in os.listdir(P('data/parishes', a.prihod)) if f.endswith('.csv') for r in list(csv.reader(open(P('data/parishes', a.prihod, f), encoding='utf-8')))[1:2] if r and '-' in r[0]), '') \
                if os.path.isdir(P('data/parishes', a.prihod)) else ''
            pfx = (any_id.split('-')[0] if any_id else a.prihod[:3].upper()) + f'-{letter}-'
        pool = old
        if rz == 'prihozhane':   # у списков прихожан храма номера сквозные (PRS-S-0001… в 1869, дальше в 1885)
            pool = [r for f in os.listdir(P('data/parishes', a.prihod)) if f.startswith('prihozhane-') for r in list(csv.reader(open(P('data/parishes', a.prihod, f), encoding='utf-8')))[1:]]
            pfx = pfx or next((re.match(r'^(.*-)\d+$', r[0]).group(1) for r in pool if r and re.match(r'^.*-\d+$', r[0] or '')), None)
        nxt = max([int(re.search(r'(\d+)$', r[0]).group(1)) for r in pool if r and re.search(r'\d+$', r[0] or '')] + [0]) + 1
        nxt = max(nxt, a.start or 0)
        new = []
        for r in body:
            vals = {}
            for j, t in m.items():   # несколько колонок файла в одну — через пробел
                v = S(r[j])
                if v: vals[t] = (vals[t] + ' ' + v) if vals.get(t) else v
            if sum(1 for v in vals.values() if v) < 2: continue
            for j in LINKC:
                u = S(r[j]).replace('\xa0', '').strip()
                if re.match(r'^https?://', u): vals['Лист'] = (vals['Лист'] + '; ' + u) if vals.get('Лист') else u
            uniq.add((rz,) + tuple(S(c) for c in r if S(c)))
            if 'Год' in head and not vals.get('Год'):
                y = re.search(r'\b(1[5-9]\d\d)\b', vals.get('Дата', '')); vals['Год'] = y.group(1) if y else ''
            vals['ID'] = f'{pfx}{nxt:04d}'; nxt += 1
            if 'Проверено' in head: vals['Проверено'] = '' if a.ai else 'да'
            new.append([vals.get(t, '') for t in head])
        if not new: continue
        d = done.setdefault(fname, {'head': head, 'old': old, 'new': [], 'gsheet': gsheet, 'rz': rz, 'path': path, 'had_cols': had_cols})
        d['new'] += new
    if not done: sys.exit('в файле не найдено записей')

    # запись CSV
    for fname, d in done.items():
        if a.dry: continue
        os.makedirs(os.path.dirname(d['path']), exist_ok=True)
        with open(d['path'], 'w', encoding='utf-8', newline='') as f: csv.writer(f).writerows([d['head']] + d['old'] + d['new'])
    # новые строки для Google-таблицы
    os.makedirs(a.out, exist_ok=True); xp = os.path.join(a.out, f'{a.prihod}-novye.xlsx')
    wbo = openpyxl.Workbook(); wbo.remove(wbo.active)
    for fname, d in done.items():
        sh = d['gsheet'] if d['rz'] != 'prihozhane' else (d['gsheet'] if not PJ.get('lists') or all(L['year'] == a.god for L in PJ['lists']) else f"{d['gsheet']} {a.god}")
        if d['rz'] == 'prihozhane':
            L = next((L for L in PJ.get('lists', []) if L['year'] == a.god), None); sh = L['sheet'] if L else sh; d['gsheet'] = sh
        w = wbo.create_sheet(sh[:31])
        if not d['old']: w.append(d['head'])   # нового листа в таблице ещё нет — с заголовком
        for r in d['new']: w.append([str(x) for x in r])
        for row in w.iter_rows():
            for c in row: c.number_format = '@'
    wbo.save(xp)

    # статистика храма, годы, источники, отправитель
    years = set()
    if not a.dry:
        PL = json.load(open(P('data/places.json'), encoding='utf-8')); pl = next(x for x in PL if x['id'] == a.prihod)
        st = pl.setdefault('stats', {'b': 0, 'm': 0, 'd': 0})
        for rz in ('kreshchenija', 'braki', 'pogrebenija', 'obyski', 'prisoedinenija'):
            fp = P('data/parishes', a.prihod, rz + '.csv')
            if os.path.exists(fp):
                rows = list(csv.DictReader(open(fp, encoding='utf-8'))); st[RAZDEL[rz][3]] = len(rows)
                years |= {r.get('Год', '') for r in rows if re.fullmatch(r'\d{4}', r.get('Год', ''))}
        if a.vid == 'prihozhane':
            d = next(iter(done.values())); rows = d['old'] + d['new']; H = d['head']; ix = {h: i for i, h in enumerate(H)}
            cnt = collections.OrderedDict()
            for r in rows:
                k = r[ix['Населённый пункт']] if 'Населённый пункт' in ix else ''
                c = cnt.setdefault(k, {'hh': set(), 'm': 0, 'f': 0, 'l': []})
                if 'Двор' in ix and r[ix['Двор']]: c['hh'].add(r[ix['Двор']])
                sx = r[ix['Пол']].upper()[:1] if 'Пол' in ix else ''
                if sx in ('М', 'Ж'): c['m' if sx == 'М' else 'f'] += 1
                if 'Лист' in ix and r[ix['Лист']] and r[ix['Лист']] not in c['l']: c['l'].append(r[ix['Лист']])
            mp = P('data/parishes', a.prihod, f'mesta-{a.god}.csv')
            if not os.path.exists(mp):
                with open(mp, 'w', encoding='utf-8', newline='') as f:
                    w = csv.writer(f); w.writerow(['Как в источнике', 'Тип', 'Название (бел. латинка)', 'Дворов', 'Душ м.', 'Душ ж.', 'Листы'])
                    for k, c in cnt.items(): w.writerow([k, '', '', len(c['hh']) or '', c['m'], c['f'], ', '.join(c['l'][:1] + c['l'][-1:]) if len(c['l']) > 1 else ''.join(c['l'])])
            if not any(L['year'] == a.god for L in PJ.get('lists', [])):   # новый список — в Google-таблицу и лист мест
                wbo = openpyxl.load_workbook(xp); w = wbo.create_sheet(('Места' if not PJ.get('lists') else f'Места {a.god}')[:31])
                for r in csv.reader(open(mp, encoding='utf-8')): w.append(r)
                wbo.save(xp)
            lists = PJ.setdefault('lists', [])
            if not any(L['year'] == a.god for L in lists):
                lists.append({'year': a.god, 'sheet': d['gsheet'], 'places': 'Места' if len(lists) == 0 else f'Места {a.god}',
                              'csv': f'data/parishes/{a.prihod}/prihozhane-{a.god}.csv', 'placesCsv': f'data/parishes/{a.prihod}/mesta-{a.god}.csv'})
                lists.sort(key=lambda L: L['year'])
            pl['lists'] = [L['year'] for L in lists]
            pl['listStats'] = {'year': a.god, 'people': len(rows), 'hh': sum(len(c['hh']) for c in cnt.values()), 'places': len(cnt)}
            years.add(a.god)
        if years:   # годы храма — весь охват (прежние «1725–1797» расширяются новыми книгами)
            import re as _re
            ys = sorted(years | set(_re.findall(r'\d{4}', str(pl.get('years', '')))))
            pl['years'] = ys[0] if len(ys) == 1 else f'{ys[0]}–{ys[-1]}'
        json.dump(PL, open(P('data/places.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        recs = {'kreshchenija': 'крещения', 'braki': 'браки', 'pogrebenija': 'погребения', 'obyski': 'брачные обыски', 'prisoedinenija': 'присоединившиеся', 'prihozhane': 'прихожане'}
        ny = sorted({r[d['head'].index('Год')] for d in done.values() if 'Год' in d['head'] for r in d['new'] if r[d['head'].index('Год')]} | ({a.god} if a.god else set()))
        yrs = (ny[0] if len(ny) == 1 else f'{ny[0]}–{ny[-1]}') if ny else ''
        PJ.setdefault('sources', []).append({'code': a.delo or '(шифр не установлен)', 'years': yrs,
                                            'records': ', '.join(f"{recs[d['rz']]} {len(d['new'])}" for d in done.values()), 'link': a.link})
        what_ru = {'metriki': 'метрические книги', 'obyski': 'брачные обыски', 'prihozhane': 'список прихожан'}[a.vid] + (f' {yrs}' if yrs else '')
        what_be = {'metriki': 'метрычныя кнігі', 'obyski': 'шлюбныя вобыскі', 'prihozhane': 'спіс парафіян'}[a.vid] + (f' {yrs}' if yrs else '')
        what_en = {'metriki': 'metric books', 'obyski': 'marriage inquiries', 'prihozhane': 'list of parishioners'}[a.vid] + (f', {yrs}' if yrs else '')
        snd = {'name': a.sender, 'sex': a.sex, 'sec': 'lists' if a.vid == 'prihozhane' else 'records', 'what': {'ru': what_ru, 'be': what_be, 'en': what_en}}
        if a.uid: snd['uid'] = a.uid
        add = [snd]
        for x in a.also:   # индекс прислали вдвоём (и больше)
            nm, uid, sx = (x.split('|') + ['', ''])[:3]
            o = dict(snd, name=nm.strip(), sex=(sx.strip() or 'm')); o.pop('uid', None)
            if uid.strip(): o['uid'] = uid.strip()
            add.append(o)
        for o in add: add_sender(PJ, o)
        open(pj, 'w', encoding='utf-8').write(json.dumps(PJ, ensure_ascii=False, indent=1) + '\n')
    n = sum(len(d['new']) for d in done.values())
    print('колонки: ' + ' | '.join(maplog) + (f' | пропущены листы: {skipped_sheets}' if skipped_sheets else ''))
    print(json.dumps({'key': a.prihod, 'kind': 'parish', 'rows': n, 'uniq': len(uniq), 'place': 'p:' + a.prihod, 'sheet': PJ.get('sheet', ''),
                      'xlsx': xp, 'append': [{'sheet': d['gsheet'], 'rows': len(d['new']), 'first_id': d['new'][0][0], 'had': len(d['old']), 'newSheet': not d['old'],
                                 'newCols': d['head'][d['had_cols']:] if d['old'] else []} for d in done.values()],
                      'what': what_ru if not a.dry else a.vid}, ensure_ascii=False))


if __name__ == '__main__':
    main()
