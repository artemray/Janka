/* Поиск по всем опубликованным приходам: poisk.html?q=... */
(async function () {
  renderHeader('search');
  renderFooter();
  const $ = (s) => document.getElementById(s);
  $('title').textContent = t('searchTitle');
  $('hint').textContent = t('searchHint');
  $('q').placeholder = t('searchPh'); $('q-label').textContent = t('searchPh');
  const params = new URLSearchParams(location.search);
  $('q').value = params.get('q') || '';
  $('count').textContent = t('loading');

  const places = await loadJSON('data/places.json');
  const all = [];
  for (const p of places.filter((x) => x.page)) {
    let data; try { data = await loadJSON(`data/parishes/${encodeURIComponent(p.id)}.json`); } catch (e) { continue; }
    for (const L of data.lists || []) {
      let rows; try { rows = await loadList(data, L); } catch (e) { continue; }
      rows.forEach((r) => { const x = shapeListRow(r); all.push({ tp: 'list', pid: p.id, pname: pick(p.name), date: L.year, ok: x.ok, a: x.raw, b: x.pl, c: x.place, e: '', s: x.s, words: words([x.raw, x.pl, x.fam, x.place].join(' ')) }); });
    }
    if (!data.records) continue;
    /* один недоступный приход не должен ломать поиск по остальным */
    await Promise.all(TYPES.map(async (tp) => {
      let rows; try { rows = await loadRecords(data, tp); } catch (e) { return; }
      rows.forEach((r) => { const s = shapeRow(tp, r); s.tp = tp; s.pid = p.id; s.pname = pick(p.name); s.words = words([s.a, s.b, s.c, s.e].join(' ')); all.push(s); });
    }));
  }
  /* жители деревень по ревизским сказкам */
  let vills = []; try { vills = await loadJSON('data/villages.json'); } catch (e) {}
  for (const vv of vills.filter((x) => x.page)) {
    let vd; try { vd = await loadJSON(`data/villages/${encodeURIComponent(vv.id)}.json`); } catch (e) { continue; }
    let rows; try { rows = vd.sheet ? await loadSheet(vd.sheet, 'Жители', 'ID').catch(() => loadCSV(vd.data.zhiteli)) : await loadCSV(vd.data.zhiteli); } catch (e) { continue; }
    rows.forEach((r) => { const ks = Object.keys(r); const sheetCol = ks[ks.length - 1] === 'Проверено' ? ks[ks.length - 2] : ks[ks.length - 1];
      const nm = [r['Имя'], r['Отчество']].filter(Boolean).join(' ');
      all.push({ tp: 'rev', href: `derevnja.html?v=${encodeURIComponent(vv.id)}`, pname: pick(vv.name), date: r['Ревизия'], ok: isChecked(r), a: [nm, r['Фамилия (как в сказке)']].filter(Boolean).join(' '), b: [r['Родство'], r['Лет ныне'] && r['Лет ныне'] + ' л.'].filter(Boolean).join(', '), c: r['Населённый пункт'], s: r[sheetCol] || '',
        words: words([r['Фамилия (как в сказке)'], r['Фамилия (норм.)'], nm, r['Польск.'], r['Населённый пункт']].join(' ')) }); });
  }
  let limit = 100;
  function run() {
    const q = $('q').value.trim();
    history.replaceState(null, '', q ? '?q=' + encodeURIComponent(q) : location.pathname);
    if (!q) { $('thead').innerHTML = ''; $('tbody').innerHTML = ''; $('more').innerHTML = ''; $('count').textContent = ''; return; }
    const match = makeMatcher(q);
    const hits = all.filter((r) => match(r.words));
    $('thead').innerHTML = `<tr><th>${esc(t('parish'))}</th><th>${esc(t('type'))}</th><th>${esc(t('date'))}</th><th>${esc(t('person'))}</th><th></th><th></th></tr>`;
    $('tbody').innerHTML = hits.slice(0, limit).map((r) => `<tr><td><a href="${r.href || `prihod.html?p=${encodeURIComponent(r.pid)}`}">${esc(r.pname)}</a></td><td>${esc(r.tp === 'list' ? t('listW') : r.tp === 'rev' ? (LANG === 'en' ? 'revision' : LANG === 'be' ? 'рэвізія' : 'ревизия') : t(TYPE_KEY[r.tp]))}</td><td class="nowrap">${esc(fmtDate(r.date))}${r.ok ? ` <span class="ok" title="${esc(t('checked'))}">✓</span>` : ''}</td><td>${esc(r.a)}</td><td>${esc([r.b, r.c].filter(Boolean).join(' · '))}</td><td class="nowrap" style="font-size:12px;color:var(--muted)">${esc(r.s)}</td></tr>`).join('') || `<tr><td colspan="6" class="empty">${esc(t('notFound'))}</td></tr>`;
    $('more').innerHTML = hits.length > limit ? `<button type="button">${esc(t('showMore'))}</button>` : '';
    const mb = $('more').querySelector('button'); if (mb) mb.addEventListener('click', () => { limit += 200; run(); });
    $('count').textContent = t('shown').replace('%', Math.min(limit, hits.length).toLocaleString('ru-RU')).replace('#', hits.length.toLocaleString('ru-RU'));
  }
  let timer;
  $('q').addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(() => { limit = 100; run(); }, 250); });
  $('form').addEventListener('submit', (e) => { e.preventDefault(); limit = 100; run(); });
  run();
})();
