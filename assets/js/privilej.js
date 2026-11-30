/* Привилей (решение автора 29.11.2026): когда человеку дают деревню, храм или уезд (лист «Люди», колонка G),
   при следующем заходе один раз показывается грамота на владение — текст на языке грамот (бел./рус. интерфейс)
   или английский перевод. Что уже показано — localStorage `janka-priv-<uid>` (на каждом устройстве отдельно).
   Данные — ответ сервера «me» (событие janka-me из koshyk.js или кэш вкладки). */
const L3 = (ru, be, en) => (LANG === 'be' ? be : LANG === 'en' ? en : ru);
const MON = ['генваря', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентебря', 'октебря', 'ноября', 'декабря'];
const MON_EN = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const ord = (n) => n + (n % 10 === 1 && n !== 11 ? 'st' : n % 10 === 2 && n !== 12 ? 'nd' : n % 10 === 3 && n !== 13 ? 'rd' : 'th');
let busy = false;

async function names(lands) {
  const [V, P, U] = await Promise.all([loadJSON('data/villages.json').catch(() => []), loadJSON('data/places.json').catch(() => []), loadUezd().catch(() => ({ u: {} }))]);
  const vm = Object.fromEntries(V.map((v) => [v.id, v.name])), pm = Object.fromEntries(P.map((p) => [p.id, p.name]));
  const om = await osmNames(lands);   /* места OSM, которых ещё нет на карте (o:<id>) — как деревня */
  return lands.map((l) => { const [k, id] = l.split(':'); return { k, id, n: k === 'v' ? vm[id] : k === 'p' ? pm[id] : k === 'o' ? om[l] : k === 'w' ? (U.w || {})[id] : (U.u || {})[id] }; }).filter((x) => x.n);
}
const href = (x) => (x.k === 'u' || x.k === 'w' ? '' : targetHref(x.k + ':' + x.id));
const link = (x, label) => (href(x) ? `<a href="${href(x)}">${esc(label)}</a>` : esc(label));
const list = (a, and) => (a.length < 2 ? a[0] : a.slice(0, -1).join(', ') + ` ${and} ` + a[a.length - 1]);

function text(who, f, items, d) {
  if (LANG === 'en') {
    const what = list(items.map((x) => (x.k === 'u' || x.k === 'w' ? 'the ' : x.k === 'p' ? 'the parish of ' : '') + link(x, x.n.en)), 'and');
    const one = items.length === 1, hh = f ? 'her' : 'him';
    return [`We make it known by this Our letter to each and every one whom it may concern.`,
      `In recognition of the faithful and diligent service rendered to Us by ${who}, We, the Grand Duke, of Our princely grace, have granted to ${hh} in perpetual tenure ${what}, to hold the said ${one ? (items[0].k === 'v' ? 'village' : items[0].k === 'p' ? 'parish' : items[0].k === 'w' ? 'volost' : 'district') : 'lands'}, to manage ${one ? 'its' : 'their'} affairs and to look after ${one ? 'its' : 'their'} people.`,
      `In witness whereof We have given this Our letter under Our seal.`,
      `Given in the year of Our Lord ${d.getFullYear()},<br>on the ${ord(d.getDate())} day of ${MON_EN[d.getMonth()]}.`];
  }
  const nm = (x) => (LANG === 'be' ? x.n.be : x.n.ru);
  const acc = (x) => (x.k === 'w' ? nm(x).replace(/ая(\s)/, 'ую$1') : nm(x));   /* «Дудичская волость» → «Дудичскую волость» */
  const what = list(items.map((x) => (x.k === 'p' ? 'парафию ' : '') + link(x, acc(x))), 'и');
  const one = items.length === 1, k = items[0].k;
  const that = one ? (k === 'u' ? 'тотъ поветъ' : k === 'w' ? 'тую волость' : k === 'p' ? 'тую парафию' : 'тую деревню') : 'тые маетности', its = one ? (k === 'u' ? 'его' : 'еи') : 'ихъ';
  return [`Чинимъ знаменито симъ нашимъ листомъ всимъ вобецъ и кождому зособна, кому будетъ потреба того ведати.`,
    `Бачечи верные а пилные службы, которые намъ ${who} ${f ? 'оказала' : 'оказалъ'}, мы, великий князь, з ласки нашое господарское дали есмо ${f ? 'ей' : 'ему'} въ вечное держанье ${what}. Маетъ ${f ? 'она' : 'онъ'} ${that} держати, справы ${its} справовати и людей ${its} доглядати.`,
    `И на то дали есмо ${f ? 'ей' : 'ему'} сесь нашъ листъ з нашою печатью.`,
    `Писанъ лета Божего нароженья ${d.getFullYear()},<br>месеца ${MON[d.getMonth()]}, ${d.getDate()} дня.`];
}

/* шрифт (Google Fonts): Monomakh — полуустав по образцу кириллических книг XVI в. (кириллица и латиница) */
async function fonts() {
  if (!document.getElementById('priv-fonts')) {
    const l = document.createElement('link'); l.id = 'priv-fonts'; l.rel = 'stylesheet';
    l.href = 'https://fonts.googleapis.com/css2?family=Monomakh&display=swap';
    document.head.appendChild(l);
  }
  try { await Promise.race([document.fonts.load('20px Monomakh', 'Привилей Privilege'), new Promise((r) => setTimeout(r, 2500))]); } catch (e) {}
}
async function show(who, f, items, done) {
  await fonts();
  const d = new Date(), box = document.createElement('dialog');
  box.className = 'priv';
  box.setAttribute('aria-label', L3('Привилей', 'Прывілей', 'Privilege'));
  const P = text(esc(who), f, items, d);
  /* грамота — рисунок автора (img/privilej.webp; на телефоне — вытянутый лист img/privilej-m.webp): лист с буквицей-завитком, подогнутый край, вислая печать; текст лежит поверх */
  const first = P[0].replace(/^(\S+\s+\S+)/, '<span class="priv-big">$1</span>');
  box.innerHTML = `<div class="priv-sheet${LANG === 'en' ? ' en' : ''}">
      <picture><source media="(max-width: 600px)" srcset="img/privilej-m.webp"><img class="priv-bg" src="img/privilej.webp" alt=""></picture>
      <div class="priv-txt"><span class="priv-fl" aria-hidden="true"></span><p class="priv-1">${first} ${P.slice(1, 3).join(' ')}</p><p class="priv-d">${P[3]}</p></div>
      <button type="button" class="priv-ok" autofocus>${esc(L3('Принять', 'Прыняць', 'Accept'))}</button>
    </div>`;
  document.body.appendChild(box);
  const close = () => { done(); box.close(); box.remove(); };
  box.querySelector('.priv-ok').addEventListener('click', close);
  box.querySelectorAll('a').forEach((a) => a.addEventListener('click', () => done()));
  box.addEventListener('cancel', (e) => { e.preventDefault(); close(); });
  box.showModal();
  fit(box.querySelector('.priv-txt'));
  const img = box.querySelector('.priv-bg'); if (!img.complete) img.addEventListener('load', () => fit(box.querySelector('.priv-txt')));
}
/* текст должен уместиться на листе выше сгиба: уменьшаем шрифт, пока не влезет */
function fit(el) {
  if (!el) return;
  let fs = Math.min(20, el.clientWidth / 16);
  el.style.fontSize = fs + 'px';
  while (el.scrollHeight > el.clientHeight + 1 && fs > 8) { fs -= 0.5; el.style.fontSize = fs + 'px'; }
}

async function check(m) {
  if (busy || !m || !m.ok && m.ok !== undefined) return;
  const ctx = await window.JankaReady; const u = ctx && ctx.auth && ctx.auth.currentUser; if (!u) return;
  if (/великий/.test(m.rank || '')) return;   /* великий князь сам и жалует */
  const lands = (m.lands || []).filter(Boolean); if (!lands.length) return;
  const key = 'janka-priv-' + u.uid; let seen = [];
  try { seen = JSON.parse(localStorage.getItem(key) || '[]'); } catch (e) {}
  const fresh = lands.filter((l) => !seen.includes(l)); if (!fresh.length) return;
  busy = true;
  const items = await names(fresh);
  const done = () => { try { localStorage.setItem(key, JSON.stringify([...new Set([...seen, ...lands])])); } catch (e) {} busy = false; };
  if (!items.length) { done(); return; }
  show(u.displayName || u.email.split('@')[0], sexOf(u) === 'f', items, done);
}

document.addEventListener('janka-me', (e) => check(e.detail));
(async () => {   /* если «me» пришёл раньше, чем загрузился этот модуль */
  const ctx = await window.JankaReady; const u = ctx && ctx.auth && ctx.auth.currentUser; if (!u) return;
  try { const c = JSON.parse(sessionStorage.getItem('janka-me-' + u.uid) || 'null'); if (c && c.m) check(c.m); } catch (e) {}
})();
