#!/usr/bin/env python3
"""Указатель поиска из базы (03.12.2026): та же страница poisk.html?build=1&src=db в безголовом Chromium на сервере —
правила разбора строк сайта, но листы Google-таблиц берутся из базы (API на 127.0.0.1:8100), а не из запасных копий.
Результат — /srv/janka/poisk/idx.json (атомарно); API поиска перечитывает его сам. Запускается синхронизацией,
когда в базе что-то изменилось, и после ночного импорта.
"""
import asyncio, json, os, socket, subprocess, sys, time, urllib.request
REPO, OUT = '/srv/janka/repo', '/srv/janka/poisk/idx.json'
API = 'https://api.jankaby.com/'


def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


async def build(port):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--no-sandbox'])
        pg = await b.new_page(locale='ru-RU')

        async def route(r):
            u = r.request.url
            if u.startswith(f'http://127.0.0.1:{port}/assets/js/poisk.js'):   # пока на сайте старый poisk.js — тот же режим «из базы» подставляем здесь
                js = open(f'{REPO}/assets/js/poisk.js', encoding='utf-8').read()
                if "src') === 'db'" not in js:
                    js = js.replace("await pool(jobs, 10, async (j) => { parts[j.key] = j.make(await j.local());",
                                    "await pool(jobs, 10, async (j) => { parts[j.key] = j.make(await (j.sheet ? j.sheet().catch(() => j.local()) : j.local()));")
                return await r.fulfill(status=200, body=js, headers={'Content-Type': 'application/javascript; charset=utf-8'})
            if u.startswith(f'http://127.0.0.1:{port}'): return await r.continue_()
            if u.startswith(API):   # обращения сайта к API — на местный API, минуя интернет
                try:
                    with urllib.request.urlopen('http://127.0.0.1:8100/' + u[len(API):], timeout=60) as x:
                        return await r.fulfill(status=x.status, body=x.read(), headers={'Content-Type': x.headers.get('Content-Type', 'text/plain'), 'Access-Control-Allow-Origin': '*'})
                except Exception:
                    return await r.fulfill(status=502, body=b'')
            await r.abort()
        await pg.route('**/*', route)
        await pg.goto(f'http://127.0.0.1:{port}/poisk.html?build=1&src=db')
        await pg.wait_for_function('!!window.__POISK_IDX', timeout=900000)
        s = await pg.evaluate('window.__POISK_IDX')
        await b.close()
        return s


def main():
    t = time.time(); port = free_port()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(0.8); s = asyncio.run(build(port))
    finally:
        srv.terminate()
    X = json.loads(s)
    if len(X['R']) < 100000: sys.exit(f'указатель подозрительно мал: {len(X["R"])} строк — не заменяю')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT + '.tmp', 'w', encoding='utf-8').write(json.dumps(X, ensure_ascii=False, separators=(',', ':')))
    os.replace(OUT + '.tmp', OUT)
    print(f"указатель из базы: {len(X['R'])} строк, {len(X['K'])} источников, {round(os.path.getsize(OUT) / 1e6, 1)} МБ, {round(time.time() - t)} с")


if __name__ == '__main__':
    main()
