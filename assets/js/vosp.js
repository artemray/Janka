/* Воспоминания посетителей: у мест (деревень) — среди находок (у храмов не показываются, решение автора 28.11), «Мои воспоминания» и проверка в аккаунте.
   Firestore, коллекция stories: { target 'p:<приход>' | 'v:<место>', targetName {lang: название}, title, text,
   authorUid, authorName ('' — без имени), status pending|published|rejected, createdAt, lang, reviewedAt }.
   Публикуются только после проверки (решение автора 28.11.2026): проверяет администратор (на «Управлении») или дедич
   этого места (на «Управлении владением»; его владения — документ dedichy/<uid>, решение 29.11). Воспоминание дедича о своём месте
   публикуется сразу. Правила доступа — firestore.rules. */
const L3 = (ru, be, en) => (LANG === 'be' ? be : LANG === 'en' ? en : ru);
const S = {
  title: L3('Воспоминания', 'Успаміны', 'Memories'),
  lead: L3('Истории, связанные с этим местом: о людях и семьях, о храме, о жизни деревни. Их пишут посетители сайта; публикуются после проверки.',
    'Гісторыі, звязаныя з гэтым месцам: пра людзей і сем’і, пра храм, пра жыццё вёскі. Іх пішуць наведвальнікі сайта; публікуюцца пасля праверкі.',
    'Stories connected with this place: about people and families, the church, village life. They are written by visitors and published after review.'),
  none: L3('Воспоминаний пока нет — ваше может стать первым.', 'Успамінаў пакуль няма — ваш можа стаць першым.', 'No memories yet — yours could be the first.'),
  add: L3('Добавить воспоминание', 'Дадаць успамін', 'Add a memory'),
  fTitle: L3('Заголовок', 'Загаловак', 'Title'),
  fTitlePh: L3('Например: Дед Иван и мельница', 'Напрыклад: Дзед Іван і млын', 'For example: Grandfather Ivan and the mill'),
  fText: L3('Текст', 'Тэкст', 'Text'),
  fTextPh: L3('Что вы помните или знаете от родных: кто здесь жил, как выглядели храм и деревня, что рассказывали старшие…',
    'Што вы памятаеце або ведаеце ад родных: хто тут жыў, як выглядалі храм і вёска, што расказвалі старэйшыя…',
    'What you remember or have heard from relatives: who lived here, what the church and village looked like, what the elders told…'),
  anon: L3('Не показывать моё имя', 'Не паказваць маё імя', 'Do not show my name'),
  rules: L3('Публикуются после проверки. Пожалуйста, не указывайте адреса, телефоны и другие личные данные живых людей без их согласия.',
    'Публікуюцца пасля праверкі. Калі ласка, не пазначайце адрасы, тэлефоны і іншыя асабістыя дадзеныя жывых людзей без іх згоды.',
    'Published after review. Please do not include addresses, phone numbers or other personal data of living people without their consent.'),
  send: L3('Отправить на проверку', 'Адправіць на праверку', 'Submit for review'),
  cancel: L3('Отмена', 'Адмена', 'Cancel'),
  thanks: L3('Спасибо! Воспоминание появится здесь после проверки. Его статус — в вашем аккаунте.', 'Дзякуй! Успамін з’явіцца тут пасля праверкі. Яго статус — у вашым акаўнце.', 'Thank you! The memory will appear here after review. Its status is in your account.'),
  short: L3('Напишите хотя бы пару предложений.', 'Напішыце хаця б пару сказаў.', 'Please write at least a couple of sentences.'),
  verify: L3('Чтобы публиковать, подтвердите почту — ссылка в письме после регистрации (оно могло попасть в спам).', 'Каб публікаваць, пацвердзіце пошту — спасылка ў лісце пасля рэгістрацыі (ён мог трапіць у спам).', 'To post, please confirm your email — the link is in the sign-up email (check spam).'),
  loginToAdd: L3('Войти, чтобы добавить', 'Увайсці, каб дадаць', 'Sign in to add'),
  anonName: L3('имя не указано', 'імя не пазначана', 'name not shown'),
  more: L3('читать дальше', 'чытаць далей', 'read more'),
  err: L3('Не получилось отправить. Попробуйте ещё раз.', 'Не атрымалася адправіць. Паспрабуйце яшчэ раз.', 'Could not submit. Please try again.'),
  mine: L3('Мои воспоминания', 'Мае ўспаміны', 'My memories'),
  mineNone: L3('Вы ещё не добавляли воспоминаний. Добавить можно на странице любого храма или места.', 'Вы яшчэ не дадавалі ўспамінаў. Дадаць можна на старонцы любога храма або месца.', 'You have not added any memories yet. You can add one on the page of any church or place.'),
  st: { pending: L3('на проверке', 'на праверцы', 'under review'), published: L3('опубликовано', 'апублікавана', 'published'), rejected: L3('отклонено', 'адхілена', 'declined') },
  del: L3('удалить', 'выдаліць', 'delete'),
  delSure: L3('Удалить это воспоминание?', 'Выдаліць гэты ўспамін?', 'Delete this memory?'),
  mod: L3('Проверка воспоминаний', 'Праверка ўспамінаў', 'Review of memories'),
  modNone: L3('Новых воспоминаний нет.', 'Новых успамінаў няма.', 'No new memories.'),
  publish: L3('Опубликовать', 'Апублікаваць', 'Publish'),
  reject: L3('Отклонить', 'Адхіліць', 'Decline'),
  unpublish: L3('Снять с публикации', 'Зняць з публікацыі', 'Unpublish'),
  published: L3('Опубликованные', 'Апублікаваныя', 'Published'),
  modDed: L3('Воспоминания на проверку', 'Успаміны на праверку', 'Memories to review'),
  modDedLead: L3('Новые воспоминания о ваших деревнях и храмах. Опубликованное увидят все посетители.',
    'Новыя ўспаміны пра вашы вёскі і храмы. Апублікаванае ўбачаць усе наведвальнікі.',
    'New memories about your villages and churches. Once published, everyone will see them.'),
  sendNow: L3('Опубликовать', 'Апублікаваць', 'Publish'),
  rulesDed: L3('Это ваше место — воспоминание публикуется сразу. Пожалуйста, не указывайте адреса, телефоны и другие личные данные живых людей без их согласия.',
    'Гэта ваша месца — успамін публікуецца адразу. Калі ласка, не пазначайце адрасы, тэлефоны і іншыя асабістыя дадзеныя жывых людзей без іх згоды.',
    'This is your place, so the memory is published at once. Please do not include addresses, phone numbers or other personal data of living people without their consent.'),
  thanksDed: L3('Опубликовано. Обновите страницу, чтобы увидеть его среди остальных.', 'Апублікавана. Абнавіце старонку, каб убачыць яго сярод астатніх.', 'Published. Reload the page to see it with the others.'),
};
const fmt = (ts) => (ts && ts.toDate ? ts.toDate().toLocaleDateString(LANG === 'en' ? 'en-GB' : LANG === 'be' ? 'be-BY' : 'ru-RU', { day: 'numeric', month: 'long', year: 'numeric' }) : '');
const nameOf = (o) => (o ? o[LANG] || o.ru || Object.values(o)[0] || '' : '');
const paras = (txt) => String(txt || '').trim().split(/\n\s*\n/).map((p) => `<p>${esc(p).replace(/\n/g, '<br>')}</p>`).join('');
const targetUrl = (t) => (t.startsWith('p:') ? `prihod.html?p=${encodeURIComponent(t.slice(2))}` : `derevnja.html?v=${encodeURIComponent(t.slice(2))}`);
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
  F = await import(ctx.base + 'firebase-firestore.js');
  db = F.getFirestore(ctx.app);
  if (sec) placeSection();
  else if (document.getElementById('finds') && targetId().startsWith('v:')) villageMode();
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
  return q.get('p') ? 'p:' + q.get('p') : q.get('v') ? 'v:' + q.get('v') : '';
}
async function placeSection() {
  const target = targetId(); if (!target) return;
  sec.hidden = false;
  sec.innerHTML = `<div class="mem-head"><h2>${esc(S.title)}</h2><button type="button" class="btn-line mem-add">${esc(S.add)}</button></div>
    <p class="mem-lead">${esc(S.lead)}</p><div class="mem-form" hidden></div><div class="mem-list"></div>`;
  const list = sec.querySelector('.mem-list');
  try {
    const snap = await F.getDocs(F.query(F.collection(db, 'stories'), F.where('target', '==', target), F.where('status', '==', 'published')));
    const items = snap.docs.map((d) => d.data()).sort(byDate);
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
    const snap = await F.getDocs(F.query(F.collection(db, 'stories'), F.where('target', '==', target), F.where('status', '==', 'published')));
    JF.mem = snap.docs.map((d) => ({ ...d.data(), mem: true })).sort(byDate);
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
    <p class="mem-by">${esc(s.authorName || S.anonName)} · ${esc(fmt(s.createdAt))}</p></article>`;
}
function openForm(target) {
  if (!ctx.auth.currentUser) return window.JankaLogin();
  const box = sec.querySelector('.mem-form');
  box.hidden = false;
  formInto(box, target, () => { box.hidden = true; box.innerHTML = ''; });
}
async function formInto(box, target, onCancel) {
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
      await F.addDoc(F.collection(db, 'stories'), {
        target, targetName: { [LANG]: h1 ? h1.textContent.trim() : '' }, title: f.title.value.trim(), text,
        authorUid: u.uid, authorName: f.anon.checked ? '' : (u.displayName || '').slice(0, 80),
        status: own ? 'published' : 'pending', createdAt: F.serverTimestamp(), lang: LANG,
      });
      box.innerHTML = `<p class="al-msg ok">${esc(own ? S.thanksDed : S.thanks)}</p>`;
    } catch (e) { msg.textContent = S.err; btn.disabled = false; }
  });
}

/* ---------- аккаунт: мои воспоминания и проверка ---------- */
async function accountSections(u) {
  acc.innerHTML = '';
  if (!u) return;
  const mine = document.createElement('section'); mine.className = 'acct-card mem-acc'; acc.appendChild(mine);
  mine.innerHTML = `<h2>${esc(S.mine)}</h2><div class="mem-rows"></div>`;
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
/* проверка воспоминаний: администратор (документ admins/<uid>) — все, на странице «Управление»;
   дедич (lands) — только своих мест, там же («Управление владением») */
async function modSection(box, u, lands) {
  if (!lands) {
    let admin = false;
    try { admin = (await F.getDoc(F.doc(db, 'admins', u.uid))).exists(); } catch (e) {}
    if (!admin) return;
  }
  const mod = document.createElement('section'); mod.className = 'acct-card mem-acc mem-mod'; box.appendChild(mod);
  const get = async (st) => {
    if (!lands) return (await F.getDocs(F.query(F.collection(db, 'stories'), F.where('status', '==', st)))).docs;
    const all = await Promise.all(lands.map((t) => F.getDocs(F.query(F.collection(db, 'stories'), F.where('target', '==', t), F.where('status', '==', st)))));
    return all.flatMap((x) => x.docs);
  };
  const draw = async () => {
    const [p, pub] = await Promise.all(['pending', 'published'].map(get));
    const pend = p.map((d) => ({ id: d.id, ...d.data() })).sort(byDate).reverse();
    const done = pub.map((d) => ({ id: d.id, ...d.data() })).sort(byDate);
    mod.innerHTML = `<h2>${esc(lands ? S.modDed : S.mod)} <span class="mem-n">${pend.length}</span></h2>${lands ? `<p class="mem-none">${esc(S.modDedLead)}</p>` : ''}
      ${pend.length ? pend.map((s) => `<article class="mem-card open" data-id="${esc(s.id)}">
        <p class="mem-where"><a href="${targetUrl(s.target)}">${esc(nameOf(s.targetName))}</a> · ${esc(s.authorName || S.anonName)} · ${esc(fmt(s.createdAt))}</p>
        <h3>${esc(s.title || '')}</h3><div class="mem-text">${paras(s.text)}</div>
        <div class="mem-btns"><button type="button" class="btn-line" data-st="published">${esc(S.publish)}</button><button type="button" class="linkbtn danger" data-st="rejected">${esc(S.reject)}</button></div></article>`).join('') : `<p class="mem-none">${esc(S.modNone)}</p>`}
      ${done.length ? `<details class="mem-pub"><summary>${esc(S.published)} (${done.length})</summary>${done.map((s) => `<div class="mem-row" data-id="${esc(s.id)}"><div><a href="${targetUrl(s.target)}">${esc(nameOf(s.targetName))}</a> · <b>${esc(s.title || '—')}</b><span class="mem-date">${esc(fmt(s.createdAt))}</span></div><button type="button" class="linkbtn danger" data-st="rejected">${esc(S.unpublish)}</button></div>`).join('')}</details>` : ''}`;
    mod.querySelectorAll('[data-st]').forEach((b) => b.addEventListener('click', async () => {
      const id = b.closest('[data-id]').dataset.id; b.disabled = true;
      try { await F.updateDoc(F.doc(db, 'stories', id), { status: b.dataset.st, reviewedAt: F.serverTimestamp(), reviewedBy: u.uid }); await draw(); } catch (e) { b.disabled = false; }
    }));
  };
  try { await draw(); } catch (e) { console.warn('mem-mod', e); mod.remove(); }
}
