"""РС Озеричина 1811, 1834, 1850, 1858 (Kanstancin Ładućka, ручная читка, 05.12.2026) — в общий документ azr-rev (1795 уже на сайте).

Шаг 1 (conv): файл отправителя (бел. колонки) → вход шаблона РС /home/claude/work/azr-<год>.xlsx.
  «Узрост» + «Год запісу»: год = год ревизии → «Лета в <год>»; год прошлой ревизии → «Лета последней ревизии»;
  другой год (доп. записи) → «Лета в <год>» и в категории «по записи <год> г.» (год рождения пересчитывается в шаге 2).
  «Двор» в 1858 стоит только у первого в дворе — протягивается вниз. Строки без имени и фамилии (пустые номера) пропускаются.
  Не выводятся (пометки исследователя): номера дворов других ревизий, «сямейства», «нататкі», даты рождения/крещения/смерти/брака.
Шаг 2 (post): «Пол» — по белорусскому родству, иначе по имени; год рождения доп. записей; итоги М/Ж и счётчики места.
"""
import csv, io, json, os, re, sys
import openpyxl

YEARS = {1811: 1795, 1834: 1816, 1850: 1834, 1858: 1850}
FILES = {1811: '6f2cda89-___1811.xlsx', 1834: '45965417-___1834.xlsx', 1850: '47060aaa-___1850.xlsx', 1858: '70c55c19-___1858.xlsx'}
UP, WORK, R = '/mnt/user-data/uploads/', '/home/claude/work/', '/home/claude/janka/'
S = lambda v: '' if v is None else re.sub(r'\.0$', '', str(v)).strip()

F_REL = ('жонка', 'дачка', 'сястра', 'маці', 'цешча', 'падчарка', 'гаспадыня', 'мачыха', 'цётка', 'бабка', 'браціха', 'братава', 'сваця', 'ўнучка', 'пляменніца')
F_NAME = set("Ёўга Агапа Агата Аксеня Акула Алена Алеся Аліна Антося Аўдоця Барбара Барбуха Вера Вольга Віктося Ганна Грыпіна Домна Ева Зеня Зося Караліна "
             "Кацярына Кляра Лукера Луцэя Любоў Ліза Магдалена Маланка Маланя Мар'я Марцэля Марына Матруна Міхаліна Наста Наталя Паладзя Параска Паўліна "
             "Прузына Рожа Тарэса Таццяна Тэкля Уляна Хадора Хвіліна Хоўра Хрысціна Хіма Юста Язэпа".split())
def sex(rel, name, y=0):
    rel = rel.lower()
    if any(w in rel for w in F_REL): return 'Ж'
    amb = '(' in rel or rel in ('', '?', '-')
    if not amb or y == 1811: return 'М'   # 1811 — сказка только о мужчинах (Акула — Акила)
    n = (name.split() or [''])[0]
    if n in F_NAME: return 'Ж'
    return 'М'

def conv():
    stat = {}
    for y, prev in YEARS.items():
        ws = openpyxl.load_workbook(UP + FILES[y], data_only=False).worksheets[0]
        g = list(ws.iter_rows(values_only=True)); H = [S(h) for h in g[0]]
        c = {k: H.index(k) for k in ('Двор', 'Прозвішча', 'Імя', 'Імя па бацьку', 'дачыненне', 'Узрост', 'Год запісу')}
        out = [['Населённый пункт', 'Имение', 'Двор', 'Фамилия', 'Имя', 'Вид родства', 'Лета последней ревизии', f'Лета в {y}', 'Пол (бел.)', 'Год записи']]
        dv = ''; other = 0
        for r in g[1:]:
            r = list(r) + [None] * 40
            fam, nm, ot = S(r[c['Прозвішча']]), S(r[c['Імя']]), S(r[c['Імя па бацьку']])
            if not (fam or nm): continue
            if S(r[c['Двор']]): dv = S(r[c['Двор']])
            age, gz = S(r[c['Узрост']]), S(r[c['Год запісу']])
            est = ''
            if gz == str(prev): pa, na = age, ''
            else:
                pa, na = '', age
                if re.fullmatch(r'\d{4}', gz) and gz != str(y): est = f'по записи {gz} г.'; other += 1
            rel = S(r[c['дачыненне']])
            out.append(['Азярычына', est, dv, fam, ' '.join(x for x in (nm, ot) if x), rel, pa, na, sex(rel, nm, y), gz])
        wb = openpyxl.Workbook(); w = wb.active; w.title = f'РС {y}'
        for row in out: w.append(row)
        wb.save(f'{WORK}azr-{y}.xlsx'); stat[y] = (len(out) - 1, other)
    print(stat)

def post():
    zp = R + 'data/docs/azr-rev/zhiteli.csv'
    rows = list(csv.DictReader(open(zp, encoding='utf-8'))); head = list(rows[0].keys())
    for y in YEARS:
        src = list(openpyxl.load_workbook(f'{WORK}azr-{y}.xlsx').worksheets[0].iter_rows(values_only=True))[1:]
        mine = [x for x in rows if x['Ревизия'] == str(y)]
        assert len(mine) == len(src), (y, len(mine), len(src))
        for x, s in zip(mine, src):
            assert x['Имя'] == (S(s[4]).split(None, 1) or [''])[0]
            x['Пол'] = s[8]
            gz, age = S(s[9]), S(s[7])
            if gz and gz not in (str(y), str(YEARS[y])):
                x['Год рожд. (расч.)'] = str(int(gz) - int(age)) if re.fullmatch(r'\d+', age) and re.fullmatch(r'\d+', gz) else ''
    s = io.StringIO(); w = csv.DictWriter(s, head, lineterminator='\r\n'); w.writeheader(); w.writerows(rows)
    open(zp, 'w', encoding='utf-8', newline='').write(s.getvalue())
    # итоги (наличные: возраст ныне, не выбыл) и счётчики места
    ip = R + 'data/docs/azr-rev/itogi.csv'
    it = list(csv.DictReader(open(ip, encoding='utf-8'))); ih = list(it[0].keys())
    for t in it:
        if int(t['Ревизия']) in YEARS:
            rs = [x for x in rows if x['Ревизия'] == t['Ревизия'] and x['Лет ныне'] and not x['Выбыл']]
            t['М'] = sum(1 for x in rs if x['Пол'] == 'М'); t['Ж'] = sum(1 for x in rs if x['Пол'] == 'Ж')
    s = io.StringIO(); w = csv.DictWriter(s, ih, lineterminator='\r\n'); w.writeheader(); w.writerows(it)
    open(ip, 'w', encoding='utf-8', newline='').write(s.getvalue())
    vp = R + 'data/villages.json'; V = json.load(open(vp, encoding='utf-8'))
    for v in V:
        if v['id'] == 'aziarycyna':
            for rv in v['revisions']:
                if rv['key'].startswith('azr-rev-') and int(rv['year']) in YEARS:
                    rs = [x for x in rows if x['Ревизия'] == str(rv['year'])]
                    rv['m'] = sum(1 for x in rs if x['Пол'] == 'М'); rv['f'] = sum(1 for x in rs if x['Пол'] == 'Ж')
                    print(rv)
    json.dump(V, open(vp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    {'conv': conv, 'post': post}[sys.argv[1]]()
