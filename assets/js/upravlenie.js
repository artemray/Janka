/* «Управление» (admin.html) — только для князя (сословие в листе «Люди» таблицы правок; проверяет сервер).
   Люди и сословия, начисление монет, правки, воспоминания (vosp.js → #adm-mem), посещения (GoatCounter).
   Данные — Apps Script (window.JANKA_EDITS): action admin / setRank / credit. */
let ctx;
const box = document.getElementById('adm'), msg = document.getElementById('adm-msg');
const money = (g) => (window.JankaMoney ? window.JankaMoney(g, 1) : g + ' гр.');
async function api(action, extra) {
  const r = await fetch(window.JANKA_EDITS, { method: 'POST', headers: { 'Content-Type': 'text/plain;charset=utf-8' },
    body: JSON.stringify(Object.assign({ action, token: await ctx.auth.currentUser.getIdToken() }, extra || {})) });
  return r.json();
}
const fmtD = (iso) => (iso ? new Date(iso + 'T12:00:00Z').toLocaleDateString('ru-RU', { day: 'numeric', month: 'short', year: 'numeric' }) : '');
/* названия храмов и мест для владений дедичей */
let NAMES = {};
async function loadNames() {
  if (Object.keys(NAMES).length) return;
  try {
    const [p, v] = await Promise.all(['data/places.json', 'data/villages.json'].map((u) => fetch(u, { cache: 'no-cache' }).then((r) => r.json())));
    p.forEach((x) => { NAMES['p:' + x.id] = (x.name.ru || '') + ' (храм)'; });
    v.filter((x) => x.page !== false).forEach((x) => { NAMES['v:' + x.id] = x.name.ru || x.id; });
  } catch (e) {}
}
const landName = (t) => NAMES[t] || t;
const landLink = (t) => `<a href="${t[0] === 'p' ? 'prihod.html?p=' : 'derevnja.html?v='}${encodeURIComponent(t.slice(2))}" target="_blank" rel="noopener">${esc(landName(t))}</a>`;
const ST = ['новая', 'внести', 'сомнительно', 'внесено', 'отклонено'];

(async function () {
  if (!window.JANKA_EDITS) { msg.textContent = 'Сервер не настроен.'; return; }
  ctx = await window.JankaReady;
  if (!ctx) { msg.textContent = 'Вход не настроен.'; return; }
  ctx.A.onAuthStateChanged(ctx.auth, async (u) => {
    box.innerHTML = '';
    if (!u) { msg.innerHTML = 'Войдите, чтобы открыть управление. <button type="button" class="linkbtn" id="adm-in">Войти</button>'; document.getElementById('adm-in').onclick = () => window.JankaLogin(); return; }
    msg.textContent = 'Загрузка…';
    try {
      const [d] = await Promise.all([api('admin'), loadNames()]);
      if (!d.ok) { msg.textContent = d.err === 'forbidden' ? 'Этот раздел доступен только составителю сайта.' : 'Не удалось загрузить данные (' + d.err + ').'; return; }
      msg.textContent = ''; draw(d);
    } catch (e) { msg.textContent = 'Не удалось загрузить данные. Попробуйте обновить страницу.'; }
  });
})();

function draw(d) {
  const P = d.people, peasants = P.filter((p) => p.rank === 'крестьянин').length;
  const week = new Date(Date.now() - 7 * 864e5).toISOString().slice(0, 10);
  const fresh = P.filter((p) => p.first >= week).length;
  box.innerHTML = `
  <div class="adm-tiles">
    <a href="#adm-people"><b>${P.length}</b><span>людей с подтверждённой почтой</span></a>
    <a href="#adm-people"><b>${fresh}</b><span>новых за неделю</span></a>
    <a href="#adm-edits"><b>${d.edits['новая'] || 0}</b><span>новых правок</span></a>
    <a href="#adm-edits"><b>${(d.edits['внести'] || 0) + (d.edits['сомнительно'] || 0)}</b><span>правок ждут решения</span></a>
    <a href="#adm-edits"><b>${d.edits['внесено'] || 0}</b><span>правок внесено</span></a>
    <a href="https://janka.goatcounter.com" target="_blank" rel="noopener"><b>↗</b><span>посещения (GoatCounter)</span></a>
  </div>

  <section class="acct-card mem-acc adm-sec" id="adm-people">
    <h2>Люди и сословия</h2>
    <p class="mem-none">Шляхтич становится дедичем деревни или храма, когда вы отдаёте их ему: там он правит записи сразу, без проверки; в остальных местах и у крестьян правки идут на разбор. У каждой деревни или храма один дедич, его имя видно на их странице («Дедич: …»). Здесь только те, кто заходил на сайт с подтверждённой почтой после 28.11.2026; полный список аккаунтов — в консоли Firebase: Authentication → Users.</p>
    <div class="tablebox"><table class="adm-t"><thead><tr><th>Человек</th><th>Сословие</th><th>Впервые</th><th>Последний раз</th><th>Дедич в</th><th class="num">Правки: внесено · ждут · откл.</th><th class="num">Баланс</th><th></th></tr></thead>
    <tbody>${P.map((p) => `<tr data-uid="${esc(p.uid)}"><td><b>${esc(p.name || '—')}</b><br><small>${esc(p.email)}</small></td>
      <td>${p.rank === 'князь' ? '<span class="wal-rank">князь</span>' : `<select data-rank><option value=""${p.rank === 'крестьянин' ? ' selected' : ''}>крестьянин</option><option value="шляхтич"${p.rank === 'шляхтич' ? ' selected' : ''}>шляхтич</option></select>`}</td>
      <td class="nowrap">${esc(fmtD(p.first))}</td><td class="nowrap">${esc(fmtD(p.last))}</td>
      <td class="adm-lands">${p.rank === 'крестьянин' ? '<small>—</small>' : `${(p.lands || []).map((t) => `<span class="adm-land" data-t="${esc(t)}">${landLink(t)}<button type="button" title="убрать" data-rm>×</button></span>`).join('')}<input list="adm-places" placeholder="+ деревня или храм" data-add>`}</td>
      <td class="num">${p.accepted} · ${p.pending} · ${p.rejected}</td><td class="num nowrap">${esc(money(p.balance))}</td>
      <td><button type="button" class="linkbtn" data-pay>+ монеты</button></td></tr>`).join('')}</tbody></table></div>
    <datalist id="adm-places">${Object.entries(NAMES).sort((a, b) => a[1].localeCompare(b[1], 'ru')).map(([k, n]) => `<option value="${esc(n)} · ${esc(k)}">`).join('')}</datalist>
    <p class="mem-none">${P.length} чел. · шляхтичей: ${P.filter((p) => p.rank === 'шляхтич').length} · крестьян: ${peasants}</p>
  </section>

  <section class="acct-card mem-acc adm-sec" id="adm-pay">
    <h2>Начислить монеты</h2>
    <p class="mem-none">За деньги, присланные материалы или работу. Можно и списать — со знаком минус. 1 злотый = 30 грошей, 1 талер = 240 грошей. Запись попадёт в лист «Операции».</p>
    <form class="adm-form">
      <label>Кому<select name="uid">${P.map((p) => `<option value="${esc(p.uid)}">${esc(p.name || p.email)} — ${esc(p.email)}</option>`).join('')}</select></label>
      <label>Сколько<span class="adm-sum"><input name="n" type="number" step="1" value="1" required><select name="unit"><option value="1">грошей</option><option value="30" selected>злотых</option><option value="240">талеров</option></select></span></label>
      <label class="adm-why">За что<input name="why" required maxlength="300" placeholder="Например: сканы метрик Озера 1790-х"></label>
      <button type="submit" class="btn-line">Начислить</button><span class="adm-res" role="status"></span>
    </form>
  </section>

  <section class="acct-card mem-acc adm-sec" id="adm-edits">
    <h2>Правки</h2>
    <p>${ST.map((s) => `${s}: <b>${d.edits[s] || 0}</b>`).join(' · ')} · <a href="${esc(d.editsUrl)}" target="_blank" rel="noopener">таблица правок ↗</a></p>
    <div class="tablebox"><table class="adm-t"><thead><tr><th>Дата</th><th>Статус</th><th>Запись</th><th>Поле: было → стало</th><th>Обоснование</th><th>Кто</th></tr></thead>
    <tbody>${d.recent.map((e) => `<tr><td class="nowrap">${esc(fmtD(e.date))}</td><td>${esc(e.status)}</td>
      <td class="nowrap"><a href="${esc(e.page)}" target="_blank" rel="noopener">${esc(e.recId)}</a>${e.table ? ` · <a href="${esc(e.table)}" target="_blank" rel="noopener">${esc(e.sheet || 'таблица')}</a>` : ` · ${esc(e.sheet)}`}</td>
      <td>${e.col ? `<b>${esc(e.col)}</b>: <s>${esc(e.old || '—')}</s> → ${esc(e.now || '—')}` : '—'}</td><td>${esc(e.why)}${e.note ? `<br><small>${esc(e.note)}</small>` : ''}</td><td>${esc(e.who || '—')}</td></tr>`).join('') || '<tr><td colspan="6" class="empty">Правок пока нет.</td></tr>'}</tbody></table></div>
  </section>`;

  box.querySelectorAll('[data-rank]').forEach((sel) => sel.addEventListener('change', async () => {
    sel.disabled = true;
    try { const r = await api('setRank', { uid: sel.closest('tr').dataset.uid, rank: sel.value }); if (r.ok) draw(r); else { alertRow(sel, r.err); sel.disabled = false; } }
    catch (e) { sel.disabled = false; }
  }));
  const saveLands = async (tr, lands, el) => {
    el.disabled = true;
    try { const r = await api('setLands', { uid: tr.dataset.uid, lands }); if (r.ok) draw(r); else { el.disabled = false; alertRow(el, r.err === 'taken' ? `уже есть дедич: ${r.who}` : r.err); } }
    catch (e) { el.disabled = false; }
  };
  const cur = (tr) => [...tr.querySelectorAll('.adm-land')].map((x) => x.dataset.t);
  box.querySelectorAll('[data-add]').forEach((inp) => inp.addEventListener('change', () => {
    const m = /·\s*([pv]:[a-z0-9-]+)\s*$/.exec(inp.value); if (!m) return;
    const tr = inp.closest('tr'), l = cur(tr); if (!l.includes(m[1])) l.push(m[1]);
    saveLands(tr, l, inp);
  }));
  box.querySelectorAll('[data-rm]').forEach((b) => b.addEventListener('click', () => {
    const tr = b.closest('tr'); saveLands(tr, cur(tr).filter((t) => t !== b.closest('.adm-land').dataset.t), b);
  }));
  box.querySelectorAll('[data-pay]').forEach((b) => b.addEventListener('click', () => {
    const f = box.querySelector('.adm-form'); f.uid.value = b.closest('tr').dataset.uid;
    document.getElementById('adm-pay').scrollIntoView({ behavior: 'smooth', block: 'start' }); f.n.focus();
  }));
  const f = box.querySelector('.adm-form');
  f.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const coins = Math.round(+f.n.value * +f.unit.value), res = f.querySelector('.adm-res'), bt = f.querySelector('button');
    if (!coins) { res.textContent = 'Укажите число.'; return; }
    bt.disabled = true; res.textContent = '';
    try {
      const r = await api('credit', { uid: f.uid.value, coins, why: f.why.value.trim() });
      if (!r.ok) { res.textContent = 'Не получилось (' + r.err + ').'; bt.disabled = false; return; }
      const who = f.uid.selectedOptions[0].textContent; draw(r);
      box.querySelector('.adm-res').textContent = `✓ ${coins > 0 ? 'Начислено' : 'Списано'}: ${money(Math.abs(coins))} — ${who}`;
    } catch (e) { res.textContent = 'Не получилось. Попробуйте ещё раз.'; bt.disabled = false; }
  });
}
function alertRow(el, err) { const td = el.closest('td'); const s = document.createElement('small'); s.textContent = ' ошибка: ' + err; td.appendChild(s); }
