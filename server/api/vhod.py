"""Проверка входа (как checkUser в Apps Script): ID-токен Firebase сайта проверяется подписью Google
(проект janka-9fc86). Пускаем только с подтверждённой почтой. Проверенный токен помним 30 минут."""
import hashlib, time
from google.oauth2 import id_token
from google.auth.transport import requests as greq

PROJECT = 'janka-9fc86'
_req = greq.Request()
_cache = {}


def check_user(token):
    if not token or not isinstance(token, str) or len(token) > 5000: return None
    k = hashlib.sha256(token.encode()).hexdigest()
    hit = _cache.get(k)
    if hit and hit[0] > time.time(): return hit[1]
    try:
        c = id_token.verify_firebase_token(token, _req, audience=PROJECT)
    except Exception:
        return None
    if not c or c.get('iss') != f'https://securetoken.google.com/{PROJECT}' or not c.get('email_verified'): return None
    u = {'localId': c.get('user_id') or c.get('sub'), 'displayName': c.get('name') or '', 'email': c.get('email') or '', 'emailVerified': True}
    if len(_cache) > 5000: _cache.clear()
    _cache[k] = (min(time.time() + 1800, float(c.get('exp', 0))), u)
    return u
