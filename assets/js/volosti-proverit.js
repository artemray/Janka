/* «Проверить волости 1909 г.» на странице «Управление» (admin.html; просьба автора 04.12.2026).
   Места, чья волость 1909 г. под вопросом (data/spravochnik/volosti-proverit.json): поставлены по соседним деревням,
   или список 1909 г. ставит их в другую волость, или их нет в списке. Видят только староста (места своих уездов)
   и великий князь (все). Перенести — тем же volostEdit, что и в «Деревнях волости» (сервер проверяет права);
   перенесённое место из списка уходит. Храмы (p:) не переносятся: они в волости своей деревни. */
/* свёрнут по умолчанию (просьба автора 05.12.2026); при перерисовке — как был */
const OPEN = (m) => (m.querySelector(':scope > details[open]') ? ' open' : '');
const L3 = (ru, be, en) => (LANG === 'be' ? be : LANG === 'en' ? en : ru);
const S = {
  title: L3('Проверить волости 1909 г.', 'Праверыць воласці 1909 г.', 'Check the 1909 volosts'),
  lead: L3('Места, у которых волость 1909 г. поставлена неуверенно. Проверьте по источникам; если место стоит не в той волости — перенесите. Перенесённое место из списка уходит.',
    'Месцы, у якіх воласць 1909 г. пастаўлена няўпэўнена. Праверце па крыніцах; калі месца стаіць не ў той воласці — перанясіце. Перанесенае месца са спісу знікае.',
    'Places whose 1909 volost is uncertain. Check against the sources; if a place is in the wrong volost, move it. A moved place leaves the list.'),
  why: {
    n: L3('в списке 1909 г. не найдено — поставлено по соседним деревням', 'у спісе 1909 г. не знойдзена — пастаўлена па суседніх вёсках', 'not found in the 1909 list — placed by neighbouring villages'),
    d: L3('список 1909 г. ставит в другую волость', 'спіс 1909 г. ставіць у іншую воласць', 'the 1909 list puts it in another volost'),
    x: L3('в списке 1909 г. нет (возможно, появилось позже)', 'у спісе 1909 г. няма (магчыма, з’явілася пазней)', 'not in the 1909 list (perhaps founded later)'),
    m: L3('в списке 1909 г. — в другой волости или в нескольких', 'у спісе 1909 г. — у іншай воласці або ў некалькіх', 'in the 1909 list — in another volost or in several'),
  },
  now: L3('сейчас', 'цяпер', 'now'),
  offer: L3('список предлагает', 'спіс прапануе', 'the list suggests'),
  move: L3('перенести в…', 'перанесці ў…', 'move to…'),
  ok: L3('Верно', 'Слушна', 'Correct'), okTip: L3('Место стоит в правильной волости — убрать из списка', 'Месца стаіць у правільнай воласці — прыбраць са спісу', 'The place is in the right volost — remove it from the list'),
  church: L3('храм — в волости своей деревни', 'храм — у воласці сваёй вёскі', 'a church follows its village'),
  done: L3('Всё проверено.', 'Усё праверана.', 'All checked.'),
  err: { forbidden: L3('Эту волость вы не держите.', 'Гэтую воласць вы не трымаеце.', 'You do not hold this volost.'),
    any: L3('Не получилось. Попробуйте ещё раз.', 'Не атрымалася. Паспрабуйце яшчэ раз.', 'Something went wrong. Please try again.') },
};

(async function () {
  if (!window.JANKA_EDITS) return;
  const ctx = await window.JankaReady; if (!ctx) return;
  ctx.A.onAuthStateChanged(ctx.auth, async (u) => {
    const mount = document.getElementById('adm-check'); if (!mount) return;
    mount.innerHTML = '';
    if (!u || !u.emailVerified) return;
    for (let i = 0; i < 40 && !window.JankaApi; i++) await new Promise((r) => setTimeout(r, 100));
    let O = await loadOwners(true); const me = O && O.people && O.people[u.uid];
    if (!me || ['староста', 'великий князь'].indexOf(me.rank) < 0) return;
    const gk = me.rank === 'великий князь';
    const myU = new Set((me.lands || []).filter((x) => x[0] === 'u').map((x) => x.slice(2)));
    if (!gk && !myU.size) return;
    const [D, U, V, P] = await Promise.all([loadJSON('data/spravochnik/volosti-proverit.json').catch(() => null), loadUezd(),
      loadJSON('data/villages.json').catch(() => []), loadJSON('data/places.json').catch(() => [])]);
    if (!D || !D.t) return;
    const NM = {}; V.forEach((v) => { NM['v:' + v.id] = pick(v.name); }); P.forEach((p) => { NM['p:' + p.id] = pick(p.name); });
    const wName = (w) => (U.w[w] ? pick(U.w[w]).replace(/ (волость|воласць|volost)$/, '') : w);
    const uOf = (w) => (U.w[w] || {}).uezd;
    /* открыто: место ещё в той волости, где его пометили (перенесли — вопрос снят) */
    /* «Верно» (04.12.2026): сервер отдаёт volosti.ok {место: волость} — тогда есть кнопка; отмеченное «Верно» из списка уходит */
    const canOk = !!(O && O.volosti && O.volosti.ok); let OK = (canOk && O.volosti.ok) || {};
    const open = () => Object.entries(D.t).filter(([t, e]) => U.mw[t] === e.w && OK[t] !== e.w && (gk || myU.has(uOf(e.w))));
    const canTo = (w) => gk || myU.has(uOf(w));
    const choices = (t, e) => {
      const near = Object.keys(U.w).filter((w) => w !== e.w && uOf(w) === uOf(e.w));
      const sug = (e.to || []).filter((w) => w !== e.w);
      return [...new Set(sug.concat(near.sort((a, b) => wName(a).localeCompare(wName(b)))))].filter(canTo);
    };
    const row = ([t, e]) => {
      const ch = t[0] === 'v' ? choices(t, e) : [];
      return `<li data-t="${esc(t)}" data-w="${esc(e.w)}"><a href="${targetHref(t)}" target="_blank" rel="noopener">${esc(NM[t] || t.slice(2))}</a>
        <span class="mem-none"> · ${esc(S.now)}: <b>${esc(wName(e.w))}</b> · ${esc(S.why[e.why] || '')}${(e.to || []).length ? ` · ${esc(S.offer)}: ${esc(e.to.map(wName).join(', '))}` : ''}</span>
        ${t[0] === 'v' ? `<span class="vol-act">${canOk && canTo(e.w) ? `<button type="button" class="linkbtn" data-ok title="${esc(S.okTip)}">✓ ${esc(S.ok)}</button> ` : ''}${ch.length ? `<select data-move aria-label="${esc(S.move)}"><option value="">${esc(S.move)}</option>${ch.map((w) => `<option value="${esc(w)}">${esc(wName(w))}${(e.to || []).indexOf(w) >= 0 ? ' ★' : ''}</option>`).join('')}</select>` : ''}</span>`
        : ` <small class="mem-none">(${esc(S.church)})</small>${canOk && canTo(e.w) ? ` <span class="vol-act"><button type="button" class="linkbtn" data-ok title="${esc(S.okTip)}">✓ ${esc(S.ok)}</button></span>` : ''}`}</li>`;   /* храм — тоже «Верно» (06.12.2026) */
    };
    const draw = () => {
      const L = open();
      const by = {}; L.forEach((x) => { const uz = uOf(x[1].w); (by[uz] = by[uz] || []).push(x); });
      const uName = (uz) => pick(U.u[uz] || { ru: uz });
      const blocks = Object.keys(by).sort((a, b) => uName(a).localeCompare(uName(b))).map((uz) => {
        const R = by[uz].sort((a, b) => wName(a[1].w).localeCompare(wName(b[1].w)) || (NM[a[0]] || '').localeCompare(NM[b[0]] || ''));
        return `<details class="vol-card"${Object.keys(by).length <= 2 ? ' open' : ''}><summary><b>${esc(uName(uz))}</b> <span class="mem-none">· ${R.length}</span></summary><ul class="vol-list">${R.map(row).join('')}</ul><p class="mem-none vol-msg" role="status"></p></details>`;
      });
      if (!L.length) { mount.innerHTML = ''; return; }   /* всё проверено — раздела нет (просьба автора 06.12.2026) */
      mount.innerHTML = `<details class="acct-card vol adm-lazy"${OPEN(mount)}><summary><h2>${esc(S.title)} <span class="mem-none">· ${L.length}</span></h2></summary><p class="mem-none">${esc(S.lead)}</p>${blocks.join('') || `<p class="mem-none">${esc(S.done)}</p>`}</details>`;
    };
    draw();
    mount.onclick = async (ev) => {   /* «Верно» — место в правильной волости */
      const b = ev.target.closest('[data-ok]'); if (!b) return;
      const li = b.closest('li'), t = li.dataset.t, w = li.dataset.w, box = li.closest('.vol-card');
      b.disabled = true;
      const r = await window.JankaApi('volostEdit', { w, place: t, op: 'check', name: NM[t] || '', why: 'проверка волостей 1909 г.: верно' }).catch(() => null);
      if (r && r.ok) {
        if (r.volosti) { OK = r.volosti.ok || OK; applyVolosti(U, r.volosti); try { sessionStorage.removeItem('janka-owners6'); } catch (e) {} }
        OK[t] = w; draw();
      } else { b.disabled = false; const m = box && box.querySelector('.vol-msg'); if (m) m.textContent = (r && S.err[r.err]) || S.err.any; }
    };
    mount.onchange = async (ev) => {   /* свойство, а не addEventListener: при повторном входе обработчик не удваивается */
      const sel = ev.target.closest('[data-move]'); if (!sel || !sel.value) return;
      const li = sel.closest('li'), t = li.dataset.t, w = li.dataset.w, box = li.closest('.vol-card');
      sel.disabled = true;
      const r = await window.JankaApi('volostEdit', { w, to: sel.value, place: t, op: 'move', name: NM[t] || '', why: 'проверка волостей 1909 г.' }).catch(() => null);
      if (r && r.ok) {
        if (r.volosti) { applyVolosti(U, r.volosti); try { sessionStorage.removeItem('janka-owners6'); } catch (e) {} }
        U.mw[t] = sel.value; draw();
      } else { sel.disabled = false; sel.value = ''; const m = box && box.querySelector('.vol-msg'); if (m) m.textContent = (r && S.err[r.err]) || S.err.any; }
    };
  });
})();

/* «Вести Возного» (04.12.2026) — подключается отсюда, чтобы не править admin.html (его версии меняют все чаты сразу) */
(() => { const me = document.querySelector('script[src*="volosti-proverit.js"]'), v = me ? (me.src.split('v=')[1] || '') : '';
  if (!document.getElementById('adm-vesti')) { const c = document.getElementById('adm-check'), d = document.createElement('div'); d.id = 'adm-vesti'; d.className = 'adm-vol'; if (c) c.after(d); }
  import('./vesti-upr.js' + (v ? '?v=' + v : '')).catch(() => {}); })();
