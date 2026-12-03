#!/usr/bin/env python3
"""Разовая отладка (03.12.2026): колонки листа «Люди» и сколько тегов — без почт, имён и UID."""
import json, subprocess
LIVE = open('/etc/janka/db.env').read().split('=', 1)[1].strip()
P = '1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g'
q = lambda sql: subprocess.run(['psql', LIVE, '-XAt', '-c', sql], capture_output=True, text=True).stdout.strip()
print('колонки:', q(f"SELECT array_to_json(kolonki) FROM listy WHERE istochnik='{P}' AND list='Люди'"))
print('людей:', q(f"SELECT count(*) FROM stroki WHERE istochnik='{P}' AND list='Люди' AND removed_at IS NULL"))
print('с тегом:', q(f"SELECT count(*) FROM stroki WHERE istochnik='{P}' AND list='Люди' AND removed_at IS NULL AND coalesce(dannye->>'Тег','')<>''"))
print('тег сменён:', q(f"SELECT count(*) FROM stroki WHERE istochnik='{P}' AND list='Люди' AND removed_at IS NULL AND coalesce(dannye->>'Тег сменён','')<>''"))
print('повторы тегов:', q(f"SELECT count(*) FROM (SELECT lower(dannye->>'Тег') t FROM stroki WHERE istochnik='{P}' AND list='Люди' AND removed_at IS NULL AND coalesce(dannye->>'Тег','')<>'' GROUP BY 1 HAVING count(*)>1) x"))
print('примеры (только теги):', q(f"SELECT string_agg(t, ' ') FROM (SELECT dannye->>'Тег' t FROM stroki WHERE istochnik='{P}' AND list='Люди' AND removed_at IS NULL AND coalesce(dannye->>'Тег','')<>'' ORDER BY random() LIMIT 12) x"))
print('версий строк «Люди» за час:', q(f"SELECT count(*) FROM versii v JOIN stroki s ON s.id=v.stroka WHERE s.istochnik='{P}' AND s.list='Люди' AND v.t > now() - interval '1 hour'") or '?')
