#!/usr/bin/env python3
"""Сводка ошибок сервера за N дней (04.12.2026): журнал записи, почта, журналы служб.
Только итоги и обезличенные строки: почты, UID, числа и длинные значения заменяются (журнал задач GitHub публичный).
  oshibki.py [дней=3]
"""
import json, re, subprocess, sys
from collections import Counter

D = int(sys.argv[1]) if len(sys.argv) > 1 else 3
LIVE = open('/etc/janka/db.env').read().split('=', 1)[1].strip()


def q(sql):
    r = subprocess.run(['psql', LIVE, '-XAt', '-F', '\t', '-c', sql], capture_output=True, text=True)
    return r.stdout.strip() if not r.returncode else 'ошибка psql: ' + r.stderr.strip()[:200]


def norm(s, n=170):
    s = str(s or '')
    s = re.sub(r'(?i)\b\w+://[^\s/]*@\S*', '‹адрес с паролем›', s)   # строки подключения — никогда в журнал
    s = re.sub(r'(?i)(password|пароль|key|token)\S*\s*[=:]\s*\S+', r'\1=‹…›', s)
    s = re.sub(r'[^\s"\'@<>]+@[^\s"\'@<>]+\.[A-Za-z]{2,}', '•@•', s)
    s = re.sub(r'\b[A-Za-z0-9]{28}\b', '‹uid›', s)
    s = re.sub(r'eyJ[\w.-]+', '‹токен›', s)
    s = re.sub(r'"[^"]{25,}"', '"…"', s)
    s = re.sub(r'\d+', '#', s)
    return re.sub(r'\s+', ' ', s).strip()[:n]


W = f"t > now() - interval '{D} days'"
print(f'== журнал записи за {D} дн.: запросов по статусам')
print(q(f"SELECT status, count(*) FROM zapis_zhurnal WHERE {W} GROUP BY 1 ORDER BY 2 DESC"))
print('== ответы с ошибкой (действие · err · сообщение: сколько)')
rows = q(f"SELECT action, coalesce(otvet->>'err',''), coalesce(otvet->>'msg', otvet->>'raw', '') FROM zapis_zhurnal WHERE {W} AND (otvet->>'ok') = 'false'")
c = Counter()
for ln in rows.splitlines():
    p = (ln.split('\t') + ['', '', ''])[:3]; c[(p[0], p[1], norm(p[2], 120))] += 1
for (a, e, m), n in c.most_common(40): print(f'  {n:5} · {a} · {e} · {m}')
print('== запросы без ответа (prinjat) и ошибки записи в базу — по действиям')
print(q(f"SELECT status, action, count(*), min(t)::text, max(t)::text FROM zapis_zhurnal WHERE {W} AND status IN ('prinjat','oshibka_zapisi') GROUP BY 1,2 ORDER BY 3 DESC"))
print('== ошибки скрипта в журнале (error: …), по видам')
c = Counter()
for ln in q(f"SELECT action, zhurnal FROM zapis_zhurnal WHERE {W} AND zhurnal ~* '(error|exception|typeerror|referenceerror)'").split('\n'):
    if not ln.strip(): continue
    a, _, z = ln.partition('\t')
    m = re.search(r'(?i)(\w*error\w*[: ].{0,160})', z)
    c[(a, norm(m.group(1) if m else z[:160]))] += 1
for (a, m), n in c.most_common(30): print(f'  {n:5} · {a} · {m}')
print('== медленные запросы (больше 10 с): действие · сколько · худшее, мс')
print(q(f"SELECT action, count(*), max(ms) FROM zapis_zhurnal WHERE {W} AND ms > 10000 GROUP BY 1 ORDER BY 2 DESC LIMIT 15"))
print('== время ответа по действиям (сколько · медиана · 95% · худшее, мс)')
print(q(f"SELECT action, count(*), percentile_disc(0.5) WITHIN GROUP (ORDER BY ms), percentile_disc(0.95) WITHIN GROUP (ORDER BY ms), max(ms) FROM zapis_zhurnal WHERE {W} AND ms IS NOT NULL GROUP BY 1 ORDER BY 2 DESC LIMIT 25"))
print('== почта: отправлено / с ошибкой / в очереди')
print(q(f"SELECT count(*) FILTER (WHERE otpravleno IS NOT NULL), count(*) FILTER (WHERE oshibka IS NOT NULL AND otpravleno IS NULL), count(*) FILTER (WHERE otpravleno IS NULL AND oshibka IS NULL) FROM pochta_ochered WHERE {W}"))
c = Counter(norm(x, 120) for x in q(f"SELECT oshibka FROM pochta_ochered WHERE {W} AND oshibka IS NOT NULL").splitlines() if x.strip())
for m, n in c.most_common(10): print(f'  {n:5} · {m}')
for unit in ('janka-zapis', 'janka-api', 'janka-sinhron', 'janka-pochta', 'janka-kopija', 'caddy', 'postgresql@16-main'):
    r = subprocess.run(['journalctl', '-u', unit, '--since', f'-{D}d', '-p', 'warning', '-o', 'cat', '--no-pager'], capture_output=True, text=True)
    c = Counter(norm(x) for x in r.stdout.splitlines() if x.strip())
    st = subprocess.run(['systemctl', 'show', unit, '-p', 'NRestarts,ActiveState', '--value'], capture_output=True, text=True).stdout.split()
    print(f'== служба {unit} ({" / ".join(st)}): предупреждений и ошибок {sum(c.values())}')
    for m, n in c.most_common(15): print(f'  {n:5} · {m}')
    if unit in ('janka-sinhron', 'janka-api', 'janka-zapis'):   # их print/console.error уходит в обычный уровень — ищем слова ошибок
        r = subprocess.run(['journalctl', '-u', unit, '--since', f'-{D}d', '-o', 'cat', '--no-pager'], capture_output=True, text=True)
        c = Counter(norm(x) for x in r.stdout.splitlines() if re.search(r'(?i)error|ошибк|traceback|exception|failed|не удал|timeout', x))
        if c: print(f'  (строки со словами ошибок: {sum(c.values())})')
        for m, n in c.most_common(15): print(f'  {n:5} · {m}')
print('== подробно: сколько разных людей (без UID) по ошибочным действиям')
print(q(f"SELECT action, otvet->>'err', count(*), count(DISTINCT uid), count(*) FILTER (WHERE coalesce(uid,'')='') FROM zapis_zhurnal WHERE {W} AND (otvet->>'ok')='false' GROUP BY 1,2 ORDER BY 3 DESC"))
print('== person: запросов по часам (последние 30 ч), UID в запросе в среднем, вошедших / гостей')
print(q(f"SELECT to_char(date_trunc('hour', t AT TIME ZONE 'Europe/Belgrade'),'DD HH24'), count(*), round(avg(jsonb_array_length(coalesce(zapros->'uids','[]'::jsonb))),1), count(*) FILTER (WHERE coalesce(uid,'')<>'') FROM zapis_zhurnal WHERE action='person' AND t > now()-interval '30 hours' GROUP BY 1 ORDER BY 1"))
print('== person: одинаковых наборов UID подряд (повторы одного запроса), топ-5 по числу повторов')
print(q(f"SELECT count(*), jsonb_array_length(zapros->'uids') FROM zapis_zhurnal WHERE action='person' AND {W} GROUP BY md5((zapros->'uids')::text), 2 ORDER BY 1 DESC LIMIT 5"))
print('== всего действий по часам за сутки (все виды)')
print(q("SELECT to_char(date_trunc('hour', t AT TIME ZONE 'Europe/Belgrade'),'DD HH24'), count(*) FROM zapis_zhurnal WHERE t > now()-interval '24 hours' GROUP BY 1 ORDER BY 1"))
r = subprocess.run(['journalctl', '-u', 'janka-api', '--since', f'-{D}d', '-o', 'short-iso', '--no-pager', '-g', 'AdminShutdown|Internal Server Error'], capture_output=True, text=True)
print('== janka-api: когда были ошибки 500 (время)'); print('\n'.join(x[:25] for x in r.stdout.splitlines()[-16:]))
r = subprocess.run(['journalctl', '--since', f'-{D}d', '-o', 'short-iso', '--no-pager', '-u', 'postgresql@16-main', '-u', 'postgresql'], capture_output=True, text=True)
print('== postgres: запуски/остановки'); print('\n'.join(norm(x, 120) for x in r.stdout.splitlines()[-12:]))
r = subprocess.run(['journalctl', '-u', 'janka-zapis', '--since', f'-{D}d', '-o', 'short-iso', '--no-pager', '-g', 'column "status"|janka_proba'], capture_output=True, text=True)
print('== janka-zapis: ошибки janka_proba — когда'); print('\n'.join(x[:25] for x in r.stdout.splitlines()[-6:]))

print('== адреса мест: место сайта и новое место сервера с одним id (страницы склеиваются)')
try:
    V = {v['id'] for v in json.load(open('/srv/janka/repo/data/villages.json', encoding='utf-8'))}
    NP = q("SELECT string_agg(DISTINCT dannye->>(SELECT kolonki[3] FROM listy WHERE istochnik='1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g' AND list='Новые места'), ',') FROM stroki WHERE istochnik='1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g' AND list='Новые места' AND removed_at IS NULL")
    S = json.load(open('/srv/janka/repo/data/mesta-vybor.json', encoding='utf-8')).get('s', {})
    np_ids = {x.strip().replace('v:', '') for x in NP.split(',') if x.strip()}
    clash = sorted(np_ids & V)
    print(f'  совпадений: {len(clash)}' + (': ' + ', '.join(clash[:20]) if clash else ''))
except Exception as e: print('  проверка не удалась:', str(e)[:120])
