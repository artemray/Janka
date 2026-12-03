#!/usr/bin/env python3
"""Отправка писем из очереди (pochta_ochered) через Brevo — раз в минуту (служба janka-pochta.timer).
Письма кладёт туда скрипт записи (MailApp.sendEmail в Apps Script → очередь). Только из живой базы: из пробы письма не уходят.
Отправитель — «Янка | Janka» <noreply@jankaby.com> (домен jankaby.com подтверждён в Brevo 03.12.2026).
Ключ — /etc/janka/brevo.key (секрет GitHub BREVO_API_KEY). Ошибка — до 5 попыток, потом письмо остаётся с пометкой.
  pochta.py            — отправить очередь
  pochta.py proverka   — проверить ключ (без отправки)
  pochta.py test       — пробное письмо на почту владельца аккаунта Brevo (адрес берётся у Brevo, в репозитории его нет)"""
import json, os, subprocess, sys, urllib.request, urllib.error

KEYF = '/etc/janka/brevo.key'
LIVE = open('/etc/janka/db.env').read().split('=', 1)[1].strip()
SENDER = {'name': 'Янка | Janka', 'email': 'noreply@jankaby.com'}


def q(sql):
    r = subprocess.run(['psql', LIVE, '-XAt', '-v', 'ON_ERROR_STOP=1', '-c', sql], capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr[:300])
    return r.stdout.strip()


def lit(s): return "'" + str(s).replace("'", "''") + "'"


def brevo(path, body=None):
    key = open(KEYF).read().strip()
    rq = urllib.request.Request('https://api.brevo.com/v3' + path, data=json.dumps(body).encode() if body is not None else None,
                                headers={'api-key': key, 'accept': 'application/json', 'content-type': 'application/json'}, method='POST' if body is not None else 'GET')
    try:
        with urllib.request.urlopen(rq, timeout=30) as r: return r.status, json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        return e.code, {'message': e.read().decode('utf-8', 'replace')[:300]}


if not os.path.exists(KEYF): print('нет ключа Brevo (/etc/janka/brevo.key)'); sys.exit(0)
arg = sys.argv[1:]
if arg[:1] == ['proverka']:
    code, j = brevo('/account')
    print(f"Brevo: ключ {'работает' if code == 200 else 'не прошёл проверку'} (HTTP {code}{', тариф ' + str((j.get('plan') or [{}])[0].get('type', '')) if code == 200 else ', ' + j.get('message', '')[:120]})")
    sys.exit(0)
if arg[:1] == ['test']:
    code, j = brevo('/account')
    if code != 200 or not j.get('email'): print(f'пробное письмо: адрес владельца Brevo не получен (HTTP {code}) — у ключа нет права Account: Read?'); sys.exit(0)
    q(f"INSERT INTO pochta_ochered (komu, ot_imeni, tema, tekst) VALUES ({lit(j['email'])}, 'Янка | Janka', 'Проверка почты сервера «Янки»', "
      f"'Это пробное письмо: сервер сайта «Янка | Janka» отправляет уведомления через Brevo.\n\nОтвечать на него не нужно.')")

rows = q("SELECT coalesce(json_agg(x ORDER BY id), '[]') FROM (SELECT id, komu, ot_imeni, tema, tekst FROM pochta_ochered "
         "WHERE otpravleno IS NULL AND popytok < 5 ORDER BY id LIMIT 50) x")
sent = bad = 0
for m in json.loads(rows or '[]'):
    code, j = brevo('/smtp/email', {'sender': SENDER, 'to': [{'email': m['komu']}], 'subject': m['tema'] or '(без темы)', 'textContent': m['tekst'] or ''})
    if code in (200, 201, 202):
        q(f"UPDATE pochta_ochered SET otpravleno = now(), popytok = popytok + 1, oshibka = NULL, id_servisa = {lit(j.get('messageId', ''))} WHERE id = {m['id']}"); sent += 1
    else:
        q(f"UPDATE pochta_ochered SET popytok = popytok + 1, oshibka = {lit(f'HTTP {code}: ' + j.get('message', ''))} WHERE id = {m['id']}"); bad += 1
if sent or bad: print(f'писем отправлено {sent}, не ушло {bad}')
