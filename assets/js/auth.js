/* Вход на сайт: Google и почта (Firebase Authentication).
   Пока в firebase-config.js нет настроек проекта (window.JANKA_FB = null), кнопка «Войти» не показывается. */
const FB_VER = '13.4.0';
const L3 = (ru, be, en) => (LANG === 'be' ? be : LANG === 'en' ? en : ru);
const S = {
  login: L3('Войти', 'Увайсці', 'Sign in'),
  title: L3('Вход', 'Уваход', 'Sign in'),
  titleReg: L3('Регистрация', 'Рэгістрацыя', 'Create an account'),
  lead: L3('Аккаунт бесплатный. Хранятся только почта и имя.', 'Акаўнт бясплатны. Захоўваюцца толькі пошта і імя.', 'The account is free. Only your email and name are stored.'),
  google: L3('Войти через Google', 'Увайсці праз Google', 'Continue with Google'),
  orMail: L3('или по почте', 'або праз пошту', 'or with email'),
  name: L3('Имя', 'Імя', 'Name'),
  email: L3('Почта', 'Пошта', 'Email'),
  pass: L3('Пароль', 'Пароль', 'Password'),
  passHint: L3('не короче 6 знаков', 'не карацей за 6 знакаў', 'at least 6 characters'),
  doLogin: L3('Войти', 'Увайсці', 'Sign in'),
  doReg: L3('Создать аккаунт', 'Стварыць акаўнт', 'Create account'),
  toReg: L3('Нет аккаунта? Создать', 'Няма акаўнта? Стварыць', 'No account yet? Create one'),
  toLogin: L3('Уже есть аккаунт? Войти', 'Ужо ёсць акаўнт? Увайсці', 'Already have an account? Sign in'),
  forgot: L3('Забыли пароль?', 'Забылі пароль?', 'Forgot password?'),
  resetSent: L3('Письмо для смены пароля отправлено на %.', 'Ліст для змены пароля адпраўлены на %.', 'A password reset email has been sent to %.'),
  needEmail: L3('Сначала введите почту.', 'Спачатку ўвядзіце пошту.', 'Enter your email first.'),
  close: L3('Закрыть', 'Закрыць', 'Close'),
  account: L3('Аккаунт', 'Акаўнт', 'Account'),
  logout: L3('Выйти', 'Выйсці', 'Sign out'),
  del: L3('Удалить аккаунт', 'Выдаліць акаўнт', 'Delete account'),
  delSure: L3('Аккаунт будет удалён без возможности восстановления. Удалить?', 'Акаўнт будзе выдалены беззваротна. Выдаліць?', 'The account will be deleted permanently. Delete it?'),
  delYes: L3('Да, удалить', 'Так, выдаліць', 'Yes, delete'),
  cancel: L3('Отмена', 'Адмена', 'Cancel'),
  deleted: L3('Аккаунт удалён.', 'Акаўнт выдалены.', 'The account has been deleted.'),
  via: L3('Способ входа', 'Спосаб уваходу', 'Sign-in method'),
  viaGoogle: 'Google', viaMail: L3('почта и пароль', 'пошта і пароль', 'email and password'),
  since: L3('Аккаунт создан', 'Акаўнт створаны', 'Account created'),
  verified: L3('подтверждена', 'пацверджана', 'verified'),
  unverified: L3('не подтверждена', 'не пацверджана', 'not verified'),
  resend: L3('отправить письмо ещё раз', 'адправіць ліст яшчэ раз', 'send the email again'),
  verifySent: L3('Письмо для подтверждения отправлено на %.', 'Ліст для пацверджання адпраўлены на %.', 'A confirmation email has been sent to %.'),
  pickAva: L3('Выбрать картинку', 'Выбраць малюнак', 'Choose a picture'),
  save: L3('Сохранить', 'Захаваць', 'Save'),
  saved: L3('Сохранено', 'Захавана', 'Saved'),
  soon: L3('Здесь появятся личные функции сайта.', 'Тут з’явяцца асабістыя функцыі сайта.', 'Personal features of the site will appear here.'),
  privacy: L3('Что хранится: почта, имя и дата регистрации — в Firebase (сервис Google), через который работает вход. Данные никому не передаются и нигде не публикуются. Аккаунт можно удалить в любой момент на этой странице.',
    'Што захоўваецца: пошта, імя і дата рэгістрацыі — у Firebase (сэрвіс Google), праз які працуе ўваход. Дадзеныя нікому не перадаюцца і нідзе не публікуюцца. Акаўнт можна выдаліць у любы момант на гэтай старонцы.',
    'What is stored: your email, name and sign-up date, in Firebase (a Google service) that handles sign-in. The data is not shared or published. You can delete the account on this page at any time.'),
  pleaseLogin: L3('Войдите, чтобы открыть аккаунт.', 'Увайдзіце, каб адкрыць акаўнт.', 'Sign in to open your account.'),
};
const ERR = {
  'auth/invalid-credential': L3('Неверная почта или пароль.', 'Няправільная пошта або пароль.', 'Wrong email or password.'),
  'auth/wrong-password': L3('Неверная почта или пароль.', 'Няправільная пошта або пароль.', 'Wrong email or password.'),
  'auth/user-not-found': L3('Аккаунта с такой почтой нет.', 'Акаўнта з такой поштай няма.', 'There is no account with this email.'),
  'auth/email-already-in-use': L3('Аккаунт с этой почтой уже есть — войдите.', 'Акаўнт з гэтай поштай ужо ёсць — увайдзіце.', 'An account with this email already exists — sign in.'),
  'auth/weak-password': L3('Пароль — не короче 6 знаков.', 'Пароль — не карацей за 6 знакаў.', 'The password must be at least 6 characters.'),
  'auth/invalid-email': L3('Проверьте адрес почты.', 'Праверце адрас пошты.', 'Check the email address.'),
  'auth/missing-password': L3('Введите пароль.', 'Увядзіце пароль.', 'Enter a password.'),
  'auth/too-many-requests': L3('Слишком много попыток. Попробуйте позже.', 'Занадта шмат спроб. Паспрабуйце пазней.', 'Too many attempts. Try again later.'),
  'auth/network-request-failed': L3('Нет связи с сервером входа.', 'Няма сувязі з серверам уваходу.', 'Cannot reach the sign-in server.'),
  'auth/account-exists-with-different-credential': L3('Эта почта уже зарегистрирована другим способом входа.', 'Гэтая пошта ўжо зарэгістраваная іншым спосабам уваходу.', 'This email is already registered with another sign-in method.'),
  'auth/requires-recent-login': L3('Для удаления войдите ещё раз — так сервис проверяет, что это вы.', 'Каб выдаліць, увайдзіце яшчэ раз — так сэрвіс правярае, што гэта вы.', 'Sign in again before deleting — the service needs to confirm it is you.'),
};
const errText = (e) => ERR[e && e.code] || L3('Не получилось. Попробуйте ещё раз.', 'Не атрымалася. Паспрабуйце яшчэ раз.', 'Something went wrong. Please try again.');

let A, auth;
/* для других модулей (воспоминания): window.JankaReady → { app, auth, A, login() } или null, если вход не настроен */
let ready; window.JankaReady = new Promise((r) => { ready = r; });
window.JankaLogin = () => openLogin();
const page = document.getElementById('acct-page');

if (window.JANKA_FB) init();
else { ready(null); if (page) page.innerHTML = `<p class="desc">${esc(L3('Вход на сайт ещё настраивается.', 'Уваход на сайт яшчэ наладжваецца.', 'Sign-in is not set up yet.'))}</p>`; }

async function init() {
  const base = `https://www.gstatic.com/firebasejs/${FB_VER}/`;
  try {
    const { initializeApp } = await import(base + 'firebase-app.js');
    A = await import(base + 'firebase-auth.js');
    const app = initializeApp(window.JANKA_FB);
    auth = A.getAuth(app);
    auth.languageCode = LANG === 'en' ? 'en' : LANG;
    ready({ app, auth, A, base });
  } catch (e) { ready(null); return; }
  A.getRedirectResult(auth).catch(() => {});
  A.onAuthStateChanged(auth, (u) => {
    window.JankaUser = u ? { ava: avaUrl(u) } : null;   /* для карты: фигурка пользователя в пустой карточке */
    drawHead(u);
    if (page) drawPage(u);
    document.dispatchEvent(new CustomEvent('janka-user', { detail: u }));
  });
}

/* аватар — фигурка в народном костюме (img/ava/a1–a10): выбранный в аккаунте (photoURL на наш файл) или по UID */
const AVA_N = 10;
const avaUrl = (u) => {
  const m = /img\/ava\/a(\d+)\.webp/.exec(u.photoURL || '');
  if (m) return `img/ava/a${m[1]}.webp`;
  let h = 0; for (const c of u.uid || '') h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return `img/ava/a${(h % AVA_N) + 1}.webp`;
};
const avaAbs = (n) => new URL(`img/ava/a${n}.webp`, location.href).href;
const initial = (u) => (u.displayName || u.email || '?').trim().charAt(0).toUpperCase();
const firstName = (u) => (u.displayName || u.email.split('@')[0]).split(/\s+/)[0];
function drawHead(u) {
  const box = document.getElementById('acct');
  if (!box) return;
  box.hidden = false;
  box.innerHTML = u
    ? `<a class="acct-btn in" href="akkaunt.html"${/akkaunt\.html/.test(location.pathname) ? ' aria-current="page"' : ''} title="${esc(u.email || '')}"><img src="${avaUrl(u)}" alt=""><span class="nm">${esc(firstName(u))}</span></a>`
    : `<button type="button" class="acct-btn">${esc(S.login)}</button>`;
  const b = box.querySelector('button');
  if (b) b.addEventListener('click', () => openLogin());
}

/* ---------- форма входа (окно или прямо на странице аккаунта) ---------- */
function formHtml(reg) {
  return `<h2>${esc(reg ? S.titleReg : S.title)}</h2>
    <p class="al-lead">${esc(S.lead)}</p>
    <button type="button" class="al-google" data-g>${esc(S.google)}</button>
    <div class="al-or"><span>${esc(S.orMail)}</span></div>
    <form class="al-form" novalidate>
      ${reg ? `<label>${esc(S.name)}<input name="name" autocomplete="name"></label>` : ''}
      <label>${esc(S.email)}<input name="email" type="email" autocomplete="email" required></label>
      <label>${esc(S.pass)}${reg ? ` <small>· ${esc(S.passHint)}</small>` : ''}<input name="pass" type="password" autocomplete="${reg ? 'new-password' : 'current-password'}" required></label>
      <p class="al-msg" role="status"></p>
      <button type="submit" class="al-main">${esc(reg ? S.doReg : S.doLogin)}</button>
    </form>
    <div class="al-links"><button type="button" class="linkbtn" data-sw>${esc(reg ? S.toLogin : S.toReg)}</button>${reg ? '' : `<button type="button" class="linkbtn" data-fg>${esc(S.forgot)}</button>`}</div>`;
}
function bindForm(root, reg, done) {
  root.innerHTML = formHtml(reg);
  const msg = root.querySelector('.al-msg'), f = root.querySelector('form');
  const say = (txt, ok) => { msg.textContent = txt; msg.classList.toggle('ok', !!ok); };
  root.querySelector('[data-g]').addEventListener('click', async () => {
    say('');
    try { await A.signInWithPopup(auth, new A.GoogleAuthProvider()); done(); } catch (e) {
      if (e.code === 'auth/popup-blocked' || e.code === 'auth/operation-not-supported-in-this-environment') return A.signInWithRedirect(auth, new A.GoogleAuthProvider());
      if (e.code !== 'auth/popup-closed-by-user' && e.code !== 'auth/cancelled-popup-request') say(errText(e));
    }
  });
  root.querySelector('[data-sw]').addEventListener('click', () => bindForm(root, !reg, done));
  const fg = root.querySelector('[data-fg]');
  if (fg) fg.addEventListener('click', async () => {
    const em = f.email.value.trim(); if (!em) return say(S.needEmail);
    try { await A.sendPasswordResetEmail(auth, em); say(S.resetSent.replace('%', em), true); } catch (e) { say(errText(e)); }
  });
  f.addEventListener('submit', async (ev) => {
    ev.preventDefault(); say('');
    const em = f.email.value.trim(), pw = f.pass.value, btn = f.querySelector('.al-main'); btn.disabled = true;
    try {
      if (reg) {
        const c = await A.createUserWithEmailAndPassword(auth, em, pw);
        const nm = f.name.value.trim(); if (nm) await A.updateProfile(c.user, { displayName: nm });
        await A.sendEmailVerification(c.user).catch(() => {});
        drawHead(c.user);
      } else await A.signInWithEmailAndPassword(auth, em, pw);
      done();
    } catch (e) { say(errText(e)); } finally { btn.disabled = false; }
  });
}
function openLogin() {
  let d = document.getElementById('acct-dlg');
  if (!d) {
    d = document.createElement('dialog'); d.id = 'acct-dlg'; d.className = 'acct-dlg';
    d.innerHTML = `<button type="button" class="al-x" aria-label="${esc(S.close)}">×</button><div class="al-body"></div>`;
    document.body.appendChild(d);
    d.querySelector('.al-x').addEventListener('click', () => d.close());
    d.addEventListener('click', (e) => { if (e.target === d) d.close(); });
  }
  bindForm(d.querySelector('.al-body'), false, () => d.close());
  d.showModal();
  const first = d.querySelector('input[name=email]'); if (first) first.focus();
}

/* ---------- страница аккаунта ---------- */
function drawPage(u) {
  if (!u) {
    page.innerHTML = `<p class="desc">${esc(S.pleaseLogin)}</p><div class="acct-card al-inline"></div>`;
    bindForm(page.querySelector('.al-inline'), false, () => {});
    return;
  }
  const google = u.providerData.some((p) => p.providerId === 'google.com');
  const created = u.metadata && u.metadata.creationTime ? new Date(u.metadata.creationTime).toLocaleDateString(LANG === 'en' ? 'en-GB' : LANG === 'be' ? 'be-BY' : 'ru-RU') : '';
  page.innerHTML = `
    <div class="acct-card">
      <div class="acct-top"><button type="button" class="acct-phb" data-ava title="${esc(S.pickAva)}"><img class="acct-ph" src="${avaUrl(u)}" alt=""></button>
        <form class="acct-name"><label>${esc(S.name)}<input name="name" value="${esc(u.displayName || '')}" autocomplete="name"></label><button type="submit" class="linkbtn">${esc(S.save)}</button><span class="al-msg ok" data-saved></span></form></div>
      <div class="ava-pick" hidden><p>${esc(S.pickAva)}</p>${Array.from({ length: AVA_N }, (_, i) => `<button type="button" data-n="${i + 1}"${avaUrl(u).endsWith(`a${i + 1}.webp`) ? ' aria-pressed="true"' : ''}><img src="img/ava/a${i + 1}.webp" alt=""></button>`).join('')}</div>
      <dl class="acct-dl">
        <dt>${esc(S.email)}</dt><dd>${esc(u.email || '')}${google ? '' : ` · <span class="${u.emailVerified ? 'v-ok' : 'v-no'}">${esc(u.emailVerified ? S.verified : S.unverified)}</span>${u.emailVerified ? '' : ` <button type="button" class="linkbtn" data-resend>${esc(S.resend)}</button>`}`}</dd>
        <dt>${esc(S.via)}</dt><dd>${esc(google ? S.viaGoogle : S.viaMail)}</dd>
        ${created ? `<dt>${esc(S.since)}</dt><dd>${esc(created)}</dd>` : ''}
      </dl>
      <p class="al-msg" data-m></p>
      <div class="acct-act"><button type="button" class="btn-line" data-out>${esc(S.logout)}</button><button type="button" class="linkbtn danger" data-del>${esc(S.del)}</button></div>
      <div class="acct-confirm" hidden><p>${esc(S.delSure)}</p><button type="button" class="btn-line danger" data-yes>${esc(S.delYes)}</button><button type="button" class="linkbtn" data-no>${esc(S.cancel)}</button></div>
    </div>
    <p class="acct-soon">${esc(S.soon)}</p>
    <p class="acct-priv">${esc(S.privacy)}</p>`;
  const m = page.querySelector('[data-m]'), say = (t1, ok) => { m.textContent = t1; m.classList.toggle('ok', !!ok); };
  page.querySelector('.acct-name').addEventListener('submit', async (e) => {
    e.preventDefault();
    try { await A.updateProfile(u, { displayName: e.target.name.value.trim() }); drawHead(u); page.querySelector('[data-saved]').textContent = S.saved; } catch (er) { say(errText(er)); }
  });
  const pk = page.querySelector('.ava-pick');
  page.querySelector('[data-ava]').addEventListener('click', () => { pk.hidden = !pk.hidden; });
  pk.querySelectorAll('[data-n]').forEach((b) => b.addEventListener('click', async () => {
    try { await A.updateProfile(u, { photoURL: avaAbs(b.dataset.n) }); } catch (e) { return say(errText(e)); }
    page.querySelector('.acct-ph').src = avaUrl(u); pk.querySelectorAll('[data-n]').forEach((x) => x.setAttribute('aria-pressed', x === b)); pk.hidden = true; drawHead(u);
  }));
  const rs = page.querySelector('[data-resend]');
  if (rs) rs.addEventListener('click', async () => { try { await A.sendEmailVerification(u); say(S.verifySent.replace('%', u.email), true); } catch (e) { say(errText(e)); } });
  page.querySelector('[data-out]').addEventListener('click', () => A.signOut(auth));
  const cf = page.querySelector('.acct-confirm');
  page.querySelector('[data-del]').addEventListener('click', () => { cf.hidden = false; });
  page.querySelector('[data-no]').addEventListener('click', () => { cf.hidden = true; });
  page.querySelector('[data-yes]').addEventListener('click', async () => {
    try { await A.deleteUser(u); page.innerHTML = `<p class="desc">${esc(S.deleted)}</p>`; } catch (e) {
      say(errText(e));
      if (e.code === 'auth/requires-recent-login') { await A.signOut(auth); }
    }
  });
}
