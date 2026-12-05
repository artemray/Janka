/* «Вести Возного» на странице «Управление» (admin.html; просьба автора 04.12.2026) — только великий князь.
   Последние 200 вестей сервера (лист «Вести»: владения, сословия, свои вести), и скрытые тоже. Вести одного человека одного вида
   в одну минуту — одной строкой («взял в дедичное держанье 38 мест»). «Скрыть» — пометка «нет» в «Показывать», ничего не удаляется;
   «Вернуть» — снять пометку. Вести о документах берутся из data/added.json и здесь не правятся. */
/* свёрнут по умолчанию (просьба автора 05.12.2026); при перерисовке — как был */
const OPEN = (m) => (m.querySelector(':scope > details[open]') ? ' open' : '');
const L3 = (ru, be, en) => (LANG === 'be' ? be : LANG === 'en' ? en : ru);
const S = {
  title: L3('Вести Возного', 'Весткі Вознага', 'The woźny’s news'),
  lead: L3('Последние вести о владениях, сословиях и свои вести. Ошибочную весть можно скрыть — она исчезнет у Возного, но не удалится; «Вернуть» покажет её снова. Вести о документах здесь не правятся.',
    'Апошнія весткі пра ўладанні, саслоўі і свае весткі. Памылковую вестку можна схаваць — яна знікне ў Вознага, але не выдаліцца; «Вярнуць» пакажа яе зноў. Весткі пра дакументы тут не правяцца.',
    'Recent news about holdings, estates and your own announcements. A wrong item can be hidden — it disappears from the woźny but is not deleted; “Restore” shows it again. News about documents is not edited here.'),
  kind: { land: L3('владения', 'уладанні', 'holdings'), rank: L3('сословие', 'саслоўе', 'estate'), text: L3('своя весть', 'свая вестка', 'announcement') },
  hide: L3('Скрыть', 'Схаваць', 'Hide'), show: L3('Вернуть', 'Вярнуць', 'Restore'), hidden: L3('скрыта', 'схавана', 'hidden'),
  more: (n) => L3(`ещё ${n}`, `яшчэ ${n}`, `${n} more`),
  prev: L3('← новее', '← навейшыя', '← newer'), next: L3('раньше →', 'раней →', 'older →'),
  err: L3('Не получилось. Попробуйте ещё раз.', 'Не атрымалася. Паспрабуйце яшчэ раз.', 'Something went wrong. Please try again.'),
};

(async function () {
  if (!window.JANKA_EDITS) return;
  const ctx = await window.JankaReady; if (!ctx) return;
  ctx.A.onAuthStateChanged(ctx.auth, async (u) => {
    const mount = document.getElementById('adm-vesti'); if (!mount) return;
    mount.innerHTML = '';
    if (!u || !u.emailVerified) return;
    for (let i = 0; i < 40 && !window.JankaApi; i++) await new Promise((r) => setTimeout(r, 100));
    const O = await loadOwners(true); const me = O && O.people && O.people[u.uid];
    if (!me || me.rank !== 'великий князь') return;
    const [V, P] = await Promise.all([loadJSON('data/villages.json').catch(() => []), loadJSON('data/places.json').catch(() => [])]);
    const NM = {}; V.forEach((v) => { NM['v:' + v.id] = pick(v.name); }); P.forEach((p) => { NM['p:' + p.id] = pick(p.name); });
    const nm = (t) => NM[t] || (O.names && O.names[t]) || t.replace(/^[a-z]:/, '');
    let G = [], page = 0; const PG = 15;
    const load = async () => {
      const r = await window.JankaApi('vest', { list: 1 }).catch(() => null);
      if (!r || !r.ok) { mount.innerHTML = `<details class="acct-card vol adm-lazy"${OPEN(mount)}><summary><h2>${esc(S.title)}</h2></summary><p class="mem-none">${esc(S.err)}</p></details>`; return; }
      /* одна строка — вести одного человека одного вида в одну минуту */
      const by = new Map(); G = [];
      r.list.forEach((x) => { const k = x.kind === 'text' ? 'n' + x.n : `${x.name}|${x.kind}|${x.date.slice(0, 16)}`;
        let g = by.get(k); if (!g) { g = { k, date: x.date, kind: x.kind, name: x.name, rows: [] }; by.set(k, g); G.push(g); } g.rows.push(x); });
      draw();
    };
    const when = (d) => { const t = new Date(d); return isNaN(t) ? d : t.toLocaleString(LANG === 'en' ? 'en-GB' : LANG === 'be' ? 'be-BY' : 'ru-RU', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Belgrade' }); };
    const text = (g) => {
      if (g.kind === 'text') return esc(g.rows[0].ru);
      const ws = [...new Set(g.rows.flatMap((x) => x.what.split(',').map((s) => s.trim()).filter(Boolean)))];
      if (g.kind === 'rank') return esc(ws.join(', '));
      return esc(ws.slice(0, 6).map(nm).join(', ')) + (ws.length > 6 ? ` <span class="mem-none">${esc(S.more(ws.length - 6))}</span>` : '');
    };
    const draw = () => {
      const part = G.slice(page * PG, page * PG + PG);
      const li = (g, i) => { const off = g.rows.every((x) => x.hidden), some = !off && g.rows.some((x) => x.hidden);
        return `<li data-i="${page * PG + i}"${off ? ' style="opacity:.55"' : ''}><span class="mem-none">${esc(when(g.date))} · ${esc(S.kind[g.kind] || g.kind)}${off ? ' · ' + esc(S.hidden) : some ? ' · ' + esc(S.hidden) + ' ' + g.rows.filter((x) => x.hidden).length + '/' + g.rows.length : ''}</span><br>
          ${g.name ? `<b>${esc(g.name)}</b> — ` : ''}${text(g)}${g.rows.length > 1 ? ` <span class="mem-none">(${g.rows.length})</span>` : ''}
          <button type="button" class="linkbtn" data-act="${off ? 1 : 0}">${esc(off ? S.show : S.hide)}</button></li>`; };
      mount.innerHTML = `<details class="acct-card vol adm-lazy"${OPEN(mount)}><summary><h2>${esc(S.title)}</h2></summary><p class="mem-none">${esc(S.lead)}</p>
        <ul class="vol-list" style="columns:1">${part.map(li).join('')}</ul>
        <p class="vs-pg"><button type="button" data-p="-1"${page ? '' : ' disabled'}>${esc(S.prev)}</button> <span>${page + 1}</span> <button type="button" data-p="1"${(page + 1) * PG < G.length ? '' : ' disabled'}>${esc(S.next)}</button></p>
        <p class="mem-none vol-msg" role="status"></p></details>`;
    };
    mount.onclick = async (ev) => {
      const p = ev.target.closest('[data-p]'); if (p && !p.disabled) { page = Math.max(0, page + +p.dataset.p); draw(); return; }
      const b = ev.target.closest('[data-act]'); if (!b) return;
      const g = G[+b.closest('li').dataset.i], show = b.dataset.act === '1'; b.disabled = true;
      let bad = 0;
      for (const x of g.rows.filter((r) => r.hidden !== !show)) {
        const r = await window.JankaApi('vest', { row: x.n, show: show ? 1 : 0 }).catch(() => null);
        if (r && r.ok) x.hidden = !show; else bad++;
      }
      draw(); if (bad) { const m = mount.querySelector('.vol-msg'); if (m) m.textContent = S.err; }
    };
    load();
  });
})();
