/* Поиск по всем опубликованным приходам: poisk.html?q=...
   С 01.12.2026 — быстрый путь: один готовый указатель data/poisk/idx.json (собирает tools/poisk_build.py при выкладке,
   этой же страницей в режиме ?build=1). Без указателя — прежний путь: запасные копии всех приходов и мест по одной.
   Свежие данные из Google-таблиц подтягиваются в фоне только для тех приходов и мест, что попали в результаты. */
const POISK_VER = ((document.currentScript && document.currentScript.src) || '').replace(/^.*[?&]v=([\w-]+).*$/, '$1');
(async function () {
  renderHeader('search');
  renderFooter();
  const $ = (s) => document.getElementById(s);
  $('title').textContent = t('searchTitle');
  $('hint').textContent = t('searchHint');
  const L3 = (ru, be, en) => (LANG === 'en' ? en : LANG === 'be' ? be : ru);
  $('q').placeholder = L3('Фамилия или имя — можно с ошибкой', 'Прозвішча або імя — можна з памылкай', 'Surname or first name — typos are fine'); $('q-label').textContent = $('q').placeholder;
  $('pl').placeholder = L3('Деревня или приход', 'Вёска або парафія', 'Village or parish'); $('pl-label').textContent = $('pl').placeholder;
  const params = new URLSearchParams(location.search);
  $('q').value = params.get('q') || '';
  $('pl').value = params.get('pl') || '';
  $('count').textContent = t('loading');

  /* Сначала — запасные копии с сайта (быстро, параллельно), сразу ищем по ним.
     Потом в фоне подтягиваем свежие листы из Google-таблиц и тихо обновляем результаты. */
  const parts = {};
  const flat = () => Object.values(parts).flat();
  let all = [];
  const pool = async (items, n, fn) => { let i = 0; await Promise.all(Array.from({ length: Math.min(n, items.length) }, async () => { while (i < items.length) { const it = items[i++]; try { await fn(it); } catch (e) { /* пропускаем */ } } })); };
  const pw = (p) => words([p.name.ru, p.name.be, p.name.en, p.alt].join(' '));
  const recRows = (p, tp, rows) => { const pp = pw(p); return rows.map((r) => { const s = shapeRow(tp, r); s.tp = tp; s.pid = p.id; s.pname = pick(p.name); s.words = words([s.a, s.b, s.e].join(' ')); s.lw = words(s.c || '').concat(pp); return s; }); };
  const listRows = (p, L, rows) => { const pp = pw(p); return rows.map((r) => { const x = shapeListRow(r); return { tp: 'list', pid: p.id, pname: pick(p.name), date: L.year, ok: x.ok, a: x.raw, b: x.pl, c: x.place, e: '', s: x.s, words: words([x.raw, x.pl, x.fam].join(' ')), lw: words(x.place).concat(pp) }; }); };
  const revRows = (vv, rows) => { const vw = pw(vv); return rows.map((r) => { const ks = Object.keys(r); const sheetCol = ks[ks.length - 1] === 'Проверено' ? ks[ks.length - 2] : ks[ks.length - 1];
    const nm = [r['Имя'], r['Отчество']].filter(Boolean).join(' ');
    return { tp: 'rev', href: `derevnja.html?v=${encodeURIComponent(vv.id)}`, pname: pick(vv.name), date: r['Ревизия'], ok: isChecked(r), a: [nm, r['Фамилия (как в сказке)']].filter(Boolean).join(' '), b: [r['Родство'], r['Лет ныне'] && r['Лет ныне'] + ' л.'].filter(Boolean).join(', '), c: r['Населённый пункт'], s: r[sheetCol] || '',
      words: words([r['Фамилия (как в сказке)'], r['Фамилия (норм.)'], nm, r['Польск.']].join(' ')), lw: words(r['Населённый пункт'] || '').concat(vw) }; }); };

  const invRows = (vv, d, rows) => { const vw = pw(vv); return rows.map((r) => { const nm = [r['Имя (польск.)'], r['Фамилия (в записи)']].filter(Boolean).join(' ');
    return { tp: 'inv', href: `derevnja.html?v=${encodeURIComponent(vv.id)}`, pname: pick(vv.name), date: d.year, ok: isChecked(r), a: r['Как написано'], b: [nm, r['Отношение к главе'], r['Возраст'] && r['Возраст'] + ' л.'].filter(Boolean).join(', '), c: '', s: r['Лист'] ? 'л. ' + r['Лист'] : '',
      words: words([r['Как написано'], nm, r['Фамилия двора (рус.)']].join(' ')), lw: words(r['Населённый пункт'] || '').concat(vw) }; }); };
  const [places, vills] = await Promise.all([loadJSON('data/places.json'), loadJSON('data/villages.json').catch(() => [])]);
  /* пришли с главной с названием прихода или деревни — переносим его в поле места */
  if ($('q').value.trim() && !$('pl').value.trim()) {
    const qw = words($('q').value);
    const names = places.concat(vills).map((x) => words([x.name.ru, x.name.be, x.name.en, x.alt].join(' ')));
    if (qw.length && names.some((nw) => qw.every((w) => nw.includes(w)))) { $('pl').value = $('q').value; $('q').value = ''; }
  }
  /* задания: { key, local: () => rows, sheet: () => rows, make: rows => items } — грузим только описания (JSON приходов, указатели), без самих записей */
  let jobsP = null;
  const buildJobs = () => jobsP || (jobsP = (async () => {
    const jobs = []; /* { key, local: () => rows, sheet: () => rows, make: rows => items } */
    await pool(places.filter((x) => x.page), 8, async (p) => {
      const data = await loadJSON(`data/parishes/${encodeURIComponent(p.id)}.json`);
      if (data.records) TYPES.forEach((tp) => jobs.push({ key: `${p.id}:${tp}`, local: () => loadCSV(data.records[tp]), sheet: data.sheet && (() => loadSheet(data.sheet, SHEET_TABS[tp], 'ID')), make: (rows) => recRows(p, tp, rows) }));
      (data.lists || []).forEach((L) => jobs.push({ key: `${p.id}:list:${L.year}`, local: () => loadCSV(L.csv), sheet: data.sheet && !L.local && (() => loadSheet(data.sheet, L.sheet, 'ID')), make: (rows) => listRows(p, L, rows) }));
    });
    /* документы мест: указатель data/poisk-docs.json (собирает tools/poisk_index.py) — один файл вместо JSON каждого места */
    const vById = Object.fromEntries(vills.map((x) => [x.id, x]));
    const pdocs = await loadJSON('data/poisk-docs.json').catch(() => []);
    pdocs.forEach((e) => jobs.push({ key: `v:${e.k}`, local: () => loadCSV(e.k), sheet: e.sheet && !e.local && !e.sheetByYear && (() => loadSheet(e.sheet, 'Жители', 'ID')),
      make: (rows) => e.vs.flatMap((x) => { const vv = vById[x.v]; if (!vv) return []; const rr = rows.filter((r) => x.filter.vals.includes(r[x.filter.col] || '') && (!x.filter.year || r['Год'] === x.filter.year)); return x.type === 'inventory' ? invRows(vv, x, rr) : revRows(vv, rr); }) }));
    /* публикации Е. К. Анищенко: один файл на все вошедшие места */
    jobs.push({ key: 'ani', local: () => loadCSV('data/docs/ani/poisk.csv'), make: (rows) => rows.filter((r) => vById[r['Место (id)']]).map((r) => { const vv = vById[r['Место (id)']];
      return { tp: 'inv', href: `derevnja.html?v=${encodeURIComponent(vv.id)}`, pname: pick(vv.name), date: r['Год'], ok: isChecked(r), a: [r['Фамилия'], r['Имя']].filter(Boolean).join(' '), b: r['Семья и прочее'], c: r['Населённый пункт'], s: r['Лист'] || '',
        words: words([r['Как у автора'], r['Фамилия'], r['Имя']].join(' ')), lw: words(r['Населённый пункт'] || '').concat(pw(vv)) }; }) });
    /* дела о переходе в православие / католичество: ссылка — на место или на храм */
    const pById = Object.fromEntries(places.map((x) => [x.id, x]));
    const perIdx = await loadJSON('data/docs/per/index.json').catch(() => []);
    perIdx.forEach((x) => jobs.push({ key: `per:${x.key}`, local: () => loadCSV(x.csv), make: (rows) => rows.map((r) => {
      const vv = vById[(r['Место (id)'] || '').split(' ')[0]], pp = pById[(r['Приход в (id)'] || r['Приход из (id)']).split(' ')[0]];
      const nm = [r['Имя'], r['Отчество'], r['Фамилия (как записано)']].filter(Boolean).join(' ');
      return { tp: 'conv', href: vv ? `derevnja.html?v=${encodeURIComponent(vv.id)}` : pp ? `prihod.html?p=${encodeURIComponent(pp.id)}` : '', pname: vv ? pick(vv.name) : pp ? pick(pp.name) : x.shifr,
        date: r['Дата'] || x.years, ok: false, a: nm, b: [r['Отношение'] !== '—' && r['Отношение'], [r['Из (прежний приход)'], r['В (новый приход)']].filter(Boolean).join(' → ')].filter(Boolean).join(', '), c: r['Населённый пункт'], s: r['Лист'] ? 'л. ' + r['Лист'] : '',
        words: words([nm, r['Фамилия (норм.)']].join(' ')), lw: words([r['Населённый пункт'], r['Из (прежний приход)'], r['В (новый приход)']].join(' ')).concat(vv ? pw(vv) : []).concat(pp ? pw(pp) : []) }; }) }));

    return jobs;
  })());
  const PLN = {}; places.forEach((x) => { PLN['p:' + x.id] = x; }); vills.forEach((x) => { PLN['v:' + x.id] = x; });
  const PWC = {}; const placeW = (ref) => PWC[ref] || (PWC[ref] = PLN[ref] ? pw(PLN[ref]) : []);
  const fromIdx = (X) => {
    const out = {};
    X.R.forEach((r) => {
      const k = X.K[r[0]], ref = X.P[r[2]] || '', o = PLN[ref];
      const row = { tp: r[1], date: r[3], ok: !!r[4], a: r[5], b: r[6], c: r[7], s: r[8], words: r[9] ? r[9].split(' ') : [], lw: (r[10] ? r[10].split(' ') : []).concat(placeW(ref)) };
      if (ref.startsWith('p:')) { row.pid = ref.slice(2); if (r[1] === 'conv') row.href = `prihod.html?p=${encodeURIComponent(row.pid)}`; }
      else if (ref.startsWith('v:')) row.href = `derevnja.html?v=${encodeURIComponent(ref.slice(2))}`;
      else row.href = '';
      row.pname = o ? pick(o.name) : ref.startsWith('x:') ? ref.slice(2) : '';
      (out[k] = out[k] || []).push(row);
    });
    return out;
  };
  let idxOk = false;
  if (!params.get('build')) {
    try {
      const r = await fetch(`data/poisk/idx.json${POISK_VER ? '?v=' + POISK_VER : ''}`);
      if (r.ok) { const X = await r.json(); Object.assign(parts, fromIdx(X)); idxOk = true; }
    } catch (e) { /* прежний путь */ }
  }
  if (!idxOk) {
    const jobs = await buildJobs();
    let done = 0;
    await pool(jobs, 10, async (j) => { parts[j.key] = j.make(await j.local()); done++; if (done % 10 === 0) $('count').textContent = `${t('loading')} ${Math.round(done / jobs.length * 100)}%`; });
  }
  Object.entries(parts).forEach(([k, rows]) => rows.forEach((r) => { r.k = k; }));   /* ключ задания у строки — для фонового обновления */
  all = flat();
  /* режим сборки указателя (tools/poisk_build.py): всё — в компактный JSON, window.__POISK_IDX */
  if (params.get('build')) {
    const P = [], pi = {}, K = Object.keys(parts), ki = Object.fromEntries(K.map((k, i) => [k, i]));
    const ref = (r) => { const m = /derevnja\.html\?v=([^&]+)/.exec(r.href || ''), m2 = /prihod\.html\?p=([^&]+)/.exec(r.href || '');
      const x = r.pid && !r.href ? 'p:' + r.pid : m ? 'v:' + decodeURIComponent(m[1]) : m2 ? 'p:' + decodeURIComponent(m2[1]) : 'x:' + (r.pname || '');
      if (!(x in pi)) { pi[x] = P.length; P.push(x); } return pi[x]; };
    const pwOf = {}; const PWs = (x) => pwOf[x] || (pwOf[x] = new Set(PLN[x] ? pw(PLN[x]) : []));   /* слова названия места — на сайте добавляются по ссылке, в указатель не пишем */
    const R = all.map((r) => { const x = ref(r), ps = PWs(P[x]); return [ki[r.k], r.tp, x, r.date || '', r.ok ? 1 : 0, r.a || '', r.b || '', r.c || '', r.s || '', (r.words || []).join(' '), [...new Set(r.lw || [])].filter((w) => !ps.has(w)).join(' ')]; });
    window.__POISK_IDX = JSON.stringify({ v: 1, built: new Date().toISOString(), K, P, R });
    $('count').textContent = 'build ok ' + R.length;
    return;
  }
  /* фон: свежие данные из Google-таблиц — только для приходов и мест, попавших в результаты (раньше — все ~200 таблиц) */
  const freshDone = new Set();
  let freshT;
  const freshen = (hits) => {
    clearTimeout(freshT);
    freshT = setTimeout(async () => {
      const keys = [...new Set(hits.slice(0, 2000).map((r) => r.k))].filter((k) => k && !freshDone.has(k)).slice(0, 12);
      if (!keys.length) return;
      keys.forEach((k) => freshDone.add(k));
      const jobs = (await buildJobs()).filter((j) => keys.includes(j.key) && j.sheet);
      let changed = 0;
      await pool(jobs, 4, async (j) => { const rows = await j.sheet(); if (rows.length) { const it = j.make(rows); it.forEach((r) => { r.k = j.key; }); parts[j.key] = it; changed++; } });
      if (changed) { all = flat(); run(true); }
    }, 1200);
  };
  let limit = 100;
  function run(fromFresh) {
    const q = $('q').value.trim(), pl = $('pl').value.trim();
    const qs = new URLSearchParams(); if (q) qs.set('q', q); if (pl) qs.set('pl', pl);
    history.replaceState(null, '', qs.toString() ? '?' + qs : location.pathname);
    if (!q && !pl) { $('thead').innerHTML = ''; $('tbody').innerHTML = ''; $('more').innerHTML = ''; $('count').textContent = ''; return; }
    const match = q ? makeMatcher(q) : null, mpl = pl ? makeMatcher(pl) : null;
    const hits = all.filter((r) => (!mpl || mpl(r.lw)) && (!match || match(r.words)));
    if (!fromFresh) freshen(hits);
    $('thead').innerHTML = `<tr><th>${esc(t('parish'))}</th><th>${esc(t('type'))}</th><th>${esc(t('date'))}</th><th>${esc(t('person'))}</th><th></th><th></th></tr>`;
    const guest = isGuest() && hits.length > GUEST_N, lim = guest ? GUEST_N : limit;
    $('tbody').innerHTML = hits.slice(0, lim).map((r) => `<tr><td>${r.href === '' ? esc(r.pname) : `<a href="${r.href || `prihod.html?p=${encodeURIComponent(r.pid)}`}">${esc(r.pname)}</a>`}</td><td>${esc(r.tp === 'conv' ? (LANG === 'en' ? 'conversion' : LANG === 'be' ? 'пераход' : 'переход') : r.tp === 'list' ? t('listW') : r.tp === 'rev' ? (LANG === 'en' ? 'revision' : LANG === 'be' ? 'рэвізія' : 'ревизия') : r.tp === 'inv' ? (LANG === 'en' ? 'inventory' : LANG === 'be' ? 'інвентар' : 'инвентарь') : t(TYPE_KEY[r.tp]))}</td><td class="nowrap">${esc(fmtDate(r.date))}${r.ok ? ` <span class="ok" title="${esc(t('checked'))}">✓</span>` : ''}</td><td>${esc(r.a)}</td><td>${esc([r.b, r.c].filter(Boolean).join(' · '))}</td><td class="nowrap" style="font-size:12px;color:var(--muted)">${leafHtml(r.s)}</td></tr>`).join('') || `<tr><td colspan="6" class="empty">${esc(t('notFound'))}</td></tr>`;
    $('more').innerHTML = guest ? guestNote(hits.length) : hits.length > limit ? `<button type="button">${esc(t('showMore'))}</button>` : '';
    const mb = $('more').querySelector('button'); if (mb) mb.addEventListener('click', () => { limit += 200; run(); });
    $('count').textContent = t('shown').replace('%', Math.min(lim, hits.length).toLocaleString('ru-RU')).replace('#', hits.length.toLocaleString('ru-RU'));
  }
  let timer;
  ['q', 'pl'].forEach((id) => $(id).addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(() => { limit = 100; run(); }, 250); }));
  $('form').addEventListener('submit', (e) => { e.preventDefault(); limit = 100; run(); });
  document.addEventListener('janka-user', () => run());
  run();
})();
