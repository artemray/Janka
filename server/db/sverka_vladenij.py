#!/usr/bin/env python3
"""Сверка «владельцы из базы = владельцы из Apps Script» (03.12.2026): сервер спрашивает нынешний Apps Script (owners,
открытый запрос) и сравнивает с тем, что считает сам, поле в поле. Отчёт — /srv/janka/sverka-vladenij.json и вывод.
Сначала подтягивает свежую таблицу правок (синхронизация), чтобы сравнивать одно и то же состояние."""
import json, os, re, subprocess, sys, urllib.request
sys.path.insert(0, '/opt/janka/api')
import vladenija as V

DB = open('/etc/janka/db.env').read().split('=', 1)[1].strip()
cfg = open('/srv/janka/repo/assets/js/firebase-config.js', encoding='utf-8').read()
URL = re.search(r"JANKA_EDITS\s*=\s*'([^']+)'", cfg).group(1)
subprocess.run(['/opt/janka/venv/bin/python', '/opt/janka/db/sinhron.py'], capture_output=True, timeout=1800)
rq = urllib.request.Request(URL, data=json.dumps({'action': 'owners'}).encode(), headers={'Content-Type': 'text/plain;charset=utf-8'})
gs = json.loads(urllib.request.urlopen(rq, timeout=120).read())
db = V.build(DB)
diffs = []


def cmp(path, a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a: diffs.append(f'{path}.{k}: только в базе = {json.dumps(b[k], ensure_ascii=False)[:120]}')
            elif k not in b: diffs.append(f'{path}.{k}: только в Apps Script = {json.dumps(a[k], ensure_ascii=False)[:120]}')
            else: cmp(f'{path}.{k}', a[k], b[k])
    elif isinstance(a, list) and isinstance(b, list) and path == 'osm':
        if sorted(map(str, a)) != sorted(map(str, b)): diffs.append(f'{path}: состав разный ({len(a)} и {len(b)})')
        elif a != b: diffs.append(f'{path}: тот же состав, другой порядок')
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if abs(a - b) > 1e-6: diffs.append(f'{path}: Apps Script {a} ≠ база {b}')
    elif a != b:
        diffs.append(f'{path}: Apps Script {json.dumps(a, ensure_ascii=False)[:80]} ≠ база {json.dumps(b, ensure_ascii=False)[:80]}')


for k in ['owners', 'kal', 'people', 'places', 'osm', 'newp', 'gk', 'sostav', 'volosti']:
    cmp(k, gs.get(k), db.get(k))
rep = {'owners': len(gs.get('owners', {})), 'people': len(gs.get('people', {})), 'rashozhdenij': len(diffs), 'podrobno': diffs[:200]}
json.dump(rep, open('/srv/janka/sverka-vladenij.json', 'w'), ensure_ascii=False, indent=1)
print(f"владений {rep['owners']}, людей с владениями {rep['people']}, расхождений {len(diffs)}")
for d in diffs[:40]: print(' ', d)
