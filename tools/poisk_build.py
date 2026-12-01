"""Указатель поиска data/poisk/idx.json (решение автора 01.12.2026: поиск грузился слишком долго — ~340 файлов и ~6 с счёта в браузере).
Собирается той же страницей поиска в режиме poisk.html?build=1 (те же правила разбора строк, что и на сайте) в безголовом Chrome
по запасным копиям репозитория. Запускать при каждой выкладке (входит в tools/added.py, если есть playwright и Chrome)."""
import json, os, subprocess, sys, time, socket, asyncio
R = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p
async def build(port):
    from playwright.async_api import async_playwright
    chrome = next((c for c in ('/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser') if os.path.exists(c)), None)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=chrome, args=['--no-sandbox']) if chrome else await p.chromium.launch()
        pg = await b.new_page(locale='ru-RU')
        async def route(r):
            await (r.continue_() if r.request.url.startswith(f'http://127.0.0.1:{port}') else r.abort())
        await pg.route('**/*', route)
        await pg.goto(f'http://127.0.0.1:{port}/poisk.html?build=1')
        await pg.wait_for_function('!!window.__POISK_IDX', timeout=300000)
        s = await pg.evaluate('window.__POISK_IDX')
        await b.close()
        return s
def main():
    port = free_port()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=R, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(0.8)
        s = asyncio.run(build(port))
    finally:
        srv.terminate()
    X = json.loads(s)
    open(os.path.join(R, 'data/poisk/idx.json'), 'w', encoding='utf-8').write(json.dumps(X, ensure_ascii=False, separators=(',', ':')))
    print(f"poisk idx: {len(X['R'])} строк, {len(X['K'])} источников, {len(X['P'])} мест, {round(os.path.getsize(os.path.join(R, 'data/poisk/idx.json')) / 1e6, 1)} МБ")
if __name__ == '__main__':
    main()
