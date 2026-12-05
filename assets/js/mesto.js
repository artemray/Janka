/* Название и точка места (решения автора 29.11.2026): предложить может любой вошедший; дедич места, державца волости,
   староста уезда и великий князь меняют сразу, у остальных — предложение, которое одобряет державца, староста или великий князь
   (страница «Управление владением», razbor.js). Журнал — лист «Места» таблицы правок (Apps Script, action place / placeReview).
   window.JankaPlaceEdit(target, hint) — окно правки; window.JankaCanEditPlace(target) — можно ли предложить (вошёл);
   window.JankaCanApplyPlace(target) — меняет ли сразу. Кнопка «✎ Название и точка» — на странице места (derevnja.html) и храма (prihod.html). */
const L3 = (ru, be, en) => (LANG === 'be' ? be : LANG === 'en' ? en : ru);
const S = {
  btn: L3('✎ Название и точка', '✎ Назва і пункт', '✎ Name and location'),
  title: L3('Название и точка на карте', 'Назва і пункт на мапе', 'Name and map location'),
  beToo: (x) => L3(`Вы исправили только русское название. Белорусское «${x}» тоже исправить? Поправьте его выше — или нажмите кнопку ещё раз, чтобы оставить как есть.`,
    `Вы выправілі толькі рускую назву. Беларускую «${x}» таксама выправіць? Папраўце яе вышэй — або націсніце кнопку яшчэ раз, каб пакінуць як ёсць.`,
    `You changed only the Russian name. Fix the Belarusian “${x}” too? Edit it above — or press the button again to keep it as is.`),
  ru: L3('Название по-русски', 'Назва па-руску', 'Name in Russian'), be: L3('По-белорусски', 'Па-беларуску', 'In Belarusian'), en: L3('Латинкой — сама из белорусского', 'Лацінкай — сама з беларускага', 'Latin — made from Belarusian'),
  mg: L3('Это то же место, что… (если оно записано дважды — например, в списке костёла и в списке церкви)', 'Гэта тое ж месца, што… (калі яно запісана двойчы — напрыклад, у спісе касцёла і ў спісе царквы)', 'This is the same place as… (if it is recorded twice — e.g. in the Catholic and the Orthodox lists)'),
  mgPh: L3('начните вводить название', 'пачніце ўводзіць назву', 'start typing a name'),
  mgBad: L3('Выберите место из списка.', 'Выберыце месца са спісу.', 'Choose a place from the list.'),
  pt: L3('Точка: щёлкните по карте или вставьте координаты', 'Пункт: пстрыкніце па мапе або ўстаўце каардынаты', 'Location: click the map or paste coordinates'),
  ptPh: '53.904, 27.561',
  none: L3('Точки пока нет', 'Пункту пакуль няма', 'No location yet'),
  save: L3('Сохранить', 'Захаваць', 'Save'), cancel: L3('Отмена', 'Адмена', 'Cancel'),
  note: L3('Изменение сразу появится на сайте; прежнее значение сохраняется в журнале.', 'Змена адразу з’явіцца на сайце; ранейшае значэнне захоўваецца ў журнале.', 'The change appears on the site at once; the previous value is kept in the log.'),
  bad: L3('Координаты не распознаны: нужно «широта, долгота».', 'Каардынаты не распазнаныя: трэба «шырата, даўгата».', 'Coordinates not recognised: use “latitude, longitude”.'),
  err: L3('Не получилось сохранить. Попробуйте ещё раз.', 'Не атрымалася захаваць. Паспрабуйце яшчэ раз.', 'Could not save. Please try again.'),
  forb: L3('У вас нет прав менять это место.', 'У вас няма правоў мяняць гэтае месца.', 'You may not change this place.'),
  noteProp: L3('Ваше предложение посмотрит державца волости, староста уезда или великий князь; после одобрения оно появится на сайте.', 'Вашу прапанову паглядзіць дзяржаўца воласці, стараста павета або вялікі князь; пасля адабрэння яна з’явіцца на сайце.', 'Your suggestion will be reviewed by the volost holder, the district starosta or the grand duke; once approved it will appear on the site.'),
  saveProp: L3('Предложить', 'Прапанаваць', 'Suggest'),
  sent: L3('Спасибо! Предложение отправлено на одобрение.', 'Дзякуй! Прапанова адпраўлена на адабрэнне.', 'Thank you! Your suggestion has been sent for approval.'),
  limit: L3('Слишком много предложений за час. Попробуйте позже.', 'Занадта шмат прапаноў за гадзіну. Паспрабуйце пазней.', 'Too many suggestions in an hour. Please try later.'),
  login: L3('Предложить новое название или точку места можно после входа на сайт.', 'Прапанаваць новую назву або пункт месца можна пасля ўваходу на сайт.', 'Sign in to suggest a new name or location for this place.'),
};
let ctx;
const me = () => { try { const u = ctx && ctx.auth.currentUser, c = u && JSON.parse(sessionStorage.getItem('janka-me-' + u.uid) || 'null'); return c && c.m; } catch (e) { return null; } };
async function canApply(target) { const m = me(); return !!m && holds(m, target, await loadUezd()); }
window.JankaCanApplyPlace = canApply;
window.JankaCanEditPlace = async () => true;   /* предложить может каждый (гость — после входа) */

function leaflet() {
  if (window.L) return Promise.resolve();
  return new Promise((res, rej) => {
    const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css'; document.head.appendChild(l);
    const s = document.createElement('script'); s.src = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js'; s.onload = res; s.onerror = rej; document.head.appendChild(s);
  });
}
const parsePt = (s) => { const m = /(-?\d{1,2}[.,]\d+)\s*[,;\s]\s*(-?\d{1,3}[.,]\d+)/.exec(s || ''); return m ? [parseFloat(m[1].replace(',', '.')), parseFloat(m[2].replace(',', '.'))] : null; };

/* hint: {center: [lat, lng], zoom} — где искать место без точки (соседние места документа) */
window.JankaPlaceEdit = async function (target, hint) {
  if (!ctx || !ctx.auth.currentUser) { if (window.JankaLogin) window.JankaLogin(S.login); return; }
  const direct = await canApply(target);
  const id = target.slice(2), church = target[0] === 'p', osm = target[0] === 'o';
  let v = {};
  if (osm) v = JSON.parse(JSON.stringify(window.JankaPlaceCur || {}));   /* место OSM: текущие название и точка — со страницы (derevnja.js) */
  else try { v = (await loadJSON(church ? 'data/places.json' : 'data/villages.json')).find((x) => x.id === id) || {}; } catch (e) {}
  const o = await loadOwners(); if (!osm) applyPlaces(v, o && o.places, target.slice(0, 2));
  const old = { ru: (v.name || {}).ru || '', be: (v.name || {}).be || '', en: (v.name || {}).en || '', lat: v.lat, lng: v.lng, merge: ((o && o.places[target]) || {}).merge || '' };
  let all = [];
  if (!church && !osm) try { all = (await loadJSON('data/villages.json')).filter((x) => x.id !== id); applyPlaces(all, o && o.places); } catch (e) {}
  const lab = (x) => `${pick(x.name)} · ${x.region ? pick(x.region).split(',')[0] : x.parish || ''} · ${x.id}`;
  let d = document.getElementById('mesto-dlg');
  if (d) d.remove();
  d = document.createElement('dialog'); d.id = 'mesto-dlg'; d.className = 'acct-dlg mesto-dlg';
  d.innerHTML = `<button type="button" class="al-x" aria-label="${esc(S.cancel)}">×</button><h2>${esc(S.title)}</h2>
    <form>
      <div class="mesto-names">${['ru', 'be', 'en'].map((k) => `<label>${esc(S[k])}<input name="${k}" value="${esc(old[k])}" maxlength="120"${k === 'en' ? ' readonly tabindex="-1"' : ''}></label>`).join('')}</div>
      <label>${esc(S.pt)}<input name="pt" value="${old.lat != null ? `${old.lat}, ${old.lng}` : ''}" placeholder="${S.ptPh}"></label>
      <div class="mesto-map"></div>
      ${church || osm ? '' : `<label>${esc(S.mg)}<input name="mg" list="mesto-all" placeholder="${esc(S.mgPh)}" value="${esc(old.merge ? (all.find((x) => 'v:' + x.id === old.merge) ? lab(all.find((x) => 'v:' + x.id === old.merge)) : old.merge.slice(2)) : '')}"></label>
      <datalist id="mesto-all">${all.map((x) => `<option value="${esc(lab(x))}">`).join('')}</datalist>`}
      <p class="mem-rules">${esc(direct ? S.note : S.noteProp)}</p>
      <p class="al-msg" role="status"></p>
      <div class="mem-btns"><button type="submit" class="al-main">${esc(direct ? S.save : S.saveProp)}</button><button type="button" class="linkbtn" data-c>${esc(S.cancel)}</button></div>
    </form>`;
  document.body.appendChild(d);
  d.showModal();
  const f = d.querySelector('form'), msg = d.querySelector('.al-msg');
  /* латинка составляется сама из белорусского названия (решение автора: чтобы не было ошибок) */
  f.be.addEventListener('input', () => { f.en.value = f.be.value.trim() ? latBe(f.be.value.trim()) : old.en; });
  d.querySelector('.al-x').addEventListener('click', () => d.close());
  d.querySelector('[data-c]').addEventListener('click', () => d.close());
  let mk = null, map = null;
  try {
    await leaflet();
    const has = old.lat != null, c = has ? [old.lat, old.lng] : (hint && hint.center) || [53.9, 27.56];
    map = L.map(d.querySelector('.mesto-map'), { zoomControl: true }).setView(c, has ? 13 : (hint && hint.zoom) || 9);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 18, attribution: '© OpenStreetMap' }).addTo(map);
    const put = (ll) => { if (mk) mk.setLatLng(ll); else { mk = L.marker(ll, { draggable: true }).addTo(map); mk.on('dragend', () => { const p = mk.getLatLng(); f.pt.value = `${p.lat.toFixed(6)}, ${p.lng.toFixed(6)}`; }); } };
    if (has) put(c);
    map.on('click', (e) => { put(e.latlng); f.pt.value = `${e.latlng.lat.toFixed(6)}, ${e.latlng.lng.toFixed(6)}`; });
    f.pt.addEventListener('change', () => { const p = parsePt(f.pt.value); if (p) { put(p); map.setView(p, Math.max(map.getZoom(), 12)); } });
    setTimeout(() => map.invalidateSize(), 50);
  } catch (e) { d.querySelector('.mesto-map').hidden = true; }
  f.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const pt = f.pt.value.trim() ? parsePt(f.pt.value) : null;
    if (f.pt.value.trim() && !pt) { msg.textContent = S.bad; return; }
    /* исправлено только русское название — спросить про белорусское (решение автора 04.12.2026); второе нажатие — сохранить как есть */
    if (!f.dataset.beAsked && f.ru.value.trim() !== old.ru && f.be.value.trim() === old.be && old.be) {
      f.dataset.beAsked = '1'; msg.textContent = S.beToo(old.be); f.be.focus(); f.be.select(); return;
    }
    const body = { action: 'place', token: await ctx.auth.currentUser.getIdToken(), target, old, name: { ru: f.ru.value.trim(), be: f.be.value.trim(), en: f.en.value.trim() } };
    if (f.mg) {
      const mv = f.mg.value.trim(), mid = mv ? (mv.split(' · ').pop() || '').trim() : '';
      if (mv && !all.some((x) => x.id === mid)) { msg.textContent = S.mgBad; return; }
      if ((mid ? 'v:' + mid : '') !== old.merge) body.merge = mid ? 'v:' + mid : '';
    }
    if (pt && (pt[0] !== old.lat || pt[1] !== old.lng)) { body.lat = pt[0]; body.lng = pt[1]; }
    const b = f.querySelector('.al-main'); b.disabled = true; msg.textContent = '…';
    try {
      const r = await (await fetch(window.JANKA_EDITS, { method: 'POST', headers: { 'Content-Type': 'text/plain;charset=utf-8' }, body: JSON.stringify(body) })).json();
      if (!r.ok) { msg.textContent = r.err === 'forbidden' ? S.forb : r.err === 'point' ? S.bad : r.err === 'limit' ? S.limit : S.err; b.disabled = false; return; }
      if (r.pending) { f.innerHTML = `<p class="al-msg ok">${esc(S.sent)}</p>`; setTimeout(() => d.close(), 2500); return; }
      try { const c = JSON.parse(sessionStorage.getItem('janka-owners6') || 'null'); if (c) { c.o.places = r.places || {}; sessionStorage.setItem('janka-owners6', JSON.stringify(c)); } } catch (e) {}
      location.reload();
    } catch (e) { msg.textContent = S.err; b.disabled = false; }
  });
};

/* «↔ Другая деревня» (решение автора 05.12.2026): деревня документа выбрана не та (например, не та Алексеевка) — привязать её записи
   к другому месту. Правило — как у названий: авторы документа, держатели его мест и великий князь (или держатель обоих мест) — сразу,
   остальные — предложение на одобрение. Журнал — лист «Места», цель r:<документ>|v:<место>, поле «привязка» (пусто — вернуть как было).
   window.JankaLinkEdit(key, from, inDoc, hint): key — документ, from — 'v:<место>', inDoc — как написано в документе. */
const SL = {
  title: L3('Другая деревня', 'Іншая вёска', 'A different village'),
  lead: (w, n) => L3(`В документе: «${w}». Сейчас привязано к месту «${n}». Если это другая деревня (например, другая Алексеевка), выберите её — записи документа перейдут туда.`,
    `У дакуменце: «${w}». Цяпер прывязана да месца «${n}». Калі гэта іншая вёска (напрыклад, іншая Аляксееўка), выберыце яе — запісы дакумента пяройдуць туды.`,
    `In the document: “${w}”. Now linked to “${n}”. If it is a different village (say, another Aliaksiejeŭka), choose it — the document's records will move there.`),
  find: L3('Название деревни — начните вводить', 'Назва вёскі — пачніце ўводзіць', 'Village name — start typing'),
  pick: L3('Выберите деревню из списка.', 'Выберыце вёску са спісу.', 'Choose a village from the list.'),
  back: L3('Вернуть как было', 'Вярнуць як было', 'Restore the original'),
  km: L3('км от мест документа', 'км ад месцаў дакумента', 'km from the document’s places'),
  site: L3('на сайте', 'на сайце', 'on the site'),
};
let REFV = null;
const refV = () => (REFV = REFV || loadJSON('data/mesta-vybor.json').then((X) => X.p.map((e) => {
  const key = typeof e[0] === 'number' ? (X.s && X.s[e[0]] ? 'v:' + X.s[e[0]] : 'o:' + e[0]) : e[0], d = X.d[e[5]];
  return { key, ru: e[1] || e[2], be: e[2] || e[1], lat: e[3], lng: e[4], d: d ? d[LANG === 'be' ? 1 : 0] : '', n: norm(e[1] || ''), nb: norm(e[2] || ''), alt: norm(e[8] || '') };
})));
const kmTo = (a, b) => { const r = Math.PI / 180, x = Math.sin((b[0] - a[0]) * r / 2) ** 2 + Math.cos(a[0] * r) * Math.cos(b[0] * r) * Math.sin((b[1] - a[1]) * r / 2) ** 2; return 12742 * Math.asin(Math.sqrt(x)); };
window.JankaLinkEdit = async function (key, from, inDoc, hint) {
  if (!ctx || !ctx.auth.currentUser) { if (window.JankaLogin) window.JankaLogin(S.login); return; }
  const o = await loadOwners(), rt = 'r:' + key + '|' + from, cur = ((o && o.places[rt]) || {}).link || '';
  let meta = {}; try { meta = await loadJSON(`data/docs/meta/${encodeURIComponent(key)}.json`); } catch (e) {}
  const direct = (meta.owners || []).includes(ctx.auth.currentUser.uid) || await canApply(from)
    || (await Promise.all((meta.places || []).slice(0, 60).map((p) => canApply('v:' + p.id)))).some(Boolean);   /* как на сервере (docTrusted); решает всё равно сервер */
  const X = await refV(), me0 = X.find((x) => x.key === from), c0 = hint && hint.center;
  let d = document.getElementById('mesto-dlg'); if (d) d.remove();
  d = document.createElement('dialog'); d.id = 'mesto-dlg'; d.className = 'acct-dlg mesto-dlg';
  d.innerHTML = `<button type="button" class="al-x" aria-label="${esc(S.cancel)}">×</button><h2>${esc(SL.title)}</h2>
    <form><p class="mem-rules">${esc(SL.lead(inDoc, me0 ? (LANG === 'be' ? me0.be : me0.ru) : from.slice(2)))}</p>
      <label>${esc(SL.find)}<input name="q" autocomplete="off" value="${esc(String(inDoc || '').replace(/\s*\(\?\)/g, '').split(',')[0])}"></label>
      <div class="link-hits" role="listbox"></div>
      <p class="mem-rules">${esc(direct ? S.note : S.noteProp)}</p><p class="al-msg" role="status"></p>
      <div class="mem-btns"><button type="submit" class="al-main">${esc(direct ? S.save : S.saveProp)}</button>${cur ? `<button type="button" class="linkbtn" data-back>${esc(SL.back)}</button>` : ''}<button type="button" class="linkbtn" data-c>${esc(S.cancel)}</button></div></form>`;
  document.body.appendChild(d); d.showModal();
  const f = d.querySelector('form'), msg = d.querySelector('.al-msg'), box = d.querySelector('.link-hits');
  let chosen = '';
  const draw = () => {
    const q = norm(f.q.value).trim(); chosen = '';
    if (q.length < 2) { box.innerHTML = ''; return; }
    const hit = X.filter((x) => x.key !== from && (x.n.startsWith(q) || x.nb.startsWith(q) || x.alt.includes(q)))
      .map((x) => ({ x, km: c0 && x.lat != null ? kmTo(c0, [x.lat, x.lng]) : null }))
      .sort((a, b) => (a.km == null) - (b.km == null) || (a.km || 0) - (b.km || 0) || a.x.n.length - b.x.n.length).slice(0, 12);
    box.innerHTML = hit.map(({ x, km }) => `<label class="link-hit"><input type="radio" name="to" value="${esc(x.key)}"${x.key === cur ? ' checked' : ''}> <b>${esc(LANG === 'be' ? x.be : x.ru)}</b>${x.d ? ` · ${esc(x.d)}` : ''}${km != null ? ` · ${Math.round(km)} ${esc(SL.km)}` : ''}${x.key[0] === 'v' ? ` · <i>${esc(SL.site)}</i>` : ''}</label>`).join('');
  };
  f.q.addEventListener('input', draw); draw();
  box.addEventListener('change', (e) => { chosen = e.target.value; });
  d.querySelector('.al-x').addEventListener('click', () => d.close());
  d.querySelector('[data-c]').addEventListener('click', () => d.close());
  const send = async (link) => {
    const b = f.querySelector('.al-main'); b.disabled = true; msg.textContent = '…';
    try {
      const r = await window.JankaApi('place', { target: rt, link, old: { link: cur } });
      if (!r || !r.ok) { msg.textContent = r && r.err === 'limit' ? S.limit : S.err; b.disabled = false; return; }
      if (r.pending) { f.innerHTML = `<p class="al-msg ok">${esc(S.sent)}</p>`; setTimeout(() => d.close(), 2500); return; }
      try { const c = JSON.parse(sessionStorage.getItem('janka-owners6') || 'null'); if (c) { c.o.places = r.places || {}; sessionStorage.setItem('janka-owners6', JSON.stringify(c)); } } catch (e) {}
      location.reload();
    } catch (e) { msg.textContent = S.err; b.disabled = false; }
  };
  const bk = d.querySelector('[data-back]'); if (bk) bk.addEventListener('click', () => send(''));
  f.addEventListener('submit', (ev) => { ev.preventDefault(); const t = chosen || (box.querySelector('input:checked') || {}).value; if (!t) { msg.textContent = SL.pick; return; } send(t); });
};

/* страница места: имя из правок и кнопка для тех, кому можно */
(async function () {
  ctx = await window.JankaReady;
  const q = new URLSearchParams(location.search), vid = /derevnja\.html/.test(location.pathname) && q.get('v'), pid = /prihod\.html/.test(location.pathname) && q.get('p'), oid = /derevnja\.html/.test(location.pathname) && q.get('o');
  if (!vid && !pid && !oid) return;
  const target = vid ? 'v:' + vid : pid ? 'p:' + pid : 'o:' + oid;   /* место, храм или место OSM */
  for (let i = 0; i < 50 && !document.querySelector('#hero h1'); i++) await new Promise((r) => setTimeout(r, 200));
  const h = document.querySelector('#hero h1'); if (!h) return;
  loadOwners().then((o) => { const e = o && o.places[target];   /* правка названия — только на своём языке (04.12.2026: правка только ru ставила русское название и в be/en) */
    const n = e && (e[LANG] || (LANG === 'en' && e.be ? latBe(e.be) : '')); if (n) { h.textContent = n; document.title = `${n} — Янка | Janka`; } });
  const show = async () => {
    if (h.parentNode.querySelector('.mesto-btn')) return;
    const b = document.createElement('button'); b.type = 'button'; b.className = 'linkbtn mesto-btn'; b.textContent = S.btn;
    b.addEventListener('click', () => window.JankaPlaceEdit(target, window.JankaPlaceHint));
    h.parentNode.appendChild(b);
  };
  show(); document.addEventListener('janka-me', show);
})();
