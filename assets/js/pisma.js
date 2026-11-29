/* Письма между участниками сайта (Firestore, коллекция letters; правила — firestore.rules).
   Адреса почты друг другу не раскрываются: получателю приходит уведомление от сервера (Apps Script, action notify).
   window.JankaWrite(uid, name) — окно «Написать»; в аккаунте — раздел «Письма» (#acct-letters). */
const L3 = (ru, be, en) => (LANG === 'be' ? be : LANG === 'en' ? en : ru);
const S = {
  write: L3('Написать', 'Напісаць', 'Write'),
  to: L3('Письмо', 'Ліст', 'Letter to'),
  ph: L3('Текст письма. Ваш адрес почты получатель не увидит — ответ придёт сюда же, в раздел «Письма» в аккаунте.', 'Тэкст ліста. Ваш адрас пошты атрымальнік не ўбачыць — адказ прыйдзе сюды ж, у раздзел «Лісты» ў акаўнце.', 'Your message. The recipient will not see your email address — the reply will arrive here, under “Letters” in your account.'),
  send: L3('Отправить', 'Адправіць', 'Send'), cancel: L3('Отмена', 'Адмена', 'Cancel'),
  sent: L3('Письмо отправлено. Ответ появится в аккаунте, в разделе «Письма».', 'Ліст адпраўлены. Адказ з’явіцца ў акаўнце, у раздзеле «Лісты».', 'Sent. The reply will appear in your account, under “Letters”.'),
  verify: L3('Чтобы писать, подтвердите почту — ссылка в письме после регистрации.', 'Каб пісаць, пацвердзіце пошту — спасылка ў лісце пасля рэгістрацыі.', 'To write, please confirm your email first.'),
  err: L3('Не получилось отправить. Попробуйте ещё раз.', 'Не атрымалася адправіць. Паспрабуйце яшчэ раз.', 'Could not send. Please try again.'),
  self: L3('Это вы.', 'Гэта вы.', 'That is you.'),
  letters: L3('Письма', 'Лісты', 'Letters'), none: L3('Писем пока нет.', 'Лістоў пакуль няма.', 'No letters yet.'),
  from: L3('от', 'ад', 'from'), toW: L3('кому:', 'каму:', 'to'), reply: L3('Ответить', 'Адказаць', 'Reply'),
  del: L3('удалить', 'выдаліць', 'delete'), isnew: L3('новое', 'новы', 'new'),
};
let F, db, ctx;
const fmt = (ts) => (ts && ts.toDate ? ts.toDate().toLocaleDateString(LANG === 'en' ? 'en-GB' : LANG === 'be' ? 'be-BY' : 'ru-RU', { day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' }) : '');
const paras = (t) => esc(t).split(/\n{2,}/).map((p) => `<p>${p.replace(/\n/g, '<br>')}</p>`).join('');

(async function () {
  ctx = await window.JankaReady;
  if (!ctx) return;
  F = await import(ctx.base + 'firebase-firestore.js');
  db = F.getFirestore(ctx.app);
  window.JankaWrite = openWrite;
  const box = document.getElementById('acct-letters');
  if (box) ctx.A.onAuthStateChanged(ctx.auth, (u) => inbox(box, u));
})();

function targetHere() {
  const q = new URLSearchParams(location.search);
  return q.get('p') ? 'p:' + q.get('p') : q.get('v') ? 'v:' + q.get('v') : '';
}
function openWrite(toUid, toName, replyTo) {
  const u = ctx && ctx.auth.currentUser;
  if (!u) return window.JankaLogin();
  let d = document.getElementById('pis-dlg');
  if (!d) { d = document.createElement('dialog'); d.id = 'pis-dlg'; d.className = 'acct-dlg mem-dlg pis-dlg'; document.body.appendChild(d); }
  const h1 = document.querySelector('h1');
  d.innerHTML = `<button type="button" class="al-x" aria-label="${esc(S.cancel)}">×</button>
    <h2><img class="pis-ico" src="img/pismo.webp" alt="">${esc(S.to)}: ${esc(toName)}</h2>
    ${u.uid === toUid ? `<p class="al-msg">${esc(S.self)}</p>` : !u.emailVerified ? `<p class="al-msg">${esc(S.verify)}</p>` : `<form class="mem-form">
      ${replyTo ? `<blockquote class="pis-quote">${paras(replyTo)}</blockquote>` : ''}
      <textarea name="t" rows="7" maxlength="3000" required placeholder="${esc(S.ph)}"></textarea>
      <p class="al-msg" role="status"></p>
      <div class="mem-btns"><button type="submit" class="al-main">${esc(S.send)}</button><button type="button" class="linkbtn" data-c>${esc(S.cancel)}</button></div></form>`}`;
  d.querySelector('.al-x').onclick = () => d.close();
  d.showModal();
  const f = d.querySelector('form'); if (!f) return;
  d.querySelector('[data-c]').onclick = () => d.close();
  f.t.focus();
  f.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const t = f.t.value.trim(), msg = f.querySelector('.al-msg'), b = f.querySelector('.al-main');
    if (t.length < 2) return;
    b.disabled = true;
    try {
      await F.addDoc(F.collection(db, 'letters'), { fromUid: u.uid, fromName: (u.displayName || '').slice(0, 80), toUid, toName: String(toName || '').slice(0, 80),
        text: t, target: targetHere(), createdAt: F.serverTimestamp(), read: false });
      try {
        await fetch(window.JANKA_EDITS, { method: 'POST', headers: { 'Content-Type': 'text/plain;charset=utf-8' },
          body: JSON.stringify({ action: 'notify', token: await u.getIdToken(), to: toUid, where: h1 ? h1.textContent.trim().slice(0, 150) : '', sex: (/img\/ava\/[a-z]+-([mf])\d/.exec(u.photoURL || '') || [])[1] || '' }) });
      } catch (e) { /* письмо уже на сайте; уведомление не дошло — не страшно */ }
      f.outerHTML = `<p class="al-msg ok">${esc(S.sent)}</p>`;
      const box = document.getElementById('acct-letters'); if (box) inbox(box, u);
    } catch (e) { msg.textContent = S.err; b.disabled = false; }
  });
}

async function inbox(box, u) {
  box.innerHTML = '';
  if (!u) return;
  const sec = document.createElement('section'); sec.className = 'acct-card mem-acc pis-acc'; sec.id = 'letters'; box.appendChild(sec);
  try {
    const [a, b] = await Promise.all([F.where('toUid', '==', u.uid), F.where('fromUid', '==', u.uid)].map((w) => F.getDocs(F.query(F.collection(db, 'letters'), w))));
    const all = [...a.docs.map((x) => ({ id: x.id, in: true, ...x.data() })), ...b.docs.map((x) => ({ id: x.id, in: false, ...x.data() }))]
      .sort((x, y) => ((y.createdAt && y.createdAt.seconds) || 0) - ((x.createdAt && x.createdAt.seconds) || 0)).slice(0, 60);
    const unread = all.filter((x) => x.in && !x.read).length;
    sec.innerHTML = `<h2><img class="pis-ico" src="img/pismo.webp" alt="">${esc(S.letters)}${unread ? ` <span class="mem-n">${unread}</span>` : ''}</h2>
      ${all.length ? all.map((l) => `<article class="pis-item${l.in && !l.read ? ' new' : ''}" data-id="${esc(l.id)}">
        <p class="pis-meta">${l.in ? `${esc(S.from)} <b>${esc(l.fromName || '—')}</b>` : `${esc(S.toW)} <b>${esc(l.toName || '—')}</b>`} · ${esc(fmt(l.createdAt))}${l.in && !l.read ? ` · <span class="pis-new">${esc(S.isnew)}</span>` : ''}</p>
        <div class="pis-text">${paras(l.text)}</div>
        <div class="mem-btns">${l.in ? `<button type="button" class="btn-line" data-reply>${esc(S.reply)}</button>` : ''}<button type="button" class="linkbtn danger" data-del>${esc(S.del)}</button></div></article>`).join('') : `<p class="mem-none">${esc(S.none)}</p>`}`;
    const byId = Object.fromEntries(all.map((l) => [l.id, l]));
    sec.querySelectorAll('[data-reply]').forEach((btn) => btn.addEventListener('click', () => { const l = byId[btn.closest('[data-id]').dataset.id]; openWrite(l.fromUid, l.fromName, l.text); }));
    sec.querySelectorAll('[data-del]').forEach((btn) => btn.addEventListener('click', async () => {
      const el = btn.closest('[data-id]');
      try { await F.deleteDoc(F.doc(db, 'letters', el.dataset.id)); el.remove(); } catch (e) {}
    }));
    /* открытые входящие отмечаем прочитанными */
    all.filter((l) => l.in && !l.read).forEach((l) => F.updateDoc(F.doc(db, 'letters', l.id), { read: true }).catch(() => {}));
    if (location.hash === '#letters') sec.scrollIntoView({ block: 'start' });
  } catch (e) { sec.innerHTML = `<h2>${esc(S.letters)}</h2><p class="mem-none">${esc(S.none)}</p>`; }
}
