#!/usr/bin/env python3
"""Разовая отладка: что записал на репетиции (база-проба) не выдуманный человек — действие и цель, без почт и UID (UID → имя)."""
import json, subprocess
LIVE = open('/etc/janka/db.env').read().split('=', 1)[1].strip()
PROBA = LIVE.rsplit('/', 1)[0] + '/janka_proba'
P = '1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g'
q = lambda db, sql: subprocess.run(['psql', db, '-XAt', '-c', sql], capture_output=True, text=True).stdout.strip()
names = json.loads(q(LIVE, f"SELECT coalesce(json_object_agg(dannye->>'UID', dannye->>'Имя'), '{{}}') FROM stroki WHERE istochnik='{P}' AND list='Люди' AND removed_at IS NULL") or '{}')
nm = lambda u: (names.get(u) or '?')[:30] if u else ''
rows = json.loads(q(PROBA, "SELECT coalesce(json_agg(x ORDER BY id), '[]') FROM (SELECT id, to_char(t AT TIME ZONE 'Europe/Belgrade','HH24:MI') t, action, uid, zapros, otvet->>'ok' ok, otvet->>'err' err, izmeneno FROM zapis_zhurnal WHERE uid NOT LIKE 'proba%' AND uid <> '' AND action NOT IN ('me','queue','admin','appointInfo','owners','person','vesti','okrecs','rating','sverka') AND izmeneno IS NOT NULL AND izmeneno <> '[]'::jsonb) x") or '[]')
print(f'записей на репетиции (в копии): {len(rows)}')
for r in rows:
    z = {k: v for k, v in (r['zapros'] or {}).items() if k not in ('token', 'action', 'page', 'sheetId', 'comment', 'why', 'note', 'email')}
    if 'uid' in z: z['uid'] = nm(z['uid'])
    if 'to' in z: z['to'] = nm(z['to'])
    print(f"{r['id']} {r['t']} {nm(r['uid'])}: {r['action']} {json.dumps(z, ensure_ascii=False)[:220]} → {r['ok']}{' ' + r['err'] if r['err'] else ''}")
