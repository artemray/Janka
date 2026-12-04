'use strict';
/* Веб-приложение записи «Янки»: тот же протокол, что у Apps Script (POST, тело — JSON, ответ — JSON).
   Адрес снаружи: https://api.jankaby.com/api/gas (Caddy → 127.0.0.1:8200).
   Запросы исполняются строго по одному (скрипт синхронный) — как под LockService в Google. */
const http = require('http');
const G = require('./gas');
const PORT = +process.env.PORT || 8200;
const ORIGINS = ['https://jankaby.com', 'https://www.jankaby.com', 'https://artemray.github.io', 'http://localhost:8765'];

http.createServer((rq, rs) => {
  const o = rq.headers.origin, h = { 'Cache-Control': 'no-store' };
  if (o && ORIGINS.includes(o)) { h['Access-Control-Allow-Origin'] = o; h['Vary'] = 'Origin'; h['Access-Control-Allow-Methods'] = 'POST, GET'; h['Access-Control-Allow-Headers'] = 'Content-Type'; }
  if (rq.method === 'OPTIONS') { rs.writeHead(204, h); return rs.end(); }
  if (rq.method === 'GET') {
    rs.writeHead(200, Object.assign({ 'Content-Type': 'application/json; charset=utf-8' }, h));
    return rs.end(JSON.stringify({ ok: true, rezhim: G.CFG.proba ? 'proba' : 'rabota', listov_v_pamjati: G.store.size }));
  }
  if (rq.method !== 'POST') { rs.writeHead(405, h); return rs.end(); }
  const chunks = []; let n = 0;
  rq.on('data', (c) => { n += c.length; if (n > 2e6) rq.destroy(); else chunks.push(c); });
  rq.on('end', () => {
    let text;
    if (rq.url.split('?')[0] === '/fs') {   /* письма и воспоминания (вместо Firestore) */
      try { text = JSON.stringify(G.FS.handle(JSON.parse(Buffer.concat(chunks).toString('utf8') || '{}'))); }
      catch (e) { text = JSON.stringify({ error: { code: e.code || 'internal', message: String(e.message).slice(0, 200) } }); }
      rs.writeHead(200, Object.assign({ 'Content-Type': 'application/json; charset=utf-8' }, h)); return rs.end(text);
    }
    try { text = G.run(Buffer.concat(chunks).toString('utf8')); }
    catch (e) { console.error(e); text = JSON.stringify({ ok: false, err: 'server', msg: String(e.message).slice(0, 300) }); }
    rs.writeHead(200, Object.assign({ 'Content-Type': 'application/json; charset=utf-8' }, h));
    rs.end(text);
  });
}).listen(PORT, '127.0.0.1', () => {
  console.log(`запись «Янки»: 127.0.0.1:${PORT}, режим ${G.CFG.proba ? 'проба' : 'работа'}`);
  /* прогрев после запуска: листы в память, рейтинг и владельцы — в кэш (первые посетители не ждут) */
  setTimeout(() => { ['owners', 'rating', 'vesti', 'okrecs'].forEach((a) => { try { G.run(JSON.stringify({ action: a })); } catch (e) {} }); }, 100);
  /* начисления и назначения после загрузок (data/operacii/*.json) — раз в 3 минуты */
  const op = () => { try { G.operaciiObhod(); } catch (e) { console.error('операции:', String(e.message).slice(0, 200)); } };
  setTimeout(op, 60e3); setInterval(op, 180e3);
});
