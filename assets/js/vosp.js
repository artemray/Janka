/* Воспоминания посетителей: у мест (деревень) — среди находок (у храмов не показываются, решение автора 28.11), «Мои воспоминания» и проверка в аккаунте.
   Firestore, коллекция stories: { target 'p:<приход>' | 'v:<место>', targetName {lang: название}, title, text,
   authorUid, authorName ('' — без имени), status pending|published|rejected, createdAt, lang, reviewedAt }.
   С 29.11.2026 (решение автора) публикуются сразу, без проверки. Дедич, староста этого места или великий князь
   (на «Управлении владением» / «Управлении») может воспоминание подтвердить (status verified — на странице отметка «подтверждено»)
   или удалить как спам; за каждые 10 таких действий — грош (вместе с разбором правок; скрипт, действие mem).
   Владения — документ dedichy/<uid>. Правила доступа — firestore.rules. */
const L3 = (ru, be, en) => (LANG === 'be' ? be : LANG === 'en' ? en : ru);
const S = {
  title: L3('Воспоминания', 'Успаміны', 'Memories'),
  lead: L3('Истории, связанные с этим местом: о людях и семьях, о храме, о жизни деревни. Их пишут посетители сайта.',
    'Гісторыі, звязаныя з гэтым месцам: пра людзей і сем’і, пра храм, пра жыццё вёскі. Іх пішуць наведвальнікі сайта.',
    'Stories connected with this place: about people and families, the church, village life. They are written by visitors.'),
  none: L3('Воспоминаний пока нет — ваше может стать первым.', 'Успамінаў пакуль няма — ваш можа стаць першым.', 'No memories yet — yours could be the first.'),
  add: L3('Добавить воспоминание', 'Дадаць успамін', 'Add a memory'),
  fTitle: L3('Заголовок', 'Загаловак', 'Title'),
  fTitlePh: L3('Например: Дед Иван и мельница', 'Напрыклад: Дзед Іван і млын', 'For example: Grandfather Ivan and the mill'),
  fText: L3('Текст', 'Тэкст', 'Text'),
  fTextPh: L3('Что вы помните или знаете от родных: кто здесь жил, как выглядели храм и деревня, что рассказывали старшие…',
    'Што вы памятаеце або ведаеце ад родных: хто тут жыў, як выглядалі храм і вёска, што расказвалі старэйшыя…',
    'What you remember or have heard from relatives: who lived here, what the church and village looked like, what the elders told…'),
  anon: L3('Не показывать моё имя', 'Не паказваць маё імя', 'Do not show my name'),
  rules: L3('Публикуется сразу. Пожалуйста, не указывайте адреса, телефоны и другие личные данные живых людей без их согласия.',
    'Публікуецца адразу. Калі ласка, не пазначайце адрасы, тэлефоны і іншыя асабістыя дадзеныя жывых людзей без іх згоды.',
    'Published at once. Please do not include addresses, phone numbers or other personal data of living people without their consent.'),
  send: L3('Опубликовать', 'Апублікаваць', 'Publish'),
  cancel: L3('Отмена', 'Адмена', 'Cancel'),
  thanks: L3('Спасибо! Воспоминание опубликовано — обновите страницу, чтобы увидеть его среди остальных.', 'Дзякуй! Успамін апублікаваны — абнавіце старонку, каб убачыць яго сярод астатніх.', 'Thank you! The memory is published — reload the page to see it with the others.'),
  short: L3('Напишите хотя бы пару предложений.', 'Напішыце хаця б пару сказаў.', 'Please write at least a couple of sentences.'),
  verify: L3('Чтобы публиковать, подтвердите почту — ссылка в письме после регистрации (оно могло попасть в спам).', 'Каб публікаваць, пацвердзіце пошту — спасылка ў лісце пасля рэгістрацыі (ён мог трапіць у спам).', 'To post, please confirm your email — the link is in the sign-up email (check spam).'),
  loginToAdd: L3('Войти, чтобы добавить', 'Увайсці, каб дадаць', 'Sign in to add'),
  anonName: L3('имя не указано', 'імя не пазначана', 'name not shown'),
  more: L3('читать дальше', 'чытаць далей', 'read more'),
  err: L3('Не получилось отправить. Попробуйте ещё раз.', 'Не атрымалася адправіць. Паспрабуйце яшчэ раз.', 'Could not submit. Please try again.'),
  mine: L3('Мои воспоминания', 'Мае ўспаміны', 'My memories'),
  docs: L3('Мои документы', 'Мае дакументы', 'My documents'),
  docsAdd: L3('Прислать документы', 'Даслаць дакументы', 'Send documents'),
  docsNone: L3('Здесь появятся документы, индекс которых вы прислали. Пока таких нет.', 'Тут з’явяцца дакументы, індэкс якіх вы даслалі. Пакуль такіх няма.', 'Documents whose index you have sent will appear here. There are none yet.'),
  docsWith: L3('вместе с', 'разам з', 'together with'),
  docsRec: (n) => n.toLocaleString(LANG === 'en' ? 'en-GB' : 'ru-RU') + ' ' + (LANG === 'en' ? (n === 1 ? 'record' : 'records') : LANG === 'be' ? plural(n, ['запіс', 'запісы', 'запісаў']) : plural(n, ['запись', 'записи', 'записей'])),
  mineNone: L3('Вы ещё не добавляли воспоминаний. Добавить можно здесь или на странице любого места.', 'Вы яшчэ не дадавалі ўспамінаў. Дадаць можна тут або на старонцы любога месца.', 'You have not added any memories yet. You can add one here or on the page of any place.'),
  place: L3('Место', 'Месца', 'Place'),
  placePh: L3('Деревня, местечко, хутор — любой населённый пункт Беларуси', 'Вёска, мястэчка, хутар — любы населены пункт Беларусі', 'Village, town, farmstead — any place in Belarus'),
  placeNone: L3('Не нашлось. Попробуйте иначе: по-белорусски, по-русски, старое название.', 'Не знайшлося. Паспрабуйце інакш: па-беларуску, па-руску, старую назву.', 'Nothing found. Try another spelling: Belarusian, Russian or an old name.'),
  placeLoad: L3('Загружаю список мест…', 'Загружаю спіс месцаў…', 'Loading the list of places…'),
  placeChange: L3('другое место', 'іншае месца', 'change'),
  placeNote: L3('Места сайта и населённые пункты из OpenStreetMap. У частых названий подсказан район; можно сузить: «Новосёлки Дзерж».', 'Месцы сайта і населеныя пункты з OpenStreetMap. У частых назваў падказаны раён; можна звузіць: «Навасёлкі Дзярж».', 'Places on the site and settlements from OpenStreetMap. Common names show the district; you can narrow it: “Navasiołki Dziarž”.'),
  st: { pending: L3('на проверке', 'на праверцы', 'under review'), published: L3('опубликовано', 'апублікавана', 'published'), verified: L3('подтверждено', 'пацверджана', 'confirmed'), rejected: L3('отклонено', 'адхілена', 'declined') },
  ok: L3('Подтвердить', 'Пацвердзіць', 'Confirm'),
  spam: L3('Удалить (спам)', 'Выдаліць (спам)', 'Delete (spam)'),
  okMark: L3('подтверждено', 'пацверджана', 'confirmed'),
  okTip: L3('Подтверждено дедичем этого места', 'Пацверджана дзедзічам гэтага месца', 'Confirmed by the dziedzic of this place'),
  modLead2: L3('Новые воспоминания уже опубликованы. Подтвердите настоящие или удалите спам: подтверждённое воспоминание приносит грош автору и считается в доход с ваших владений.',
    'Новыя ўспаміны ўжо апублікаваныя. Пацвердзіце сапраўдныя або выдаліце спам: пацверджаны ўспамін прыносіць грош аўтару і лічыцца ў даход з вашых уладанняў.',
    'New memories are already published. Confirm genuine ones or delete spam: a confirmed memory earns its author a grosz and counts toward the income from your lands.'),
  verifiedList: L3('Подтверждённые', 'Пацверджаныя', 'Confirmed'),
  yes: L3('✓ Одобрить', '✓ Ухваліць', '✓ Approve'), no: L3('✕ Не одобрить', '✕ Не ўхваляць', '✕ Reject'),
  noSure: L3('Точно удалить?', 'Сапраўды выдаліць?', 'Delete it?'),
  modOne: L3('По одному: «Одобрить» — воспоминание подтверждено, автору грош; «Не одобрить» — оно удаляется.',
    'Па адным: «Ухваліць» — успамін пацверджаны, аўтару грош; «Не ўхваляць» — ён выдаляецца.',
    'One at a time: “Approve” confirms the memory and earns its author a grosz; “Reject” deletes it.'),
  of: (a, b) => L3(`${a} из ${b}`, `${a} з ${b}`, `${a} of ${b}`),
  prev: L3('← Предыдущее', '← Папярэдні', '← Previous'), next: L3('Следующее →', 'Наступны →', 'Next →'),
  del: L3('удалить', 'выдаліць', 'delete'),
  delSure: L3('Удалить это воспоминание?', 'Выдаліць гэты ўспамін?', 'Delete this memory?'),
  mod: L3('Новые воспоминания', 'Новыя ўспаміны', 'New memories'),
  modNone: L3('Новых воспоминаний нет.', 'Новых успамінаў няма.', 'No new memories.'),
  modDone: L3('Готово.', 'Гатова.', 'Done.'),
  publish: L3('Опубликовать', 'Апублікаваць', 'Publish'),
  reject: L3('Отклонить', 'Адхіліць', 'Decline'),
  unpublish: L3('Снять с публикации', 'Зняць з публікацыі', 'Unpublish'),
  published: L3('Опубликованные', 'Апублікаваныя', 'Published'),
  modDed: L3('Новые воспоминания', 'Новыя ўспаміны', 'New memories'),
  modDedLead: L3('Новые воспоминания о ваших деревнях и храмах. Опубликованное увидят все посетители.',
    'Новыя ўспаміны пра вашы вёскі і храмы. Апублікаванае ўбачаць усе наведвальнікі.',
    'New memories about your villages and churches. Once published, everyone will see them.'),
  sendNow: L3('Опубликовать', 'Апублікаваць', 'Publish'),
  rulesDed: L3('Это ваше место — воспоминание публикуется сразу. Пожалуйста, не указывайте адреса, телефоны и другие личные данные живых людей без их согласия.',
    'Гэта ваша месца — успамін публікуецца адразу. Калі ласка, не пазначайце адрасы, тэлефоны і іншыя асабістыя дадзеныя жывых людзей без іх згоды.',
    'This is your place, so the memory is published at once. Please do not include addresses, phone numbers or other personal data of living people without their consent.'),
  thanksAcc: L3('Спасибо! Воспоминание опубликовано на странице места.', 'Дзякуй! Успамін апублікаваны на старонцы месца.', 'Thank you! The memory is published on the page of the place.'),
  thanksDed: L3('Опубликовано. Обновите страницу, чтобы увидеть его среди остальных.', 'Апублікавана. Абнавіце старонку, каб убачыць яго сярод астатніх.', 'Published. Reload the page to see it with the others.'),
};
const fmt = (ts) => (ts && ts.toDate ? ts.toDate().toLocaleDateString(LANG === 'en' ? 'en-GB' : LANG === 'be' ? 'be-BY' : 'ru-RU', { day: 'numeric', month: 'long', year: 'numeric' }) : '');
const nameOf = (o) => (o ? o[LANG] || o.ru || Object.values(o)[0] || '' : '');
const paras = (txt) => String(txt || '').trim().split(/\n\s*\n/).map((p) => `<p>${esc(p).replace(/\n/g, '<br>')}</p>`).join('');
const targetUrl = (t) => (t.startsWith('p:') ? `prihod.html?p=${encodeURIComponent(t.slice(2))}` : t.startsWith('o:') ? `derevnja.html?o=${encodeURIComponent(t.slice(2))}` : `derevnja.html?v=${encodeURIComponent(t.slice(2))}`);
const byDate = (a, b) => ((b.createdAt && b.createdAt.seconds) || 0) - ((a.createdAt && a.createdAt.seconds) || 0);

const sec = document.getElementById('mem-sec');
const acc = document.getElementById('acct-mem');
let F, db, ctx;
/* владения дедича (Firestore dedichy/<uid>); [] — не дедич */
const LANDS = {};
async function myLands(uid) {
  if (LANDS[uid]) return LANDS[uid];
  try { const d = await F.getDoc(F.doc(db, 'dedichy', uid)); LANDS[uid] = d.exists() ? (d.data().lands || []) : []; } catch (e) { LANDS[uid] = []; }
  return LANDS[uid];
}

(async function () {
  ctx = await window.JankaReady;
  if (!ctx) return;
  F = await import(window.JANKA_FS || (ctx.base + 'firebase-firestore.js'));
  db = F.getFirestore(ctx.app);
  if (sec) placeSection();
  else if (document.getElementById('finds') && /^[vo]:/.test(targetId())) villageMode();
  if (acc) ctx.A.onAuthStateChanged(ctx.auth, (u) => accountSections(u));
  const adm = document.getElementById('adm-mem');   /* управление (admin.html): проверка воспоминаний */
  /* администратор — все воспоминания; дедич — только своих мест */
  if (adm) ctx.A.onAuthStateChanged(ctx.auth, async (u) => {
    adm.innerHTML = ''; if (!u) return;
    let admin = false;
    try { admin = (await F.getDoc(F.doc(db, 'admins', u.uid))).exists(); } catch (e) {}
    if (admin) return modSection(adm, u);
    const l = await myLands(u.uid); if (l.length) modSection(adm, u, l);
  });
})();

/* ---------- вкладка на странице храма / места ---------- */
function targetId() {
  const q = new URLSearchParams(location.search);
  return q.get('p') ? 'p:' + q.get('p') : q.get('v') ? 'v:' + q.get('v') : q.get('o') ? 'o:' + q.get('o') : '';
}
/* у места, бывшего деревней OSM, воспоминания могли быть записаны на o:<id> — показываем и их (01.12.2026) */
async function aliasesOf(target) {
  const out = [target], m = /^v:([a-z0-9-]+)$/.exec(target); if (!m) return out;
  try { const np = typeof newPlacesSoon === 'function' ? await newPlacesSoon() : {}; if (np[m[1]] && np[m[1]].osm) out.push('o:' + np[m[1]].osm);
    /* двойники этого места (04.12.2026): новые места, слитые с ним, и их узлы OSM */
    Object.keys(np).filter((k) => np[k].merge === target).forEach((k) => { out.push('v:' + k); if (np[k].osm) out.push('o:' + np[k].osm); }); } catch (e) {}
  if (out.length === 1) try { const v = await (await fetch(`data/villages/${m[1]}.json`)).json(); if (v.osmId) out.push('o:' + v.osmId); } catch (e) {}
  return out;
}
async function placeSection() {
  const target = targetId(); if (!target) return;
  sec.hidden = false;
  sec.innerHTML = `<div class="mem-head"><h2>${esc(S.title)}</h2><button type="button" class="btn-line mem-add">${esc(S.add)}</button></div>
    <p class="mem-lead">${esc(S.lead)}</p><div class="mem-form" hidden></div><div class="mem-list"></div>`;
  const list = sec.querySelector('.mem-list');
  try {
    const snap = await F.getDocs(F.query(F.collection(db, 'stories'), F.where('target', 'in', await aliasesOf(target)), F.where('status', 'in', ['published', 'verified'])));
    const items = await liveNames(snap.docs.map((d) => d.data()).sort(byDate), 'authorUid', 'authorName');   /* имя автора — нынешнее */
    list.innerHTML = items.length ? items.map(card).join('') : `<p class="mem-none">${esc(S.none)}</p>`;
    list.querySelectorAll('.mem-more').forEach((b) => b.addEventListener('click', () => { b.closest('.mem-card').classList.add('open'); b.remove(); }));
  } catch (e) { list.innerHTML = `<p class="mem-none">${esc(S.none)}</p>`; }
  sec.querySelector('.mem-add').addEventListener('click', () => openForm(target));
}
/* страница места: воспоминания — карточками среди находок, кнопка «Добавить» у названия, форма в окне */
async function villageMode() {
  const target = targetId();
  const JF = window.JankaFinds = window.JankaFinds || { mem: [] };
  try {
    const snap = await F.getDocs(F.query(F.collection(db, 'stories'), F.where('target', 'in', await aliasesOf(target)), F.where('status', 'in', ['published', 'verified'])));
    JF.mem = await liveNames(snap.docs.map((d) => ({ ...d.data(), mem: true })).sort(byDate), 'authorUid', 'authorName');
    if (JF.redraw) JF.redraw();
  } catch (e) {}
  const hero = document.getElementById('hero');
  const put = () => {
    if (!hero.querySelector('h1') || hero.querySelector('.mem-add-top')) return !!hero.querySelector('.mem-add-top');
    const b = document.createElement('button'); b.type = 'button'; b.className = 'btn-line mem-add-top'; b.textContent = '+ ' + S.add;
    b.addEventListener('click', () => openDialog(target)); hero.appendChild(b); return true;
  };
  if (!put()) new MutationObserver((_, o) => { if (put()) o.disconnect(); }).observe(hero, { childList: true, subtree: true });
}
function openDialog(target) {
  if (!ctx.auth.currentUser) return window.JankaLogin();
  let d = document.getElementById('mem-dlg');
  if (!d) {
    d = document.createElement('dialog'); d.id = 'mem-dlg'; d.className = 'acct-dlg mem-dlg';
    d.innerHTML = `<button type="button" class="al-x" aria-label="${esc(S.cancel)}">×</button><h2>${esc(S.add)}</h2><p class="mem-lead">${esc(S.lead)}</p><div class="mem-form"></div>`;
    document.body.appendChild(d);
    d.querySelector('.al-x').addEventListener('click', () => d.close());
  }
  const box = d.querySelector('.mem-form');
  d.showModal();
  formInto(box, target, () => d.close());
}
function card(s) {
  const long = (s.text || '').length > 700;
  return `<article class="mem-card${long ? '' : ' open'}"><h3>${esc(s.title || '')}</h3><div class="mem-text">${paras(s.text)}</div>
    ${long ? `<button type="button" class="linkbtn mem-more">${esc(S.more)}</button>` : ''}
    <p class="mem-by">${esc(s.authorName || S.anonName)} · ${esc(fmt(s.createdAt))}${s.status === 'verified' ? ` · <span class="mem-ok" title="${esc(S.okTip)}">✓ ${esc(S.okMark)}</span>` : ''}</p></article>`;
}
function openForm(target) {
  if (!ctx.auth.currentUser) return window.JankaLogin();
  const box = sec.querySelector('.mem-form');
  box.hidden = false;
  formInto(box, target, () => { box.hidden = true; box.innerHTML = ''; });
}
async function formInto(box, target, onCancel, tname) {
  const u = ctx.auth.currentUser;
  if (!u.emailVerified) { box.innerHTML = `<p class="al-msg">${esc(S.verify)}</p>`; return; }
  const own = (await myLands(u.uid)).includes(target);
  box.innerHTML = `<form>
      <label>${esc(S.fTitle)}<input name="title" maxlength="150" placeholder="${esc(S.fTitlePh)}"></label>
      <label>${esc(S.fText)}<textarea name="text" rows="9" maxlength="20000" placeholder="${esc(S.fTextPh)}"></textarea></label>
      <label class="chk"><input type="checkbox" name="anon"> ${esc(S.anon)}${u.displayName ? ` <small>(${esc(u.displayName)})</small>` : ''}</label>
      <p class="mem-rules">${esc(own ? S.rulesDed : S.rules)}</p>
      <p class="al-msg" role="status"></p>
      <div class="mem-btns"><button type="submit" class="al-main">${esc(own ? S.sendNow : S.send)}</button><button type="button" class="linkbtn" data-c>${esc(S.cancel)}</button></div>
    </form>`;
  const f = box.querySelector('form'), msg = box.querySelector('.al-msg');
  box.querySelector('[data-c]').addEventListener('click', onCancel);
  f.title.focus();
  f.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const text = f.text.value.trim();
    if (text.length < 20) { msg.textContent = S.short; return; }
    const btn = f.querySelector('.al-main'); btn.disabled = true;
    try {
      const h1 = document.querySelector('h1');
      if (/^o:\d+$/.test(target) && typeof siteTarget === 'function') target = await siteTarget(target);   /* деревня OSM → адрес сайта v: (01.12.2026) */
      await F.addDoc(F.collection(db, 'stories'), {
        target, targetName: tname || { [LANG]: h1 ? h1.textContent.trim() : '' }, title: f.title.value.trim(), text,
        authorUid: u.uid, authorName: f.anon.checked ? '' : (u.displayName || '').slice(0, 80),
        status: 'published', createdAt: F.serverTimestamp(), lang: LANG,
      });
      if (/^o:\d+$/.test(target) && window.JankaApi) window.JankaApi('osmAdd', { target }).then(() => { try { sessionStorage.removeItem('janka-owners6'); } catch (e) {} }).catch(() => null);   /* место OSM — на карту */
      box.innerHTML = `<p class="al-msg ok">${esc(tname ? S.thanksAcc : own ? S.thanksDed : S.thanks)}</p>`;
      if (/^v:/.test(target) && new URLSearchParams(location.search).get('o')) setTimeout(() => location.replace(targetHref(target)), 1500);   /* страница OSM → страница нового места */
      if (tname && acc) accountSections(u);
    } catch (e) { msg.textContent = S.err; btn.disabled = false; }
  });
}

/* ---------- аккаунт: добавить воспоминание о любом месте (решение автора 30.11.2026) ----------
   Выбор места: места сайта + населённые пункты Беларуси из OpenStreetMap (data/mesta-vybor.json, tools/mesta_vybor.py).
   У мест OSM, которых нет на сайте, цель o:<osm id> — страница derevnja.html?o=<id>. Нынешний район подсказывается
   только здесь и только у частых названий (встречаются больше одного раза). */
let PL = null;
async function placeIndex() {
  if (PL) return PL;
  const X = await loadJSON('data/mesta-vybor.json');
  const cnt = {};
  const items = X.p.map((e) => {
    const [key, ru, be, lat, lng, d, o, k, alt] = e;
    const n = norm(ru || be);
    cnt[n] = (cnt[n] || 0) + 1;
    return { key: typeof key === 'number' ? 'o:' + key : key, ru, be, lat, lng, k, d: X.d[d], ob: X.o[o], n, nb: norm(be), na: alt ? norm(alt) : '' };
  });
  items.forEach((x) => { x.many = cnt[x.n] > 1; });
  return (PL = items);
}
const plName = (x) => (LANG === 'be' ? x.be : LANG === 'en' ? latBe(x.be) : x.ru) || x.ru;
const plDist = (x) => (x.d ? (LANG === 'be' ? x.d[1] : LANG === 'en' ? latBe(x.d[1]) : x.d[0]) : x.k === 's' && x.lat == null ? L3('место без точки', 'месца без кропкі', 'place without a point') : '');
const KO = { s: 0, c: 1, '': 2, h: 3, n: 4, l: 5 };
function plFind(items, q) {
  q = norm(q).trim(); if (q.length < 2) return [];
  const sc = (x) => {
    let r = 9;
    for (const s of [x.n, x.nb]) {
      if (s === q) r = Math.min(r, 0); else if (s.startsWith(q)) r = Math.min(r, 1);
      else if ((' ' + s.replace(/[^a-z0-9]+/g, ' ')).includes(' ' + q)) r = Math.min(r, 2);
    }
    if (r > 2 && x.na && (' ' + x.na.replace(/[^a-z0-9]+/g, ' ')).includes(' ' + q)) r = 3;
    return r;
  };
  const out = [];
  for (const x of items) { const r = sc(x); if (r < 9) out.push([r, KO[x.k] == null ? 2 : KO[x.k], x]); }
  /* «новоселки дзерж» — последнее слово сужает по району */
  const m = !out.length && q.match(/^(.+?)\s+(\S+)$/);
  if (m) {
    const [, nq, dq] = m, q0 = q; q = nq;
    for (const x of items) { const r = sc(x); if (r < 9 && x.d && (norm(x.d[0]).startsWith(dq) || norm(x.d[1]).startsWith(dq))) out.push([r, KO[x.k] == null ? 2 : KO[x.k], x]); }
    q = q0;
  }
  const dn = (x) => (x.d ? x.d[0] : '');
  const res = out.sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2].n.localeCompare(b[2].n) || dn(a[2]).localeCompare(dn(b[2]))).slice(0, 30).map((o) => o[2]);
  res.byDist = !!m; return res;
}
function openPick() {
  if (!ctx.auth.currentUser) return window.JankaLogin();
  let d = document.getElementById('mem-pick');
  if (!d) {
    d = document.createElement('dialog'); d.id = 'mem-pick'; d.className = 'acct-dlg mem-dlg';
    document.body.appendChild(d);
  }
  d.innerHTML = `<button type="button" class="al-x" aria-label="${esc(S.cancel)}">×</button><h2>${esc(S.add)}</h2>
    <div class="mp-where"><label>${esc(S.place)}<input type="search" class="mp-q" autocomplete="off" placeholder="${esc(S.placePh)}"></label>
      <ul class="mp-list" role="listbox"></ul><p class="mem-none mp-note">${esc(S.placeNote)}</p></div>
    <p class="mp-chosen" hidden></p><div class="mem-form"></div>`;
  d.querySelector('.al-x').addEventListener('click', () => d.close());
  d.showModal();
  const q = d.querySelector('.mp-q'), ul = d.querySelector('.mp-list'), box = d.querySelector('.mem-form'), ch = d.querySelector('.mp-chosen'), wh = d.querySelector('.mp-where');
  let items = null, found = [], cur = -1;
  ul.innerHTML = `<li class="mp-msg">${esc(S.placeLoad)}</li>`;
  placeIndex().then((x) => { items = x; ul.innerHTML = ''; if (q.value) show(); }).catch(() => { ul.innerHTML = `<li class="mp-msg">${esc(S.err)}</li>`; });
  const show = () => {
    if (!items) return;
    found = plFind(items, q.value); cur = found.length ? 0 : -1;
    ul.innerHTML = q.value.trim().length < 2 ? '' : found.length ? found.map((x, i) => `<li role="option" data-i="${i}"${i === cur ? ' class="on"' : ''}>${esc(plName(x))}${(x.many || found.byDist) && plDist(x) ? ` <span class="mp-d">· ${esc(plDist(x))}</span>` : ''}</li>`).join('') : `<li class="mp-msg">${esc(S.placeNone)}</li>`;
  };
  const choose = (x) => {
    const name = { ru: x.ru, be: x.be, en: latBe(x.be) };
    wh.hidden = true; ch.hidden = false;
    ch.innerHTML = `${esc(S.place)}: <a href="${targetUrl(x.key)}" target="_blank">${esc(plName(x))}</a>${plDist(x) ? ` <span class="mp-d">· ${esc(plDist(x))}</span>` : ''} · <button type="button" class="linkbtn">${esc(S.placeChange)}</button>`;
    ch.querySelector('button').addEventListener('click', () => { ch.hidden = true; wh.hidden = false; box.innerHTML = ''; q.focus(); });
    formInto(box, x.key, () => d.close(), name);
  };
  q.addEventListener('input', show);
  q.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); if (!found.length) return; cur = (cur + (e.key === 'ArrowDown' ? 1 : found.length - 1)) % found.length; ul.querySelectorAll('li').forEach((li, i) => li.classList.toggle('on', i === cur)); }
    else if (e.key === 'Enter') { e.preventDefault(); if (cur >= 0) choose(found[cur]); }
  });
  ul.addEventListener('click', (e) => { const li = e.target.closest('[data-i]'); if (li) choose(found[+li.dataset.i]); });
  q.focus();
}

/* ---------- аккаунт: мои воспоминания и проверка ---------- */
async function accountSections(u) {
  acc.innerHTML = '';
  if (!u) return;
  const mine = document.createElement('section'); mine.className = 'acct-card mem-acc'; acc.appendChild(mine);
  mine.innerHTML = `<div class="mem-head"><h2>${esc(S.mine)}</h2><button type="button" class="btn-line mem-add">+ ${esc(S.add)}</button></div><div class="mem-rows"></div>`;
  mine.querySelector('.mem-add').addEventListener('click', openPick);
  if (location.hash === '#add-memory') { history.replaceState(null, '', location.pathname + location.search); openPick(); }   /* из «Статута» (01.12.2026) */
  docsSection(u);
  try {
    const snap = await F.getDocs(F.query(F.collection(db, 'stories'), F.where('authorUid', '==', u.uid)));
    const rows = snap.docs.map((d) => ({ id: d.id, ...d.data() })).sort(byDate);
    const box = mine.querySelector('.mem-rows');
    box.innerHTML = rows.length ? rows.map((s) => `<div class="mem-row" data-id="${esc(s.id)}"><div><a href="${targetUrl(s.target)}">${esc(nameOf(s.targetName))}</a> · <b>${esc(s.title || '—')}</b><span class="mem-date">${esc(fmt(s.createdAt))}</span></div>
      <div><span class="mem-st ${esc(s.status)}">${esc(S.st[s.status] || s.status)}</span><button type="button" class="linkbtn danger" data-del>${esc(S.del)}</button></div></div>`).join('') : `<p class="mem-none">${esc(S.mineNone)}</p>`;
    box.querySelectorAll('[data-del]').forEach((b) => b.addEventListener('click', async () => {
      const row = b.closest('.mem-row');
      if (!b.dataset.sure) { b.dataset.sure = 1; b.textContent = S.delSure; return; }
      try { await F.deleteDoc(F.doc(db, 'stories', row.dataset.id)); row.remove(); } catch (e) {}
    }));
  } catch (e) {}
}
/* «Мои документы» (решение автора 02.12.2026): под воспоминаниями — документы, индекс которых человек прислал (один или с соавторами).
   Список — data/otpraviteli.json по UID (tools/dokumenty.py из senders документов мест и храмов); имена соавторов — нынешние (livePeople) */
async function docsSection(u) {
  const box = document.createElement('section'); box.className = 'acct-card mem-acc doc-acc'; acc.appendChild(box);
  box.innerHTML = `<div class="mem-head"><h2>${esc(S.docs)}</h2><button type="button" class="btn-line mem-add">+ ${esc(S.docsAdd)}</button></div><div class="mem-rows"></div>`;
  box.querySelector('.mem-add').addEventListener('click', () => window.JankaDocs && window.JankaDocs());
  const rows = box.querySelector('.mem-rows');
  let list = [];
  try { list = (await loadJSON('data/otpraviteli.json'))[u.uid] || []; } catch (e) {}
  if (!list.length) { rows.innerHTML = `<p class="mem-none">${esc(S.docsNone)}</p>`; return; }
  const P = await livePeople([...new Set(list.flatMap((x) => x.co || []))]);
  const and = LANG === 'be' ? ' і ' : LANG === 'en' ? ' and ' : ' и ';
  /* свёрнуто изначально (решение автора 05.12.2026: документов бывает много) */
  const nAll = list.reduce((t, x) => t + (+x.n || 0), 0);
  const nd = list.length, rec = nAll ? ` · ${S.docsRec(nAll)}` : '';
  const sum = LANG === 'be' ? `Паказаць: ${nd} ${plural(nd, ['дакумент', 'дакументы', 'дакументаў'])}${rec}` : LANG === 'en' ? `Show: ${nd} ${nd === 1 ? 'document' : 'documents'}${rec}` : `Показать: ${nd} ${plural(nd, ['документ', 'документа', 'документов'])}${rec}`;
  rows.innerHTML = `<details class="mem-pub doc-fold"><summary>${esc(sum)}</summary>` + list.map((x) => {
    const co = (x.co || []).map((c) => P[c] && P[c].name).filter(Boolean);
    const what = x.w ? pick(x.w) : x.y || '';
    return `<div class="mem-row"><div><a href="${esc(x.h)}">${esc(pick(x.t))}</a>${x.m ? ` · ${esc(pick(x.m))}` : ''}${what ? ` <span class="mem-date">${esc(what)}</span>` : ''}`
      + `${co.length ? `<span class="mem-date">${esc(S.docsWith)} ${esc(co.join(and))}</span>` : ''}</div>`
      + `${x.n ? `<div><span class="mem-st">${esc(S.docsRec(x.n))}</span></div>` : ''}</div>`;
  }).join('') + '</details>';
}
/* воспоминания своих мест: администратор (документ admins/<uid>) — все, на странице «Управление»;
   дедич/староста (lands) — только своих мест («Управление владением»). Новые уже опубликованы: «Подтвердить» (verified) или
   «Удалить (спам)». Сначала действие отмечается на сервере (скрипт: action mem — считает к разбору, грош за 10), потом меняется Firestore. */
async function modSection(box, u, lands) {
  if (!lands) {
    let admin = false;
    try { admin = (await F.getDoc(F.doc(db, 'admins', u.uid))).exists(); } catch (e) {}
    if (!admin) return;
  }
  const mod = document.createElement('section'); mod.className = 'acct-card mem-acc mem-mod'; box.appendChild(mod);
  const get = async (sts) => {
    if (!lands) return (await F.getDocs(F.query(F.collection(db, 'stories'), F.where('status', 'in', sts)))).docs;
    const all = await Promise.all(lands.map((t) => F.getDocs(F.query(F.collection(db, 'stories'), F.where('target', '==', t), F.where('status', 'in', sts)))));
    return all.flatMap((x) => x.docs);
  };
  const tell = (id, act) => (window.JankaApi ? window.JankaApi('mem', { id, act }).catch(() => null) : Promise.resolve(null));
  let cur = 0, pend = [], done = [];
  const draw = async (keep) => {
    if (!keep) {
      const [p, ver] = await Promise.all([get(['pending', 'published']), get(['verified'])]);
      pend = p.map((d) => ({ id: d.id, ...d.data() })).filter((s) => s.authorUid !== u.uid).sort(byDate).reverse();
      done = ver.map((d) => ({ id: d.id, ...d.data() })).sort(byDate);
      await liveNames(pend.concat(done), 'authorUid', 'authorName');
    }
    /* по одному (решение автора 01.12.2026): одно воспоминание, «Одобрить» / «Не одобрить», листание ← → */
    if (cur >= pend.length) cur = Math.max(0, pend.length - 1);
    const s = pend[cur];
    mod.innerHTML = `<h2>${esc(lands ? S.modDed : S.mod)} <span class="mem-n">${pend.length}</span></h2><p class="mem-none">${esc(S.modOne)}</p>
      ${s ? `<article class="mem-card open" data-id="${esc(s.id)}">
        <p class="mem-where"><a href="${targetUrl(s.target)}">${esc(nameOf(s.targetName))}</a> · ${esc(s.authorName || S.anonName)} · ${esc(fmt(s.createdAt))}</p>
        <h3>${esc(s.title || '')}</h3><div class="mem-text">${paras(s.text)}</div>
        <div class="mem-btns"><button type="button" class="btn-line" data-act="ok">${esc(S.yes)}</button><button type="button" class="btn-line mem-no" data-act="del" data-one="1">${esc(S.no)}</button></div></article>
        ${pend.length > 1 ? `<div class="pager"><span class="pages"><button type="button" data-mp="-1"${cur ? '' : ' disabled'}>${esc(S.prev)}</button><span>${esc(S.of(cur + 1, pend.length))}</span><button type="button" data-mp="1"${cur < pend.length - 1 ? '' : ' disabled'}>${esc(S.next)}</button></span></div>` : ''}` : `<p class="mem-none">${esc(S.modNone)}</p>`}
      ${done.length ? `<details class="mem-pub"><summary>${esc(S.verifiedList)} (${done.length})</summary>${done.map((s) => `<div class="mem-row" data-id="${esc(s.id)}"><div><a href="${targetUrl(s.target)}">${esc(nameOf(s.targetName))}</a> · <b>${esc(s.title || '—')}</b><span class="mem-date">${esc(fmt(s.createdAt))}</span></div><button type="button" class="linkbtn danger" data-act="del">${esc(S.spam)}</button></div>`).join('')}</details>` : ''}`;
    mod.querySelectorAll('[data-mp]').forEach((b) => b.addEventListener('click', () => { cur += +b.dataset.mp; draw(true); }));
    mod.querySelectorAll('[data-act]').forEach((b) => b.addEventListener('click', async () => {
      const row = b.closest('[data-id]'), id = row.dataset.id, act = b.dataset.act;
      if (act === 'del' && !b.dataset.sure) { b.dataset.sure = 1; b.textContent = b.dataset.one ? S.noSure : S.delSure; return; }
      row.querySelectorAll('button').forEach((x) => { x.disabled = true; });
      try {
        await tell(id, act);
        if (act === 'del') await F.deleteDoc(F.doc(db, 'stories', id));
        else await F.updateDoc(F.doc(db, 'stories', id), { status: 'verified', reviewedAt: F.serverTimestamp(), reviewedBy: u.uid });
        await draw();
      } catch (e) { row.querySelectorAll('button').forEach((x) => { x.disabled = false; }); }
    }));
  };
  try { await draw(); } catch (e) { console.warn('mem-mod', e); mod.remove(); }
}
