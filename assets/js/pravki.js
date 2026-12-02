/* «Предложить правку» к записи. Таблицы приходов не меняются: правка уходит в отдельную таблицу
   «Янка — правки посетителей» (через Apps Script, адрес — window.JANKA_EDITS в firebase-config.js).
   Раз в месяц Claude разбирает новые правки; в основные таблицы вносится только то, что одобрил составитель.
   Кнопка ✎ — в строках таблиц (common.js: fixBtn / withFix); здесь — окно с полями записи. */
const L3 = (ru, be, en) => (LANG === 'be' ? be : LANG === 'en' ? en : ru);
const S = {
  title: L3('Предложить правку', 'Прапанаваць праўку', 'Suggest a correction'),
  lead: L3('Исправьте поля, где видите ошибку чтения, и напишите, на чём основана правка. Запись изменится после рассмотрения правки.',
    'Выпраўце палі, дзе бачыце памылку чытання, і напішыце, на чым грунтуецца праўка. Запіс зменіцца пасля разгляду праўкі.',
    'Correct the fields where you see a misreading and say what the correction is based on. The record will change once the correction has been reviewed.'),
  rec: L3('Запись', 'Запіс', 'Record'),
  more: L3('Другие поля записи', 'Іншыя палі запісу', 'Other fields of the record'),
  why: L3('На чём основана правка', 'На чым грунтуецца праўка', 'What the correction is based on'),
  whyPh: L3('Например: на скане, л. 12об, написано «Шавель», а не «Шамель». Или: это тот же человек, что в записи RUD-K-0123.',
    'Напрыклад: на скане, л. 12адв., напісана «Шавель», а не «Шамель». Або: гэта той жа чалавек, што ў запісе RUD-K-0123.',
    'For example: the scan, f. 12v, reads “Šavel”, not “Šamel”. Or: this is the same person as in record RUD-K-0123.'),
  anon: L3('Не указывать моё имя', 'Не пазначаць маё імя', 'Do not record my name'),
  send: L3('Отправить на проверку', 'Адправіць на праверку', 'Submit for review'),
  cancel: L3('Отмена', 'Адмена', 'Cancel'),
  none: L3('Исправьте хотя бы одно поле или опишите ошибку в комментарии.', 'Выпраўце хаця б адно поле або апішыце памылку ў каментары.', 'Change at least one field or describe the error in the comment.'),
  whyShort: L3('Напишите, на чём основана правка (хотя бы пару слов).', 'Напішыце, на чым грунтуецца праўка (хаця б пару слоў).', 'Please say what the correction is based on (a few words at least).'),
  thanks: L3('Спасибо! Правка отправлена. Запись изменится после рассмотрения.', 'Дзякуй! Праўка адпраўлена. Запіс зменіцца пасля разгляду.', 'Thank you! The correction has been sent. The record will change once it has been reviewed.'),
  verify: L3('Чтобы предлагать правки, подтвердите почту — ссылка в письме после регистрации (оно могло попасть в спам).', 'Каб прапаноўваць праўкі, пацвердзіце пошту — спасылка ў лісце пасля рэгістрацыі (ён мог трапіць у спам).', 'To suggest corrections, please confirm your email — the link is in the sign-up email (check spam).'),
  sendNext: L3('Отправить и к следующей', 'Адправіць і да наступнага', 'Submit and go to next'),
  prev: L3('предыдущая', 'папярэдні', 'previous'), next: L3('следующая', 'наступны', 'next'), of: L3('из', 'з', 'of'),
  leadT: (r) => L3(`Вы — ${rankName(r, sexOf(ctx.auth.currentUser))}: ваши правки вносятся в таблицу сразу (если в ячейке всё ещё прежнее значение). Обоснование — по желанию.`,
    `Вы — ${rankName(r, sexOf(ctx.auth.currentUser))}: вашы праўкі ўносяцца ў табліцу адразу (калі ў ячэйцы яшчэ ранейшае значэнне). Абгрунтаванне — па жаданні.`,
    `You are a ${rankName(r, sexOf(ctx.auth.currentUser))}: your corrections go into the table at once (if the cell still holds the old value). A reason is optional.`),
  titleT: L3('Правка записи', 'Праўка запісу', 'Edit record'), opt: L3('по желанию', 'па жаданні', 'optional'),
  applyNext: L3('Внести и к следующей', 'Унесці і да наступнага', 'Apply and go to next'), apply: L3('Внести', 'Унесці', 'Apply'),
  applied: L3('внесено в таблицу', 'унесена ў табліцу', 'entered in the table'),
  partly: (a, q) => L3(`внесено ${a}, на разбор ${q} (в ячейке уже другое или нет колонки)`, `унесена ${a}, на разбор ${q} (у ячэйцы ўжо іншае або няма калонкі)`, `${a} applied, ${q} sent for review (cell already changed or no such column)`),
  done: L3('Готово! Правка внесена.', 'Гатова! Праўка ўнесена.', 'Done! The correction has been entered.'),
  doneQ: L3('Правка отправлена на рассмотрение.', 'Праўка адпраўлена на разгляд.', 'The correction has been sent for review.'),
  sendingT: L3('Правка отправляется… Окно можно не закрывать: ответ таблицы иногда идёт до полуминуты.', 'Праўка адпраўляецца… Акно можна не закрываць: адказ табліцы часам ідзе да паўхвіліны.', 'Sending… The table sometimes takes up to half a minute to answer.'),
  sending: L3('отправляется…', 'адпраўляецца…', 'sending…'), sent: L3('отправлена', 'адпраўлена', 'sent'), retry: L3('повторить', 'паўтарыць', 'retry'),
  lastOnPage: L3('Это последняя запись на этой странице таблицы.', 'Гэта апошні запіс на гэтай старонцы табліцы.', 'This is the last record on this page of the table.'),
  err: L3('Не получилось отправить. Попробуйте ещё раз.', 'Не атрымалася адправіць. Паспрабуйце яшчэ раз.', 'Could not submit. Please try again.'),
};
const HIDE = /^(ID|Проверено|Место \(id\)|Приход из \(id\)|Приход в \(id\)|Год|Ревизия|Примечание|Искомые фамилии)$/;   /* + рабочие колонки автора не показываются */   /* служебные колонки не правятся */
const PRIVATE = /примечан|искомые|пометк|коммент|статус сверки|сопоставлен|сходится/i;   /* рабочие колонки автора не показываются посетителю */
let ctx;

(async function () {
  if (!window.JANKA_EDITS) return;
  ctx = await window.JankaReady;
  if (!ctx) return;
  document.addEventListener('click', (e) => { const b = e.target.closest('.fix[data-fix]'); if (b) { e.preventDefault(); openDialog(+b.dataset.fix); } });
  document.body.classList.add('can-fix');
})();

function targetId() {
  const q = new URLSearchParams(location.search);
  return q.get('p') ? 'p:' + q.get('p') : q.get('v') ? 'v:' + q.get('v') : '';
}
/* Поток правок: окно не закрывается — после «Отправить» сразу открывается следующая запись таблицы;
   отправка идёт в фоне, обоснование и «не указывать имя» переносятся на следующую запись. */
let lastWhy = '', lastAnon = false, sentN = 0;
/* роль (составитель / доверенный) — из ответа сервера, который кошелёк кладёт в sessionStorage */
/* правит сразу: великий князь — везде, староста — в своём уезде, шляхтич — там, где он дедич (сервер проверяет то же самое) */
let UZ = null, knownRole = ''; loadUezd().then((d) => { UZ = d; });
/* звание могло быть ещё не загружено в этой вкладке (кошелёк не открывали) — тогда спросить у сервера и перерисовать окно, пока в нём ничего не меняли */
let meAsk = null;
function roleSoon() { return meAsk || (meAsk = Promise.all([window.JankaMe ? window.JankaMe().catch(() => null) : null, loadUezd().then((d) => { UZ = d; })]).then(() => myRole())); }
function myRole() { try { if (knownRole) return knownRole === 'ok' ? myRank() : knownRole; const u = ctx.auth.currentUser, c = JSON.parse(sessionStorage.getItem('janka-me-' + u.uid) || 'null'), m = c && c.m; if (!m) return '';
  /* документ (02.12.2026): владелец документа (кто прислал индекс) и держатель любого из его мест правят сразу — сервер проверяет то же */
  const D = window.JankaDocInfo || {};
  if (holds(m, targetId(), UZ) || (D.owners || []).includes(u.uid) || (D.places || []).some((t) => holds(m, t, UZ))) return m.rank || 'крестьянин';
  return ''; } catch (e) { return ''; } }
function myRank() { try { const c = JSON.parse(sessionStorage.getItem('janka-me-' + ctx.auth.currentUser.uid) || 'null'); return (c && c.m && c.m.rank) || 'крестьянин'; } catch (e) { return 'крестьянин'; } }
const btns = () => [...document.querySelectorAll('.fix[data-fix]')];
function mark(i) {
  document.querySelectorAll('tr.fixing').forEach((x) => x.classList.remove('fixing'));
  const b = document.querySelector(`.fix[data-fix="${i}"]`), tr = b && b.closest('tr');
  if (tr) { tr.classList.add('fixing'); tr.scrollIntoView({ block: 'nearest' }); }
}
function send(payload, id, log, onApplied, onDone) {
  const li = document.createElement('li'); li.textContent = `${id} — ${S.sending}`; log.prepend(li);
  const go = () => ctx.auth.currentUser.getIdToken().then((token) => fetch(window.JANKA_EDITS, { method: 'POST', headers: { 'Content-Type': 'text/plain;charset=utf-8' }, body: JSON.stringify(Object.assign({ token }, payload)) }))
    .then((r) => r.json()).then((a) => { if (!a.ok) throw new Error(a.err); li.className = 'ok'; sentN++;
      if (a.applied) try { sessionStorage.removeItem('janka-okrecs2'); } catch (e) {}   /* правка поверх запасной копии видна после перезагрузки */
      if (a.applied && !a.queued) { li.textContent = `✓ ${id} — ${S.applied}`; if (onApplied) onApplied(); }
      else if (a.applied) li.textContent = `✓ ${id} — ${S.partly(a.applied, a.queued)}`;
      else li.textContent = `✓ ${id} — ${S.sent}`;
      if (a.applied && !a.queued) knownRole = knownRole || 'ok';   /* сервер внёс сразу — дальше окно не говорит о рассмотрении */
      if (onDone) onDone(a); })
    .catch(() => { if (onDone) onDone(null); li.className = 'bad'; li.innerHTML = `✗ ${esc(id)} — ${esc(S.err)} <button type="button" class="linkbtn">${esc(S.retry)}</button>`; li.querySelector('button').onclick = () => { li.className = ''; li.textContent = `${id} — ${S.sending}`; go(); }; });
  go();
}
function openDialog(i) {
  const rec = (window.JankaRecs || { list: [] }).list[i];
  if (!rec) return;
  if (!ctx.auth.currentUser) return window.JankaLogin();
  let d = document.getElementById('fix-dlg');
  if (!d) {
    d = document.createElement('dialog'); d.id = 'fix-dlg'; d.className = 'acct-dlg mem-dlg fix-dlg';
    d.innerHTML = '<div class="fix-body"></div><ul class="fix-log" aria-live="polite"></ul>';
    d.addEventListener('close', () => document.querySelectorAll('tr.fixing').forEach((x) => x.classList.remove('fixing')));
    document.body.appendChild(d);
  }
  const body = d.querySelector('.fix-body'), log = d.querySelector('.fix-log');
  const u = ctx.auth.currentUser, row = rec.row, role = myRole();
  const all = btns(), pos = all.findIndex((b) => b.dataset.fix === String(i));
  const prev = pos > 0 ? +all[pos - 1].dataset.fix : null, next = pos >= 0 && pos < all.length - 1 ? +all[pos + 1].dataset.fix : null;
  const cols = Object.keys(row).filter((c) => c && !HIDE.test(c) && !PRIVATE.test(c));
  const filled = cols.filter((c) => String(row[c] || '').trim()), empty = cols.filter((c) => !String(row[c] || '').trim());
  const field = (c) => { const v = String(row[c] || ''); const long = v.length > 60;
    return `<label class="fix-f"><span>${esc(c)}</span>${long ? `<textarea rows="2" data-col="${esc(c)}">${esc(v)}</textarea>` : `<input data-col="${esc(c)}" value="${esc(v)}">`}</label>`; };
  const h1 = document.querySelector('h1'), title = h1 ? h1.textContent.trim() : '';
  body.innerHTML = `<button type="button" class="al-x" aria-label="${esc(S.cancel)}">×</button><h2>${esc(role ? S.titleT : S.title)}</h2>
    ${sentN ? '' : `<p class="mem-lead">${esc(role ? S.leadT(role) : S.lead)}</p>`}
    <div class="fix-nav"><button type="button" class="linkbtn" data-go="${prev ?? ''}"${prev === null ? ' disabled' : ''}>← ${esc(S.prev)}</button>
      <span class="fix-rec">${/^ИСТ-/.test(row.ID) ? `${esc(L3('Источник', 'Крыніца', 'Source'))} <b>${esc(row.ID.replace(/^.*-/, ''))}</b>` : `${esc(S.rec)} <b>${esc(row.ID)}</b>`} · ${esc(rec.sheet || '')}${pos >= 0 ? ` · ${pos + 1} ${esc(S.of)} ${all.length}` : ''}</span>
      <button type="button" class="linkbtn" data-go="${next ?? ''}"${next === null ? ' disabled' : ''}>${esc(S.next)} →</button></div>
    ${u.emailVerified ? `<form class="mem-form">
      <div class="fix-grid">${filled.map(field).join('')}</div>
      ${empty.length ? `<details class="fix-more"><summary>${esc(S.more)} (${empty.length})</summary><div class="fix-grid">${empty.map(field).join('')}</div></details>` : ''}
      <label class="fix-why">${esc(S.why)}${role ? ` <small>(${esc(S.opt)})</small>` : ''}<textarea name="why" rows="2" maxlength="2000" placeholder="${esc(S.whyPh)}">${esc(lastWhy)}</textarea></label>
      <label class="chk"><input type="checkbox" name="anon"${lastAnon ? ' checked' : ''}> ${esc(S.anon)}${u.displayName ? ` <small>(${esc(u.displayName)})</small>` : ''}</label>
      <p class="al-msg" role="status"></p>
      <div class="mem-btns"><button type="submit" class="al-main">${esc(role ? (next === null ? S.apply : S.applyNext) : (next === null ? S.send : S.sendNext))}</button><span class="fix-key">Ctrl+Enter</span></div>
    </form>` : `<p class="al-msg">${esc(S.verify)}</p>`}`;
  body.querySelector('.al-x').addEventListener('click', () => d.close());
  body.querySelectorAll('[data-go]').forEach((b) => b.addEventListener('click', () => { if (b.dataset.go !== '') openDialog(+b.dataset.go); }));
  if (!d.open) d.showModal();
  mark(i);
  const f = body.querySelector('form'); if (!f) return;
  if (!role) roleSoon().then((r) => { if (r && d.open && body.contains(f) && !f.querySelector('.chg') && !f.why.value.trim().replace(lastWhy, '')) openDialog(i); });
  const msg = body.querySelector('.al-msg');
  f.querySelectorAll('[data-col]').forEach((x) => x.addEventListener('input', () => x.classList.toggle('chg', x.value.trim() !== String(row[x.dataset.col] || '').trim())));
  f.addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); f.requestSubmit(); } });
  const first = f.querySelector('[data-col]'); if (first) first.focus({ preventScroll: true });
  f.addEventListener('submit', (ev) => {
    ev.preventDefault();
    const changes = [...f.querySelectorAll('[data-col]')].map((x) => ({ col: x.dataset.col, old: String(row[x.dataset.col] || ''), new: x.value.trim() }))
      .filter((c) => c.new !== c.old.trim()).slice(0, 30);
    const why = f.why.value.trim();
    if (!changes.length && why.length < 10) { msg.textContent = S.none; return; }
    if (!role && why.length < 5) { msg.textContent = S.whyShort; f.why.focus(); return; }
    lastWhy = why; lastAnon = f.anon.checked;
    send({ target: targetId(), doc: window.JankaDoc || '', over: rec.over ? 1 : 0, page: location.href.slice(0, 300), title: title.slice(0, 150), recId: String(row.ID), sheet: rec.sheet || '', sheetId: rec.sheetId ? `https://docs.google.com/spreadsheets/d/${rec.sheetId}/edit` : '',
      changes, comment: why, anon: f.anon.checked, name: u.displayName || '', lang: LANG }, String(row.ID), log,
      () => changes.forEach((c) => { row[c.col] = c.new; }),
      next === null ? (a) => { const p = body.querySelector('.fix-end'); if (!p) return;
        if (!a) p.textContent = S.err; else if (a.applied && !a.queued) p.textContent = S.done; else if (a.applied) p.textContent = S.partly(a.applied, a.queued); else p.textContent = role ? S.doneQ : S.thanks; } : null);
    sentN = sentN || 1;
    if (next !== null) openDialog(next);
    else f.outerHTML = `<p class="al-msg ok fix-end">${esc(S.sendingT)}</p><p class="mem-none">${esc(S.lastOnPage)}</p>`;   /* итог — по ответу сервера: «внесена» или «на рассмотрении» */
  });
}
