"""Где индекс набран вручную (не ИИ-индексация) — для правила о своих правках держателя (решение автора 01.12.2026, план, раздел 3а).

Своя правка держателя на своей земле даёт ему грош только в записях ИИ-индексации. Сервер (Apps Script, кошелёк)
берёт с сайта data/ruchnye.json и не платит за свои прямые правки держателя на этих страницах.
Признак — в описании или источниках страницы храма/места сказано «набран вручную» / «составлен вручную»
(«сверено вручную» — это проверка ИИ-индекса, не ручной набор). Точность — по странице целиком.
Запуск: python3 tools/ruchnye.py (из корня репозитория) — при выкладке новых документов.
"""
import json, glob, os, re

RE = re.compile(r'(?:[Нн]абран|[Сс]оставлен)\s+вручную')
out = []
for kind, pat in (('p', 'data/parishes/*.json'), ('v', 'data/villages/*.json')):
    for f in sorted(glob.glob(pat)):
        try:
            d = json.load(open(f))
        except Exception:
            continue
        if RE.search(json.dumps(d, ensure_ascii=False)):
            out.append(f'{kind}:{os.path.basename(f)[:-5]}')
json.dump({'t': out}, open('data/ruchnye.json', 'w'), ensure_ascii=False, indent=0)
print(len(out), 'страниц с ручным индексом')
