/* «Деревни волости» на странице «Управление владением» (admin.html; решение автора 01.12.2026).
   Державца — в своей волости, староста — в волостях своего уезда (великий князь — в волостях, которые держит сам) видят состав волости:
   убрать деревню, перенести в другую свою волость, добавить из справочника (места сайта и населённые пункты OSM, data/mesta-vybor.json)
   или добавить деревню, которой в справочнике нет (старый хутор и т. п.) — с коротким обоснованием, откуда она известна.
   Сервер — Apps Script: volostEdit / volostNew, лист «Состав волостей»; состав поверх справочника — owners().volosti (common.js applyVolosti). */
const L3 = (ru, be, en) => (LANG === 'be' ? be : LANG === 'en' ? en : ru);
const S = {
  title: L3('Деревни волости', 'Вёскі воласці', 'Villages of the volost'),
  lead: L3('Состав ваших волостей. Деревню можно убрать, перенести в другую вашу волость или добавить — из справочника мест Беларуси. Если деревни в справочнике нет (старый хутор, застенок, исчезнувшая деревня), добавьте её отдельно и коротко напишите, откуда она известна. За каждую добавленную деревню — грош.',
    'Склад вашых валасцей. Вёску можна прыбраць, перанесці ў іншую вашу воласць або дадаць — з даведніка месцаў Беларусі. Калі вёскі ў даведніку няма (стары хутар, засценак, зніклая вёска), дадайце яе асобна і коратка напішыце, адкуль яна вядомая. За кожную дададзеную вёску — грош.',
    'The make-up of your volosts. A village can be removed, moved to another of your volosts or added from the gazetteer of places in Belarus. If a village is not in the gazetteer (an old farmstead, a hamlet, a vanished village), add it separately with a short note on where it is known from. Each village added earns a grosz.'),
  none: L3('В волости пока нет деревень из справочника.', 'У воласці пакуль няма вёсак з даведніка.', 'No villages from the gazetteer in this volost yet.'),
  rm: L3('убрать из волости', 'прыбраць з воласці', 'remove from the volost'),
  rmQ: (n) => L3(`Убрать «${n}» из волости?`, `Прыбраць «${n}» з воласці?`, `Remove “${n}” from the volost?`),
  move: L3('перенести в…', 'перанесці ў…', 'move to…'),
  add: L3('+ Добавить деревню из справочника', '+ Дадаць вёску з даведніка', '+ Add a village from the gazetteer'),
  addPh: L3('Начните набирать название деревни', 'Пачніце набіраць назву вёскі', 'Start typing the village name'),
  addBtn: L3('Добавить', 'Дадаць', 'Add'),
  nf: L3('Нет в справочнике? Добавить новую деревню', 'Няма ў даведніку? Дадаць новую вёску', 'Not in the gazetteer? Add a new village'),
  nfName: L3('Название по-русски', 'Назва па-руску', 'Name in Russian'),
  nfBe: L3('Название по-белорусски', 'Назва па-беларуску', 'Name in Belarusian'),
  nfW: L3('Волость', 'Воласць', 'Volost'),
  nfWPh: L3('Начните набирать волость', 'Пачніце набіраць воласць', 'Start typing the volost'),
  nfXY: L3('Координаты (широта, долгота)', 'Каардынаты (шырата, даўгата)', 'Coordinates (latitude, longitude)'),
  nfXYPh: L3('например 53.9006, 27.5590 — правый клик по точке на Google или Яндекс картах', 'напрыклад 53.9006, 27.5590 — правы клік па пункце на Google ці Яндэкс картах', 'e.g. 53.9006, 27.5590 — right-click the spot on Google Maps'),
  nfLead: L3('Деревня, которой нет на современной карте (исчезнувшая деревня, хутор, застенок). Нужны оба названия и точка на карте.', 'Вёска, якой няма на сучаснай карце (зніклая вёска, хутар, засценак). Патрэбныя абедзве назвы і пункт на карце.', 'A village missing from the modern map (vanished village, farmstead, hamlet). Both names and a map point are required.'),
  nfWhy: L3('Откуда известна — коротко', 'Адкуль вядомая — коратка', 'Where it is known from — briefly'),
  nfWhyPh: L3('Например: застенок в ревизии 1834 г., НИАБ 333-9-…; на карте Шуберта 1860-х к северу от Буя', 'Напрыклад: засценак у рэвізіі 1834 г., НГАБ 333-9-…; на карце Шуберта 1860-х на поўнач ад Буя', 'For example: hamlet in the 1834 revision, NIAB 333-9-…; on the 1860s Schubert map north of Buj'),
  nfBtn: L3('Добавить новую деревню', 'Дадаць новую вёску', 'Add the new village'),
  newMark: L3('новая', 'новая', 'new'),
  noRmOwn: L3('У деревни есть дедич — убрать её из волости нельзя (перенести можно).', 'У вёскі ёсць дзедзіч — прыбраць яе з воласці нельга (перанесці можна).', 'The village has a dziedzic — it cannot be removed from the volost (it can be moved).'),
  noRmRec: L3('У деревни есть записи на сайте — убрать её из волости нельзя (перенести можно).', 'У вёскі ёсць запісы на сайце — прыбраць яе з воласці нельга (перанесці можна).', 'The village has records on the site — it cannot be removed from the volost (it can be moved).'),
  err: { owned: L3('У деревни есть дедич — убрать её нельзя.', 'У вёскі ёсць дзедзіч — прыбраць яе нельга.', 'The village has a dziedzic — it cannot be removed.'),
    records: L3('У деревни есть записи на сайте — убрать её нельзя.', 'У вёскі ёсць запісы на сайце — прыбраць яе нельга.', 'The village has records on the site — it cannot be removed.'),
    mentions: L3('Деревня упоминается в документах — убрать её нельзя.', 'Вёска згадваецца ў дакументах — прыбраць яе нельга.', 'The village is mentioned in documents — it cannot be removed.'),
    memories: L3('У деревни есть воспоминания — убрать её нельзя.', 'У вёскі ёсць успаміны — прыбраць яе нельга.', 'The village has memories — it cannot be removed.'),
    dup: L3('Эта деревня уже есть в этой точке — второй раз её добавить нельзя.', 'Гэтая вёска ўжо ёсць у гэтым пункце — другі раз яе дадаць нельга.', 'This village already exists at this point — it cannot be added twice.'),
    why: L3('Напишите, откуда известна деревня (хотя бы одно предложение).', 'Напішыце, адкуль вядомая вёска (хоць бы адзін сказ).', 'Please say where the village is known from (at least one sentence).'),
    forbidden: L3('Это не ваша волость.', 'Гэта не ваша воласць.', 'This is not your volost.'), limit: L3('Слишком много новых мест за час — попробуйте позже.', 'Занадта шмат новых месцаў за гадзіну — паспрабуйце пазней.', 'Too many new places this hour — try later.'),
    be: L3('Напишите название по-белорусски.', 'Напішыце назву па-беларуску.', 'Please give the name in Belarusian.'),
    coords: L3('Укажите координаты в Беларуси: широта, долгота (например 53.9006, 27.5590).', 'Пазначце каардынаты ў Беларусі: шырата, даўгата (напрыклад 53.9006, 27.5590).', 'Give coordinates in Belarus: latitude, longitude (e.g. 53.9006, 27.5590).'),
    vol: L3('Выберите волость из подсказок.', 'Выберыце воласць з падказак.', 'Pick a volost from the suggestions.'),
    pick: L3('Выберите деревню из подсказок.', 'Выберыце вёску з падказак.', 'Pick a village from the suggestions.'), data: L3('Проверьте название.', 'Праверце назву.', 'Check the name.'),
    any: L3('Не получилось. Попробуйте ещё раз.', 'Не атрымалася. Паспрабуйце яшчэ раз.', 'Something went wrong. Please try again.') },
  uezd: L3('Волости уезда', 'Воласці павета', 'Volosts of the district'),
};
let REF = null;   /* справочник: места сайта (v:) и OSM (o:), с районом и точкой */
async function ref() {
  if (!REF) REF = loadJSON('data/mesta-vybor.json').then((X) => X.p.map((e) => {
    const key = typeof e[0] === 'number' ? 'o:' + e[0] : e[0], ru = e[1] || e[2], be = e[2] || e[1], d = X.d[e[5]];
    return { key, ru, be, lat: e[3], lng: e[4], d: d ? d[LANG === 'be' ? 1 : 0] : '', n: norm(ru), nb: norm(be || ''), alt: norm(e[8] || '') };
  }));
  return REF;
}
const label = (x) => `${LANG === 'be' ? x.be : x.ru}${x.d ? ', ' + x.d : ''}`;
async function suggest(inp, dl) {
  const q = norm(inp.value.replace(/·.*$/, '')).trim();
  if (q.length < 3) { dl.innerHTML = ''; return; }
  const X = await ref(); if (norm(inp.value.replace(/·.*$/, '')).trim() !== q) return;
  const hit = X.filter((x) => x.n.startsWith(q) || x.nb.startsWith(q) || x.alt.includes(q)).sort((a, b) => (a.key[0] === 'v' ? 0 : 1) - (b.key[0] === 'v' ? 0 : 1) || a.n.length - b.n.length).slice(0, 30);
  dl.innerHTML = hit.map((x) => `<option value="${esc(label(x))} · ${x.key}">`).join('');
}
/* «53.9006, 27.5590», «53,9006 27,5590», «53.9006 N 27.5590 E»; перепутанный порядок (долгота первой) — поправить */
function parseXY(v) {
  let t = String(v || ''); if (t.indexOf('.') < 0) t = t.replace(/(\d),(\d)/g, '$1.$2');
  const n = (t.match(/-?\d+(?:\.\d+)?/g) || []).map(Number); if (n.length !== 2) return null;
  let [la, lo] = n; if (la < 45 && lo > 45) [la, lo] = [lo, la];
  return la > 45 && la < 60 && lo > 18 && lo < 40 ? { lat: Math.round(la * 1e6) / 1e6, lng: Math.round(lo * 1e6) / 1e6 } : null;
}
const keyOf = (v) => (/·\s*((?:v:[a-z0-9-]+)|(?:o:\d+))\s*$/.exec(v || '') || [])[1] || '';

(async function () {
  const mount = document.getElementById('adm-vol'); if (!mount || !window.JANKA_EDITS) return;
  const ctx = await window.JankaReady; if (!ctx) return;
  ctx.A.onAuthStateChanged(ctx.auth, async (u) => {
    mount.innerHTML = '';
    if (!u || !u.emailVerified) return;
    for (let i = 0; i < 40 && !window.JankaApi; i++) await new Promise((r) => setTimeout(r, 100));
    let O = await loadOwners(true); const me = O && O.people && O.people[u.uid];
    if (!me || ['державца', 'староста', 'великий князь'].indexOf(me.rank) < 0) return;
    const U = await loadUezd();
    const mine = () => { const ws = new Set(me.lands.filter((x) => x[0] === 'w').map((x) => x.slice(2)));
      if (me.rank === 'староста') me.lands.filter((x) => x[0] === 'u').forEach((x) => Object.entries(U.w).forEach(([k, n]) => { if (n.uezd === x.slice(2)) ws.add(k); }));
      return [...ws].filter((w) => U.w[w]).sort((a, b) => pick(U.w[a]).localeCompare(pick(U.w[b]))); };
    const W = mine(), GKr = me.rank === 'великий князь'; if (!W.length && !GKr) return;
    /* новая деревня — в свои волости; великий князь — в любую (решение автора 05.12.2026) */
    const WN = GKr ? Object.keys(U.w).sort((a, b) => pick(U.w[a]).localeCompare(pick(U.w[b]))) : W;
    const wLabel = (w) => `${pick(U.w[w])}${U.w[w].uezd && U.u && U.u[U.w[w].uezd] ? ', ' + pick(U.u[U.w[w].uezd]) : ''}`;
    const one = WN.length === 1;   /* одна волость — без поля «Волость» (и в отправке формы тоже: 05.12.2026 «one is not defined» — форма молча не отправлялась) */
    const wOf = (v) => (/·\s*([a-z0-9-]+)\s*$/.exec(v || '') || [])[1] || '';
    const V = await loadJSON('data/villages.json').catch(() => []);
    const NM = {}, REC = new Set(); V.forEach((v) => { NM['v:' + v.id] = pick(v.name); if ((v.revisions || []).length) REC.add('v:' + v.id); });
    /* убрать нельзя: у деревни есть дедич или записи на сайте (решение автора 01.12.2026) */
    const OWNED = new Set(Object.values((O && O.people) || {}).flatMap((p) => (p.lands || []).filter((x) => /^[vo]:/.test(x))));
    const noRm = (t) => (OWNED.has(t) ? S.noRmOwn : REC.has(t) ? S.noRmRec : '');
    const X = await ref(); X.forEach((x) => { if (!NM[x.key]) NM[x.key] = (LANG === 'be' ? x.be : x.ru) + (x.d ? ', ' + x.d : ''); });
    const fresh = () => (O && O.volosti) || { add: {}, del: {}, names: {} };
    const nameOf = (t) => NM[t] || fresh().names[t] || ((O && O.newp && O.newp[t.slice(2)]) || {}).ru || t.slice(2);
    const placesOf = (w) => Object.entries(U.mw).filter(([t, id]) => id === w && /^[vo]:/.test(t)).map(([t]) => t).sort((a, b) => nameOf(a).localeCompare(nameOf(b)));
    const isNew = (t) => !!(O && O.newp && O.newp[t.slice(2)] && !O.newp[t.slice(2)].osm);
    const card = (w) => {
      const P = placesOf(w), others = W.filter((x) => x !== w);
      return `<details class="vol-card" data-w="${esc(w)}"${W.length <= 3 ? ' open' : ''}><summary><b>${esc(pick(U.w[w]))}</b> <span class="mem-none">· ${P.length}</span></summary>
        ${P.length ? `<ul class="vol-list">${P.map((t) => `<li data-t="${esc(t)}"><a href="${targetHref(t)}" target="_blank" rel="noopener">${esc(nameOf(t))}</a>${isNew(t) ? ` <small class="mem-none">(${esc(S.newMark)})</small>` : ''}
          <span class="vol-act">${others.length ? `<select data-move aria-label="${esc(S.move)}"><option value="">${esc(S.move)}</option>${others.map((o) => `<option value="${esc(o)}">${esc(pick(U.w[o]))}</option>`).join('')}</select>` : ''}${noRm(t) ? `<span class="vol-lock tip" tabindex="0" data-tip="${esc(noRm(t))}" aria-label="${esc(noRm(t))}">🔒</span>` : `<button type="button" class="linkbtn" data-rm title="${esc(S.rm)}">×</button>`}</span></li>`).join('')}</ul>` : `<p class="mem-none">${esc(S.none)}</p>`}
        <form class="vol-add adm-find" data-add><input list="vol-dl-${esc(w)}" placeholder="${esc(S.addPh)}" autocomplete="off" required><datalist id="vol-dl-${esc(w)}"></datalist><button type="submit" class="btn-line">${esc(S.addBtn)}</button></form>
        <p class="mem-none vol-msg" role="status"></p></details>`;
    };
    const draw = () => {
      const nf = `<details class="vol-new vol-card" data-nf><summary>${esc(S.nf)}</summary><form class="vol-nf" data-new>
          <p class="mem-none">${esc(S.nfLead)}</p>
          ${one ? `<input type="hidden" name="w" value="${esc(WN[0])}">` : `<label>${esc(S.nfW)}<input name="w" list="vol-dw" placeholder="${esc(S.nfWPh)}" autocomplete="off" required><datalist id="vol-dw">${WN.map((w) => `<option value="${esc(wLabel(w))} · ${esc(w)}">`).join('')}</datalist></label>`}
          <label>${esc(S.nfName)}<input name="ru" required minlength="2" maxlength="120"></label>
          <label>${esc(S.nfBe)}<input name="be" required minlength="2" maxlength="120"></label>
          <label>${esc(S.nfXY)}<input name="xy" required placeholder="${esc(S.nfXYPh)}" autocomplete="off"></label>
          <label>${esc(S.nfWhy)}<textarea name="why" required minlength="15" maxlength="500" rows="2" placeholder="${esc(S.nfWhyPh)}"></textarea></label>
          <button type="submit" class="btn-line">${esc(S.nfBtn)}</button></form><p class="mem-none vol-msg" role="status"></p></details>`;
      mount.innerHTML = `<section class="acct-card vol"><h2>${esc(S.title)}</h2><p class="mem-none">${esc(S.lead)}</p>${nf}${W.map(card).join('')}</section>`;
    };
    draw();
    const after = (r) => { if (r && r.volosti) { O = Object.assign({}, O, { volosti: r.volosti, newp: r.newp || O.newp }); applyVolosti(U, r.volosti);
      Object.entries(r.volosti.del || {}).forEach(([t, w]) => { if (U.mw[t] === w) delete U.mw[t]; }); try { sessionStorage.removeItem('janka-owners6'); } catch (e) {} } };
    const fail = (box, r) => { box.querySelector('.vol-msg').textContent = (r && S.err[r.err]) || S.err.any; };
    mount.addEventListener('input', (e) => {
      const i = e.target; if (i.matches('[data-add] input')) suggest(i, i.nextElementSibling);
    });
    mount.addEventListener('click', async (e) => {
      const b = e.target.closest('[data-rm]'); if (!b) return;
      const li = b.closest('li'), box = b.closest('.vol-card'), t = li.dataset.t;
      if (!confirm(S.rmQ(nameOf(t)))) return;
      b.disabled = true;
      const r = await window.JankaApi('volostEdit', { w: box.dataset.w, place: t, op: 'remove', name: nameOf(t) }).catch(() => null);
      if (r && r.ok) { after(r); delete U.mw[t]; draw(); } else { b.disabled = false; fail(box, r); }
    });
    mount.addEventListener('change', async (e) => {
      const sel = e.target.closest('[data-move]'); if (!sel || !sel.value) return;
      const li = sel.closest('li'), box = sel.closest('.vol-card'), t = li.dataset.t;
      sel.disabled = true;
      const r = await window.JankaApi('volostEdit', { w: box.dataset.w, to: sel.value, place: t, op: 'move', name: nameOf(t) }).catch(() => null);
      if (r && r.ok) { after(r); U.mw[t] = sel.value; draw(); } else { sel.disabled = false; sel.value = ''; fail(box, r); }
    });
    mount.addEventListener('submit', async (e) => {
      e.preventDefault();
      const f = e.target, box = f.closest('.vol-card'), btn = f.querySelector('button[type=submit]');
      box.querySelector('.vol-msg').textContent = '';
      if (f.matches('[data-add]')) {
        const w = box.dataset.w, t = keyOf(f.querySelector('input').value); if (!t) { fail(box, { err: 'pick' }); return; }
        btn.disabled = true;
        const target = await siteTarget(t);   /* o: → постоянный адрес v: */
        const r = await window.JankaApi('volostEdit', { w, place: target, op: 'add', name: nameOf(t) }).catch(() => null);
        if (r && r.ok) { after(r); NM[target] = NM[target] || nameOf(t); U.mw[target] = w; draw(); } else { btn.disabled = false; fail(box, r); }
        return;
      }
      if (f.matches('[data-new]')) {
        const w = one ? WN[0] : wOf(f.w.value), ru = f.ru.value.trim(), be = f.be.value.trim(), why = f.why.value.trim(), pt = parseXY(f.xy.value);
        if (!w || WN.indexOf(w) < 0) { fail(box, { err: 'vol' }); return; }
        if (ru.length < 2) { fail(box, { err: 'data' }); return; }
        if (be.length < 2) { fail(box, { err: 'be' }); return; }
        if (!pt) { fail(box, { err: 'coords' }); return; }
        if (why.length < 15) { fail(box, { err: 'why' }); return; }
        btn.disabled = true;
        /* адрес — «название-волость» (правило 04.12.2026); английское название — белорусской латинкой */
        const r = await window.JankaApi('volostNew', { w, ru, be, en: latBe(be), slug: slugOf(be) + '-' + w, why, lat: pt.lat, lng: pt.lng }).catch(() => null);
        if (r && r.ok) { after(r); NM[r.target] = LANG === 'be' ? be : ru; U.mw[r.target] = w; draw(); const m = mount.querySelector('[data-nf]'); m.open = true; m.querySelector('.vol-msg').textContent = '✓ ' + (LANG === 'be' ? be : ru); }
        else { btn.disabled = false; fail(box, r); }
      }
    });
  });
})();
