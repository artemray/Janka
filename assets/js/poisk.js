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
  const recRows = (p, tp, rows) => { const pp = pw(p); return rows.map((r) => { const s = shapeRow(tp, r); s.tp = tp; s.pid = p.id; s.pname = pick(p.name); s.words = words([s.a, s.b].join(' ')); s.w2 = tp === 'pogrebenija' ? [] : words(s.e || ''); s.lw = words(s.c || '').concat(pp); if (tp === 'pogrebenija') s.e = ''; return s; }); };   /* w2 — восприемники и свидетели: в выдаче ниже главных лиц (решение автора 01.12.2026) */
  const listRows = (p, L, rows) => { const pp = pw(p); return rows.map((r) => { const x = shapeListRow(r); return { tp: 'list', pid: p.id, pname: pick(p.name), date: L.year, ok: x.ok, a: x.raw, b: x.pl, c: x.place, e: '', s: x.s, words: words([x.raw, x.pl, x.fam].join(' ')), lw: words(x.place).concat(pp) }; }); };
  const revRows = (vv, rows) => { const vw = pw(vv); return rows.map((r) => { const ks = Object.keys(r); const sheetCol = ks[ks.length - 1] === 'Проверено' ? ks[ks.length - 2] : ks[ks.length - 1];
    const nm = [r['Имя'], r['Отчество']].filter(Boolean).join(' ');
    return { tp: 'rev', href: `derevnja.html?v=${encodeURIComponent(vv.id)}`, pname: pick(vv.name), date: r['Ревизия'], ok: isChecked(r), a: [nm, r['Фамилия (как в сказке)']].filter(Boolean).join(' '), b: [r['Родство'], r['Лет ныне'] && r['Лет ныне'] + ' л.'].filter(Boolean).join(', '), c: r['Населённый пункт'], s: r[sheetCol] || '',
      words: words([r['Фамилия (как в сказке)'], r['Фамилия (норм.)'], nm, r['Польск.']].join(' ')), lw: words(r['Населённый пункт'] || '').concat(vw) }; }); };

  const invRows = (vv, d, rows) => { const vw = pw(vv); return rows.map((r) => { const nm = [r['Имя (польск.)'], r['Фамилия (в записи)']].filter(Boolean).join(' ');
    return { tp: 'inv', href: `derevnja.html?v=${encodeURIComponent(vv.id)}`, pname: pick(vv.name), date: d.year, ok: isChecked(r), a: r['Как написано'], b: [nm, r['Отношение к главе'], r['Возраст'] && r['Возраст'] + ' л.'].filter(Boolean).join(', '), c: '', s: r['Лист'] ? 'л. ' + r['Лист'] : '',
      words: words([r['Как написано'], nm, r['Фамилия двора (рус.)']].join(' ')), lw: words(r['Населённый пункт'] || '').concat(vw) }; }); };
  const [places, vills] = await Promise.all([loadJSON('data/places.json'), loadJSON('data/villages.json').catch(() => [])]);
  const JEW = new Set(places.filter((p) => p.rite === 'jewish').map((p) => p.id));   /* у еврейских общин — «рождения» (04.12.2026) */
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
      if (data.records) ptypes(data).forEach((tp) => jobs.push({ key: `${p.id}:${tp}`, local: () => loadCSV(data.records[tp]), sheet: data.sheet && (() => loadSheet(data.sheet, SHEET_TABS[tp], 'ID')), make: (rows) => recRows(p, tp, rows) }));
      /* истории храма (04.12.2026): названные в них люди и деревни — data.historyPeople; ссылка — на раздел «История» */
      if ((data.historyPeople || []).length) jobs.push({ key: `${p.id}:hist`, local: async () => data.historyPeople, make: (rows) => rows.map((r) => ({ tp: 'hist', pid: p.id, pname: pick(p.name),
        date: r.date || '', ok: false, a: r.name, b: pick(r.role) || '', c: r.place || '', s: r.leaf || '', words: words([r.name, r.alt].join(' ')), lw: words([r.place, r.placeAlt].join(' ')) })) });
      (data.lists || []).forEach((L) => jobs.push({ key: `${p.id}:list:${L.year}`, local: () => loadCSV(L.csv), sheet: data.sheet && !L.local && (() => loadSheet(data.sheet, L.sheet, 'ID')), make: (rows) => listRows(p, L, rows) }));
    });
    /* документы мест: указатель data/poisk-docs.json (собирает tools/poisk_index.py) — один файл вместо JSON каждого места */
    const vById = Object.fromEntries(vills.map((x) => [x.id, x]));
    const pdocs = await loadJSON('data/poisk-docs.json').catch(() => []);
    pdocs.forEach((e) => jobs.push({ key: `v:${e.k}`, local: () => loadCSV(e.k), sheet: e.sheet && !e.local && !e.sheetByYear && (() => loadSheet(e.sheet, e.tab || 'Жители', 'ID')),
      make: (rows) => e.vs.flatMap((x) => { const vv = vById[x.v]; if (!vv) return []; const rr = rows.filter((r) => x.filter.vals.includes(r[x.filter.col] || '') && (!x.filter.year || r['Год'] === x.filter.year)); return x.type === 'inventory' ? invRows(vv, x, rr) : revRows(vv, rr); }) }));
    /* публикации Е. К. Анищенко: один файл на все вошедшие места */
    /* с 02.12.2026 — все записи: без точного места строка ведёт на страницу документа (dokument.html), место — «как в документе» */
    jobs.push({ key: 'ani', local: () => loadCSV('data/docs/ani/poisk.csv'), make: (rows) => rows.map((r) => { const vv = vById[r['Место (id)']];
      const base = { tp: 'inv', date: r['Год'], ok: isChecked(r), a: [r['Фамилия'], r['Имя']].filter(Boolean).join(' '), b: r['Семья и прочее'], c: r['Населённый пункт'], s: r['Лист'] || '',
        words: words([r['Как у автора'], r['Фамилия'], r['Имя']].join(' ')) };
      if (vv) return { ...base, href: `derevnja.html?v=${encodeURIComponent(vv.id)}`, pname: pick(vv.name), lw: words(r['Населённый пункт'] || '').concat(pw(vv)) };
      return { ...base, href: `dokument.html?d=${encodeURIComponent('ani-' + r['Документ'])}`, pname: r['Населённый пункт'] || r['Публикация'] || r['Документ'], lw: words([r['Населённый пункт'], r['Публикация']].join(' ')) }; }) });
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
      const row = { tp: r[1], date: r[3], ok: !!r[4], a: r[5], b: r[6], c: r[7], s: r[8], words: r[9] ? r[9].split(' ') : [], lw: (r[10] ? r[10].split(' ') : []).concat(placeW(ref)), e: r[11] || '', w2: r[12] ? r[12].split(' ') : [], id: r[13] || '' };
      if (ref.startsWith('p:')) { row.pid = ref.slice(2); if (r[1] === 'conv') row.href = `prihod.html?p=${encodeURIComponent(row.pid)}`; }
      else if (ref.startsWith('v:')) row.href = `derevnja.html?v=${encodeURIComponent(ref.slice(2))}`;
      else if (ref.startsWith('d:')) row.href = `dokument.html?d=${encodeURIComponent(ref.slice(2, ref.indexOf('|')))}`;   /* страница документа (Анищенко без точного места) */
      else row.href = '';
      row.pname = o ? pick(o.name) : ref.startsWith('x:') ? ref.slice(2) : ref.startsWith('d:') ? ref.slice(ref.indexOf('|') + 1) : '';
      (out[k] = out[k] || []).push(row);
    });
    return out;
  };
  /* поиск на своём сервере (03.12.2026): браузер не качает указатель (62 МБ) — ищет сервер той же логикой;
     сервер не ответил за 4 с — прежний путь (указатель в браузере) */
  let SRV = null;
  if (!params.get('build') && typeof apiOn === 'function' && apiOn()) {
    const ctl = new AbortController(); const tm = setTimeout(() => ctl.abort(), JANKA_LOCAL ? 4000 : 12000);
    try { const r = await fetch(`${JANKA_API}/api/poisk/geo`, { signal: ctl.signal, cache: 'no-store' }); if (r.ok) SRV = await r.json(); } catch (e) { SRV = null; } finally { clearTimeout(tm); }
  }
  let idxOk = !!SRV;
  if (!params.get('build') && !SRV && !JANKA_LOCAL) { serverDown(); $('count').textContent = ''; return; }   /* поиск — только сервером (05.12.2026) */
  if (!params.get('build') && !SRV) {
    try {
      const r = await fetch(`data/poisk/idx.json${POISK_VER ? '?v=' + POISK_VER : ''}`);
      if (r.ok) { const X = await r.json(); Object.assign(parts, fromIdx(X)); idxOk = true; }
    } catch (e) { /* прежний путь */ }
  }
  if (!idxOk && !SRV) {
    const jobs = await buildJobs();
    let done = 0;
    const fromDb = params.get('src') === 'db';   /* сборка указателя на сервере (03.12.2026): листы — из базы (loadSheet → API), иначе запасная копия */
    await pool(jobs, 10, async (j) => { parts[j.key] = j.make(await (fromDb && j.sheet ? j.sheet().catch(() => j.local()) : j.local())); done++; if (done % 10 === 0) $('count').textContent = `${t('loading')} ${Math.round(done / jobs.length * 100)}%`; });
  }
  Object.entries(parts).forEach(([k, rows]) => rows.forEach((r) => { r.k = k; }));   /* ключ задания у строки — для фонового обновления */
  all = flat();
  /* режим сборки указателя (tools/poisk_build.py): всё — в компактный JSON, window.__POISK_IDX */
  if (params.get('build')) {
    const P = [], pi = {}, K = Object.keys(parts), ki = Object.fromEntries(K.map((k, i) => [k, i]));
    const ref = (r) => { const m = /derevnja\.html\?v=([^&]+)/.exec(r.href || ''), m2 = /prihod\.html\?p=([^&]+)/.exec(r.href || '');
      const m3 = /dokument\.html\?d=([^&]+)/.exec(r.href || '');
      const x = r.pid && !r.href ? 'p:' + r.pid : m ? 'v:' + decodeURIComponent(m[1]) : m2 ? 'p:' + decodeURIComponent(m2[1]) : m3 ? 'd:' + decodeURIComponent(m3[1]) + '|' + (r.pname || '') : 'x:' + (r.pname || '');
      if (!(x in pi)) { pi[x] = P.length; P.push(x); } return pi[x]; };
    const pwOf = {}; const PWs = (x) => pwOf[x] || (pwOf[x] = new Set(PLN[x] ? pw(PLN[x]) : []));   /* слова названия места — на сайте добавляются по ссылке, в указатель не пишем */
    const R = all.map((r) => { const x = ref(r), ps = PWs(P[x]); return [ki[r.k], r.tp, x, r.date || '', r.ok ? 1 : 0, r.a || '', r.b || '', r.c || '', r.s || '', (r.words || []).join(' '), [...new Set(r.lw || [])].filter((w) => !ps.has(w)).join(' '), r.e || '', (r.w2 || []).join(' '), r.id || '']; });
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
      if (changed) { all = flat(); run('fresh'); }
    }, 1200);
  };
  /* точность (решение автора 01.12.2026): сначала точные совпадения, ниже — «начинается так же», ниже — похожие (с опечаткой);
     выбор «точно / + начало / + похожие» запоминается; результаты — таблицей по страницам */
  const SN = { exact: L3('Точно', 'Дакладна', 'Exact'), pre: L3('+ начало слова', '+ пачатак слова', '+ word start'), all: L3('+ похожие', '+ падобныя', '+ similar'),
    lab: L3('Совпадения:', 'Супадзенні:', 'Matches:'),
    g: [L3('Точные совпадения', 'Дакладныя супадзенні', 'Exact matches'), L3('Дальше — восприемники и свидетели', 'Далей — хросныя і сведкі', 'From here: godparents and witnesses'), L3('Дальше — менее точные: начинаются так же', 'Далей — менш дакладныя: пачынаюцца гэтак жа', 'Less exact from here: starting the same way'), L3('Дальше — похожие написания (возможна опечатка)', 'Далей — падобныя напісанні (магчымая памылка)', 'From here: similar spellings (possible typos)')] };
  let sens = 'all'; try { sens = localStorage.getItem('janka-sens') || 'all'; } catch (e) {}
  const sbar = document.createElement('div'); sbar.className = 'sbar'; $('count').before(sbar);   /* одна строка на всю ширину: губерния и уезд слева, точность справа */
  const sensEl = document.createElement('div'); sensEl.className = 'sens'; sbar.appendChild(sensEl);
  const drawSens = () => { sensEl.innerHTML = `<span>${esc(SN.lab)}</span>` + ['exact', 'pre', 'all'].map((k) => `<button type="button" data-s="${k}" aria-pressed="${sens === k}">${esc(SN[k])}</button>`).join(''); };
  drawSens();
  sensEl.addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; sens = b.dataset.s; try { localStorage.setItem('janka-sens', sens); } catch (er) {} drawSens(); page = 0; run(true); });
  /* губерния / уезд / волость (решение автора 01.12.2026): по месту строки (храм p: или место v:) — data/uezd-map.json; волости пока назначены не всем местам */
  const U = await loadUezd();
  const pkOf = (r) => r.pk || (r.pk = r.pid ? 'p:' + r.pid : (/derevnja\.html\?v=([^&]+)/.exec(r.href || '') || [])[1] ? 'v:' + decodeURIComponent(/derevnja\.html\?v=([^&]+)/.exec(r.href)[1]) : (/prihod\.html\?p=([^&]+)/.exec(r.href || '') || [])[1] ? 'p:' + decodeURIComponent(/prihod\.html\?p=([^&]+)/.exec(r.href)[1]) : '');
  const uzOf = (r) => U.m[pkOf(r)] || '', wOf = (r) => (U.mw || {})[pkOf(r)] || '';
  const gubOf = (uz) => (U.u[uz] && U.u[uz].gub ? U.u[uz].gub.ru : '');
  const GN = {}; Object.values(U.u).forEach((x) => { if (x.gub) GN[x.gub.ru] = x.gub; });
  const geoCnt = { g: {}, u: {}, w: {} };
  if (SRV) { geoCnt.g = SRV.g || {}; geoCnt.u = SRV.u || {}; }
  else all.forEach((r) => { const uz = uzOf(r); if (!uz) return; const g = gubOf(uz); geoCnt.u[uz] = (geoCnt.u[uz] || 0) + 1; if (g) geoCnt.g[g] = (geoCnt.g[g] || 0) + 1; const w = wOf(r); if (w) geoCnt.w[w] = (geoCnt.w[w] || 0) + 1; });
  const geo = { g: params.get('g') || '', u: params.get('u') || '', w: '' };
  const geoEl = document.createElement('div'); geoEl.className = 'geo'; sensEl.before(geoEl);
  const GL = { g: L3('Губерния', 'Губерня', 'Governorate'), u: L3('Уезд', 'Павет', 'District'), w: L3('Волость', 'Воласць', 'Volost'), any: L3('все', 'усе', 'all') };
  const drawGeo = () => {
    const sel = (k, opts) => `<label><span>${esc(GL[k])}</span><select data-k="${k}"${opts.length ? '' : ' disabled'}><option value="">${esc(GL.any)}</option>${opts.map(([v, n, c]) => `<option value="${esc(v)}"${geo[k] === v ? ' selected' : ''}>${esc(n)} (${c.toLocaleString('ru-RU')})</option>`).join('')}</select></label>`;
    const by = (a, b) => a[1].localeCompare(b[1], LANG);
    const gs = Object.keys(geoCnt.g).map((g) => [g, pick(GN[g] || { ru: g }), geoCnt.g[g]]).sort(by);
    const us = Object.keys(geoCnt.u).filter((u) => !geo.g || gubOf(u) === geo.g).map((u) => [u, pick(U.u[u]), geoCnt.u[u]]).sort(by);
    const ws = Object.keys(geoCnt.w).filter((w) => { const x = U.w[w]; return x && (!geo.u || x.uezd === geo.u) && (!geo.g || gubOf(x.uezd) === geo.g); }).map((w) => [w, pick(U.w[w]), geoCnt.w[w]]).sort(by);
    /* волости пока назначены единицам мест — список закрыт (решение автора 01.12.2026), откроется с базой состава волостей */
    geoEl.innerHTML = sel('g', gs) + sel('u', us) + `<label class="off" title="${esc(L3('Волости появятся, когда к ним будут привязаны деревни', 'Воласці з’явяцца, калі да іх будуць прывязаны вёскі', 'Volosts will be available once villages are assigned to them'))}"><span>${esc(GL.w)}</span><select disabled><option>${esc(L3('недоступна', 'недаступна', 'not available'))}</option></select></label>`;
  };
  drawGeo();
  geoEl.addEventListener('change', (e) => {
    const k = e.target.dataset.k; if (!k) return; geo[k] = e.target.value;
    if (k === 'g') { if (geo.u && gubOf(geo.u) !== geo.g && geo.g) geo.u = ''; if (geo.w && geo.u === '' && geo.g && gubOf((U.w[geo.w] || {}).uezd) !== geo.g) geo.w = ''; }
    if (k === 'u') { if (geo.w && geo.u && (U.w[geo.w] || {}).uezd !== geo.u) geo.w = ''; if (geo.u) geo.g = gubOf(geo.u); }
    if (k === 'w' && geo.w) { geo.u = (U.w[geo.w] || {}).uezd || geo.u; geo.g = gubOf(geo.u); }
    drawGeo(); lastQ = null; run();
  });
  const levelOf = (qt, ws) => {   /* 0 — все слова запроса есть целиком, 1 — какое-то только началом слова, 2 — какое-то похоже (опечатка, внутри слова) */
    let worst = 0;
    for (const q of qt) {
      let best = 3;
      for (const w of ws) { const l = w === q ? 0 : w.startsWith(q) ? 1 : (w.includes(q) || (q.length > 3 && lev(w, q) <= (q.length > 6 ? 2 : 1))) ? 2 : 3; if (l < best) best = l; if (!best) break; }
      if (best > worst) worst = best; if (worst === 3) return 3;
    }
    return worst;
  };
  let page = 0, per = 50; try { per = +localStorage.getItem('janka-per') || 50; } catch (e) {}
  if (![25, 50, 100, 200].includes(per)) per = 50;
  const TYPEW = (r) => (r.tp === 'hist' ? (LANG === 'en' ? 'story' : LANG === 'be' ? 'гісторыя' : 'история') : r.tp === 'conv' ? (LANG === 'en' ? 'conversion' : LANG === 'be' ? 'пераход' : 'переход') : r.tp === 'list' ? t('listW') : r.tp === 'rev' ? (LANG === 'en' ? 'revision' : LANG === 'be' ? 'рэвізія' : 'ревизия') : r.tp === 'inv' ? (LANG === 'en' ? 'inventory' : LANG === 'be' ? 'інвентар' : 'инвентарь') : t(r.tp === 'kreshchenija' && JEW.has(r.pid) ? 'bJ' : TYPE_KEY[r.tp]));
  /* подсветка совпавших слов (решение автора 01.12.2026): только начертание, без цветных плашек */
  let HQ = [];
  const hitWord = (tok) => { const n = norm(tok).replace(/[^a-z0-9]+/g, ''); return n.length > 1 && HQ.some((q) => n === q || n.startsWith(q) || n.includes(q) || (q.length > 3 && lev(n, q) <= (q.length > 6 ? 2 : 1))); };
  const hl = (txt) => { const str = String(txt || ''); if (!HQ.length) return esc(str); let out = '', last = 0;
    str.replace(/[\p{L}\p{N}]+/gu, (m, i) => { out += esc(str.slice(last, i)) + (hitWord(m) ? `<b class="hit">${esc(m)}</b>` : esc(m)); last = i + m.length; return m; });
    return out + esc(str.slice(last)); };
  const rowHtml = (r) => `<tr><td>${r.href === '' ? esc(r.pname) : `<a href="${r.href || `prihod.html?p=${encodeURIComponent(r.pid)}${r.id && TYPES.includes(r.tp) ? `&rec=${encodeURIComponent(r.id)}` : ''}${r.tp === 'hist' ? '#hist-sec' : '#records-sec'}`}">${esc(r.pname)}</a>`}</td><td>${esc(TYPEW(r))}</td><td class="nowrap">${esc(fmtDate(r.date))}${r.ok ? ` <span class="ok" title="${esc(t('checked'))}">✓</span>` : ''}</td><td>${hl(r.a)}</td><td>${hl([r.b, r.c].filter(Boolean).join(' · '))}${r.e ? `<br><small class="muted">${esc(r.tp === 'braki' ? L3('свид.', 'сведкі', 'witn.') : r.tp === 'obyski' ? L3('поруч.', 'паруч.', 'sureties') : L3('восп.', 'хросн.', 'godp.'))} ${hl(r.e)}</small>` : ''}</td><td class="nowrap" style="font-size:12px;color:var(--muted)">${leafHtml(r.s)}</td></tr>`;
  let lastQ = null, hitsAll = [], cnt = [0, 0, 0, 0];
  const rowFromSrv = (x) => {   /* [группа, ключ, место, тип, дата, сверено, a, b, c, лист, e, ID] → строка как из указателя */
    const [, k, ref, tp, date, ok, a, b, c, s, e, id] = x, o = PLN[ref];
    const row = { k, tp, date, ok: !!ok, a, b, c, s, e: e || '', id: id || '' };
    if (ref.startsWith('p:')) { row.pid = ref.slice(2); if (tp === 'conv') row.href = `prihod.html?p=${encodeURIComponent(row.pid)}`; }
    else if (ref.startsWith('v:')) row.href = `derevnja.html?v=${encodeURIComponent(ref.slice(2))}`;
    else if (ref.startsWith('d:')) row.href = `dokument.html?d=${encodeURIComponent(ref.slice(2, ref.indexOf('|')))}`;
    else row.href = '';
    row.pname = o ? pick(o.name) : ref.startsWith('x:') ? ref.slice(2) : ref.startsWith('d:') ? ref.slice(ref.indexOf('|') + 1) : '';
    return row;
  };
  let srvSeq = 0;
  async function runSrv(keepPage) {
    const q = $('q').value.trim(), pl = $('pl').value.trim();
    const qs = new URLSearchParams(); if (q) qs.set('q', q); if (pl) qs.set('pl', pl); ['g', 'u', 'w'].forEach((k) => { if (geo[k]) qs.set(k, geo[k]); });
    history.replaceState(null, '', qs.toString() ? '?' + qs : location.pathname);
    sensEl.hidden = !q;
    if (!q && !pl && !geo.g && !geo.u) { $('thead').innerHTML = ''; $('tbody').innerHTML = ''; $('more').innerHTML = ''; $('count').textContent = ''; return; }
    const key = [q, pl, geo.g, geo.u].join('\u0001');
    if (key !== lastQ || !keepPage) page = 0;
    lastQ = key;
    const guestM = isGuest(), pp = guestM ? GUEST_N : per;
    const my = ++srvSeq;
    $('count').textContent = t('loading');
    let res;
    try {
      const u = new URLSearchParams({ q, pl, g: geo.g, u: geo.u, sens, page: String(page), per: String(pp) });
      const r = await fetch(`${JANKA_API}/api/poisk?${u}`, { cache: 'no-store' }); if (!r.ok) throw new Error(r.status); res = await r.json();
    } catch (e) { if (my === srvSeq) $('count').textContent = t('notFound'); return; }
    if (my !== srvSeq) return;   /* пришёл ответ на старый запрос */
    cnt = res.cnt; HQ = q ? words(q) : [];
    const maxL = sens === 'exact' ? 1 : sens === 'pre' ? 2 : 3, total = res.total;
    $('thead').innerHTML = `<tr><th>${esc(t('parish'))}</th><th>${esc(t('type'))}</th><th>${esc(t('date'))}</th><th>${esc(t('person'))}</th><th></th><th></th></tr>`;
    const guest = guestM && total > GUEST_N, pages = Math.max(1, Math.ceil(total / pp));
    let prev = -1, html = '';
    res.rows.forEach((x, i) => { const g = x[0], r = rowFromSrv(x); if (g > 0 && (g !== prev || i === 0)) html += `<tr class="lvl"><td colspan="6">↓ ${esc(SN.g[g])} · ${cnt[g].toLocaleString('ru-RU')}</td></tr>`; prev = g; html += rowHtml(r); });
    $('tbody').innerHTML = html || `<tr><td colspan="6" class="empty">${esc(t('notFound'))}${q && maxL < 3 && cnt.slice(maxL + 1).some(Boolean) ? ` <button type="button" class="linkbtn" id="sens-more">${esc(L3('Показать похожие', 'Паказаць падобныя', 'Show similar'))}</button>` : ''}</td></tr>`;
    const sm = $('sens-more'); if (sm) sm.addEventListener('click', () => { sens = 'all'; try { localStorage.setItem('janka-sens', sens); } catch (er) {} drawSens(); runSrv(true); });
    $('more').innerHTML = guest ? guestNote(total) : total > 25 ? `<div class="pager">
      <label>${esc(t('perPage'))} <select id="per">${[25, 50, 100, 200].map((n) => `<option value="${n}"${n === per ? ' selected' : ''}>${n}</option>`).join('')}</select></label>
      ${pages > 1 ? `<span class="pages"><button type="button" id="pg-prev"${page === 0 ? ' disabled' : ''}>${esc(t('prev'))}</button><span>${esc(t('pageOf').replace('%', page + 1).replace('#', pages))}</span><button type="button" id="pg-next"${page >= pages - 1 ? ' disabled' : ''}>${esc(t('next'))}</button></span>` : ''}</div>` : '';
    const ps = $('per'); if (ps) ps.addEventListener('change', (e) => { per = +e.target.value; try { localStorage.setItem('janka-per', per); } catch (er) {} page = 0; runSrv(true); });
    const pv = $('pg-prev'), nx = $('pg-next');
    if (pv) pv.addEventListener('click', () => { page--; runSrv(true); $('count').scrollIntoView({ block: 'start' }); });
    if (nx) nx.addEventListener('click', () => { page++; runSrv(true); $('count').scrollIntoView({ block: 'start' }); });
    const from = total ? page * pp + 1 : 0, to = Math.min(total, page * pp + pp);
    $('count').textContent = (total ? `${from.toLocaleString('ru-RU')}–${to.toLocaleString('ru-RU')} ${L3('из', 'з', 'of')} ${total.toLocaleString('ru-RU')}` : t('notFound'))
      + (q && cnt.some(Boolean) ? ` · ${L3('точных', 'дакладных', 'exact')} ${cnt[0]}, ${L3('у восприемников и свидетелей', 'у хросных і сведак', 'godparents/witnesses')} ${cnt[1]}, ${L3('по началу', 'па пачатку', 'word start')} ${cnt[2]}, ${L3('похожих', 'падобных', 'similar')} ${cnt[3]}` : '');
  }
  function run(keepPage) {
    if (SRV) return runSrv(keepPage);
    const q = $('q').value.trim(), pl = $('pl').value.trim();
    const qs = new URLSearchParams(); if (q) qs.set('q', q); if (pl) qs.set('pl', pl); ['g', 'u', 'w'].forEach((k) => { if (geo[k]) qs.set(k, geo[k]); });
    history.replaceState(null, '', qs.toString() ? '?' + qs : location.pathname);
    sensEl.hidden = !q;
    const hasGeo = !!(geo.g || geo.u || geo.w);
    if (!q && !pl && !hasGeo) { $('thead').innerHTML = ''; $('tbody').innerHTML = ''; $('more').innerHTML = ''; $('count').textContent = ''; return; }
    const key = [q, pl, geo.g, geo.u, geo.w].join('\u0001');
    if (key !== lastQ || keepPage === 'fresh') {
      const qt = words(q), mpl = pl ? makeMatcher(pl) : null;
      const L = [[], [], [], []];
      const okGeo = (r) => { if (!hasGeo) return true; const uz = uzOf(r); return (!geo.u || uz === geo.u) && (!geo.g || gubOf(uz) === geo.g) && (!geo.w || wOf(r) === geo.w); };
      for (const r of all) { if (mpl && !mpl(r.lw)) continue; if (!okGeo(r)) continue; if (!qt.length) { L[0].push(r); continue; }
        /* 0 — главные лица записи (ребёнок и родители, молодые, умерший, жители) целиком; 1 — восприемники и свидетели целиком; 2 — начало слова; 3 — похожие */
        const l0 = levelOf(qt, r.words); if (l0 === 0) { L[0].push(r); continue; }
        const lu = r.w2 && r.w2.length ? levelOf(qt, r.words.concat(r.w2)) : l0;
        if (lu === 0) L[1].push(r); else if (lu < 3) L[lu + 1].push(r); }
      cnt = L.map((x) => x.length); hitsAll = L.map((x, i) => x.map((r) => [i, r])).flat();
      if (key !== lastQ) { page = 0; freshen(hitsAll.map((x) => x[1])); }
      lastQ = key;
    } else if (!keepPage) page = 0;
    HQ = q ? words(q) : [];
    const maxL = sens === 'exact' ? 1 : sens === 'pre' ? 2 : 3;
    const hits = hitsAll.filter((x) => x[0] <= maxL);
    $('thead').innerHTML = `<tr><th>${esc(t('parish'))}</th><th>${esc(t('type'))}</th><th>${esc(t('date'))}</th><th>${esc(t('person'))}</th><th></th><th></th></tr>`;
    const guest = isGuest() && hits.length > GUEST_N;
    const pp = guest ? GUEST_N : per, pages = Math.max(1, Math.ceil(hits.length / pp));
    if (page >= pages) page = pages - 1;
    const slice = hits.slice(page * pp, page * pp + pp);
    let prev = page * pp > 0 ? hits[page * pp - 1][0] : -1, html = '';
    /* одна таблица: точные — первыми, дальше менее точные; на стыке — только тонкая черта (решение автора 01.12.2026) */
    /* подпись — только на стыке (и вверху страницы, если она начинается не с точных): «дальше — менее точные» */
    slice.forEach(([g, r], i) => { if (g > 0 && (g !== prev || i === 0)) html += `<tr class="lvl"><td colspan="6">↓ ${esc(SN.g[g])} · ${cnt[g].toLocaleString('ru-RU')}</td></tr>`; prev = g; html += rowHtml(r); });
    $('tbody').innerHTML = html || `<tr><td colspan="6" class="empty">${esc(t('notFound'))}${q && maxL < 3 && cnt.slice(maxL + 1).some(Boolean) ? ` <button type="button" class="linkbtn" id="sens-more">${esc(L3('Показать похожие', 'Паказаць падобныя', 'Show similar'))}</button>` : ''}</td></tr>`;
    const sm = $('sens-more'); if (sm) sm.addEventListener('click', () => { sens = 'all'; try { localStorage.setItem('janka-sens', sens); } catch (er) {} drawSens(); run(true); });
    $('more').innerHTML = guest ? guestNote(hits.length) : hits.length > 25 ? `<div class="pager">
      <label>${esc(t('perPage'))} <select id="per">${[25, 50, 100, 200].map((n) => `<option value="${n}"${n === per ? ' selected' : ''}>${n}</option>`).join('')}</select></label>
      ${pages > 1 ? `<span class="pages"><button type="button" id="pg-prev"${page === 0 ? ' disabled' : ''}>${esc(t('prev'))}</button><span>${esc(t('pageOf').replace('%', page + 1).replace('#', pages))}</span><button type="button" id="pg-next"${page >= pages - 1 ? ' disabled' : ''}>${esc(t('next'))}</button></span>` : ''}</div>` : '';
    const ps = $('per'); if (ps) ps.addEventListener('change', (e) => { per = +e.target.value; try { localStorage.setItem('janka-per', per); } catch (er) {} page = 0; run(true); });
    const pv = $('pg-prev'), nx = $('pg-next');
    if (pv) pv.addEventListener('click', () => { page--; run(true); $('count').scrollIntoView({ block: 'start' }); });
    if (nx) nx.addEventListener('click', () => { page++; run(true); $('count').scrollIntoView({ block: 'start' }); });
    const from = hits.length ? page * pp + 1 : 0, to = Math.min(hits.length, page * pp + pp);
    $('count').textContent = (hits.length ? `${from.toLocaleString('ru-RU')}–${to.toLocaleString('ru-RU')} ${L3('из', 'з', 'of')} ${hits.length.toLocaleString('ru-RU')}` : t('notFound'))
      + (q && cnt.some(Boolean) ? ` · ${L3('точных', 'дакладных', 'exact')} ${cnt[0]}, ${L3('у восприемников и свидетелей', 'у хросных і сведак', 'godparents/witnesses')} ${cnt[1]}, ${L3('по началу', 'па пачатку', 'word start')} ${cnt[2]}, ${L3('похожих', 'падобных', 'similar')} ${cnt[3]}` : '');
  }
  let timer;
  ['q', 'pl'].forEach((id) => $(id).addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(() => run(), 250); }));
  $('form').addEventListener('submit', (e) => { e.preventDefault(); run(); });
  document.addEventListener('janka-user', () => run(true));
  run();
})();
