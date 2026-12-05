"""Дореформенная орфография → современная (решение Артёма 05.12.2026): ѣ→е, і/ї→и, ѳ→ф, ѵ→и, ъ на конце слова — убрать."""
import csv, re, sys, collections
def sovr(t):
    if not t: return t
    t = t.replace('ѣ', 'е').replace('Ѣ', 'Е').replace('і', 'и').replace('І', 'И').replace('ї', 'и').replace('ѳ', 'ф').replace('Ѳ', 'Ф').replace('ѵ', 'и').replace('Ѵ', 'И')
    return re.sub(r'(?<=[А-Яа-яЁё])[ъЪ](?![А-Яа-яЁё])', '', t)
if __name__ == '__main__':
    f = sys.argv[1]; R = list(csv.reader(open(f, encoding='utf-8'))); H = R[0]
    cols = [H.index(c) for c in ('Населённый пункт', 'Как написано', 'Сословие', 'Имя', 'Отчество', 'Фамилия (в записи)', 'Фамилия двора', 'Отношение к главе') if c in H]
    n = 0; ex = []
    for r in R[1:]:
        old = list(r)
        for i in cols: r[i] = sovr(r[i])
        if r != old: n += 1; len(ex) < 12 and ex.append((old[H.index('Как написано')], r[H.index('Как написано')]))
    csv.writer(open(f, 'w', encoding='utf-8', newline='')).writerows(R)
    left = sum(1 for r in R[1:] for i in cols if re.search('[ѣіїѳѵѢІЇѲѴ]|[а-я]ъ\\b', r[i]))
    print('изменено строк', n, 'осталось старых букв', left); [print(' ', a, '→', b) for a, b in ex]
