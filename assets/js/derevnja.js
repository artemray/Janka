/* Страница деревни: derevnja.html?v=<id> — ревизские сказки и переписи */
(async function () {
  renderHeader('map');
  renderFooter();
  const id = new URLSearchParams(location.search).get('v') || '';
  const $ = (s) => document.getElementById(s);
  const L3 = (ru, be, en) => (LANG === 'en' ? en : LANG === 'be' ? be : ru);
  $('back').textContent = L3('← Карта деревень', '← Мапа вёсак', '← Village map');
  let v;
  try { v = await loadJSON(`data/villages/${encodeURIComponent(id)}.json`); }
  catch (e) { $('desc').textContent = t('notFound'); return; }

  /* описание и находки — из Google-таблицы, если доступна */
  const fromSheet = async (name, col, csv) => {
    if (v.sheet) { try { return await loadSheet(v.sheet, name, col); } catch (e) { /* запасная копия */ } }
    if (!csv) throw new Error(name);
    return loadCSV(csv);
  };
  const [d, f] = await Promise.allSettled([fromSheet('Описание', 'RU'), fromSheet('Находки', 'Текст RU')]);
  if (d.status === 'fulfilled') {
    const KEY = { 'Название': 'name', 'Подзаголовок': 'subtitle', 'Описание': 'description', 'Подпись к графику': 'chartNote' };
    d.value.forEach((r) => { const k = KEY[(r['Поле'] || '').trim()]; if (k && r.RU) v[k] = { ru: r.RU, be: r.BE, en: r.EN }; });
  }
  if (f.status === 'fulfilled') {
    const finds = f.value.filter((r) => r['Текст RU'] && (r['Показывать'] || '').trim().toLowerCase() !== 'нет')
      .map((r) => ({ kind: /факт|fact/i.test(r['Вид']) ? 'fact' : 'record', date: r['Дата'], source: r['Источник'], tag: tri(r, 'Ярлык'), text: tri(r, 'Текст'), long: tri(r, 'Полный текст') }));
    if (finds.length) v.finds = finds;
  }

  document.title = `${pick(v.name)} — Янка | Janka`;
  const house = '<svg class="vh" width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 11L12 4l8.5 7M6 9.5V20h12V9.5" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/></svg>';
  let places = []; try { places = await loadJSON('data/places.json'); } catch (e) {}
  const parish = v.parish && places.find((p) => p.id === v.parish);
  $('hero').innerHTML = `<div><h1>${esc(pick(v.name))}</h1><p>${house}${esc(pick(v.subtitle))}${parish ? ` · <a href="prihod.html?p=${encodeURIComponent(parish.id)}">${esc(pick(parish.name))}</a>` : ''}</p></div>`;
  $('desc').textContent = pick(v.description);

  /* находки */
  const finds = v.finds || [];
  if (finds.length) {
    $('finds-sec').hidden = false; $('finds-title').textContent = t('finds') + ':'; $('more-finds').textContent = t('moreFinds');
    let off = 0;
    const draw = () => {
      $('finds').innerHTML = [0, 1, 2].slice(0, Math.min(3, finds.length)).map((k) => {
        const x = finds[(off + k) % finds.length];
        const top = `<span class="top"><b class="${x.kind === 'fact' ? 'tag-fact' : 'tag-record'}">${esc(pick(x.tag))}</b><span>${esc(x.date)}</span></span>`;
        return `<div class="find"><button type="button">${top}<span class="txt">${esc(pick(x.text))}</span><span class="src">${esc(x.source)}</span></button>
          <div class="pop" role="dialog">${top}<p>${esc(pick(x.long) || pick(x.text))}</p><span class="src">${esc(x.source)}</span></div></div>`;
      }).join('');
      $('finds').querySelectorAll('.find').forEach((el) => {
        el.addEventListener('mouseenter', () => el.classList.add('open')); el.addEventListener('mouseleave', () => el.classList.remove('open'));
        el.querySelector('button').addEventListener('click', () => el.classList.toggle('open'));
      });
    };
    $('more-finds').addEventListener('click', () => { off += 3; draw(); }); draw();
  }

  /* жители, итоги, фамилии */
  let rows = [], itogi = [], fams = [];
  try { rows = await fromSheet('Жители', 'ID', v.data.zhiteli); } catch (e) {}
  try { itogi = await fromSheet('Итоги', 'Ревизия', v.data.itogi); } catch (e) {}
  try { fams = await fromSheet('Фамилии', 'Фамилия (норм.)', v.data.familii); } catch (e) {}
  const recs = rows.map((r) => {
    const x = { id: r.ID, ok: isChecked(r), year: r['Ревизия'] || '', n: r['№'] || '', place: r['Населённый пункт'] || '', cat: r['Категория'] || '', hh: r['Двор'] || '',
      prevN: r['Прежн. №'] || '', fam: r['Фамилия (как в сказке)'] || '', famN: r['Фамилия (норм.)'] || '', name: [r['Имя'], r['Отчество']].filter(Boolean).join(' '),
      rel: r['Родство'] || '', sex: r['Пол'] || '', agePrev: r['Лет прежн.'] || '', out: r['Выбыл'] || '', age: r['Лет ныне'] || '', born: r['Год рожд. (расч.)'] || '', pl: r['Польск.'] || '' };
    const keys = Object.keys(r); x.s = r[keys[keys.length - 1] === 'Проверено' ? keys[keys.length - 2] : keys[keys.length - 1]] || r['Лист'] || '';
    x.words = words([x.fam, x.famN, x.name, x.pl, x.rel, x.place, x.cat].join(' '));
    return x;
  });
  const years = [...new Set(recs.map((r) => r.year).filter(Boolean))].sort();
  if (years.length) {
    $('rev-sec').hidden = false;
    let yr = years[years.length - 1], page = 0;
    const fmt = (n) => n.toLocaleString('ru-RU');
    const num = (s) => { const n = parseInt(s, 10); return Number.isFinite(n) ? n : null; };
    if (years.length > 1) {
      $('rtabs').hidden = false;
      $('rtabs').innerHTML = years.map((y) => `<button type="button" role="tab" data-y="${esc(y)}" aria-selected="${y === yr}">${esc(y)}</button>`).join('');
      $('rtabs').addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; yr = b.dataset.y; $('rtabs').querySelectorAll('button').forEach((x) => x.setAttribute('aria-selected', String(x === b))); setYear(); });
    }
    $('rq').placeholder = t('searchPh'); $('rq-label').textContent = t('searchPh');
    $('rcat-label').textContent = L3('Категория', 'Катэгорыя', 'Category');
    function setYear() {
      const rr = recs.filter((r) => r.year === yr);
      $('rev-title').textContent = `${L3('Ревизская сказка', 'Рэвізская казка', 'Revision list')} · ${yr}`;
      const m = rr.filter((r) => r.sex === 'М'), w = rr.filter((r) => r.sex === 'Ж');
      const kid = (r) => { const a = num(r.age); return a !== null && a < 15; };
      const units = new Set(rr.map((r) => r.cat + '|' + r.hh)).size;
      const cats = [...new Set(rr.map((r) => r.cat).filter(Boolean))];
      const ages = rr.map((r) => num(r.age)).filter((a) => a !== null);
      const st = [[L3('жителей', 'жыхароў', 'people'), fmt(rr.length)], [t('men'), fmt(m.length)], [t('women'), fmt(w.length)],
        [`${t('kids')}: ${L3('мальчики · девочки', 'хлопчыкі · дзяўчынкі', 'boys · girls')}`, `${fmt(m.filter(kid).length)} <small>·</small> ${fmt(w.filter(kid).length)}`],
        [L3('дворов и семейств', 'двароў і сямействаў', 'households and families'), fmt(units)]];
      if (ages.length) st.push([t('avgAge'), String(Math.round(ages.reduce((a, b) => a + b, 0) / ages.length))]);
      $('rstats').innerHTML = st.map(([k, val]) => `<div><dt>${esc(k)}</dt><dd>${val}</dd></div>`).join('');
      /* итоги сказки и сверка с индексом */
      const it = itogi.filter((r) => (r['Ревизия'] || '') === yr);
      $('itogi').hidden = !it.length;
      $('itogi-sum').textContent = L3('Итоги сказки и сверка', 'Вынікі казкі і зверка', 'Totals and check');
      $('it-head').innerHTML = `<tr><th>${esc(L3('Раздел', 'Раздзел', 'Section'))}</th><th class="num">${esc(t('men'))}</th><th class="num">${esc(t('women'))}</th><th>${esc(L3('Итог в сказке', 'Вынік у казцы', 'Total in the list'))}</th><th>${esc(L3('Сходится', 'Супадае', 'Matches'))}</th><th>${esc(L3('Лист', 'Ліст', 'Folio'))}</th></tr>`;
      $('it-body').innerHTML = it.map((r) => `<tr><td>${esc([r['Населённый пункт'], r['Раздел']].filter(Boolean).join(', '))}</td><td class="num">${esc(r['М'])}</td><td class="num">${esc(r['Ж'])}</td><td>${esc(r['Итог в сказке'])}</td><td>${esc(r['Сходится с индексом'])}</td><td class="nowrap" style="font-size:12px;color:var(--muted)">${esc(r['Лист'])}</td></tr>`).join('');
      $('rcat').innerHTML = `<option value="">${esc(L3('Все категории', 'Усе катэгорыі', 'All categories'))}</option>` + cats.map((c) => `<option>${esc(c)}</option>`).join('');
      page = 0; drawTable();
    }
    /* варианты фамилий */
    $('fams').hidden = !fams.length;
    $('fams-sum').textContent = `${L3('Фамилии и их написания', 'Прозвішчы і іх напісанні', 'Surnames and spellings')} (${fams.length})`;
    $('fm-head').innerHTML = `<tr><th>${esc(L3('Фамилия', 'Прозвішча', 'Surname'))}</th><th>${esc(L3('Где и сколько строк', 'Дзе і колькі радкоў', 'Where, rows'))}</th><th>${esc(L3('Как в сказке (рус. / польск.)', 'Як у казцы (рус. / польск.)', 'As written (Russian / Polish)'))}</th></tr>`;
    $('fm-body').innerHTML = fams.map((r) => `<tr data-f="${esc(r['Фамилия (норм.)'])}"><td>${esc(r['Фамилия (норм.)'])}</td><td>${esc(r['Ревизия: НП, строк'])}</td><td>${esc(r['Как в сказке (рус. / польск.)'])}</td></tr>`).join('');
    $('fm-body').addEventListener('click', (e) => { const tr = e.target.closest('tr'); if (!tr) return; $('rq').value = tr.dataset.f.replace(/\(\?\)/g, ''); page = 0; drawTable(); $('rq').scrollIntoView({ behavior: 'smooth', block: 'center' }); });
    $('rcat').addEventListener('change', () => { page = 0; drawTable(); });
    let tm; $('rq').addEventListener('input', () => { clearTimeout(tm); tm = setTimeout(() => { page = 0; drawTable(); }, 200); });
    function drawTable() {
      const q = $('rq').value.trim(), cat = $('rcat').value;
      const match = q ? makeMatcher(q) : null;
      const list = recs.filter((r) => r.year === yr && (!cat || r.cat === cat) && (!match || match(r.words)));
      const hasPrev = list.some((r) => r.prevN || r.agePrev || r.out);
      let per = 50; try { per = +(localStorage.getItem('janka-per') || 50); } catch (e) {}
      const size = per > 0 ? per : list.length || 1;
      const pages = Math.max(1, Math.ceil(list.length / size));
      if (page >= pages) page = pages - 1;
      const from = page * size;
      const cols = [L3('Двор', 'Двор', 'Household'), L3('Фамилия (как в сказке)', 'Прозвішча (як у казцы)', 'Surname (as written)'), L3('Имя и отчество', 'Імя і імя па бацьку', 'Name and patronymic'), L3('Родство', 'Сваяцтва', 'Relation'), L3('Лет', 'Гадоў', 'Age'), L3('Год рожд. (расч.)', 'Год нар. (разл.)', 'Born (calc.)'), L3('Польская страница', 'Польская старонка', 'Polish page'), L3('Лист', 'Ліст', 'Folio')];
      if (hasPrev) cols.splice(5, 0, L3('Прежн. ревизия', 'Папярэдняя рэвізія', 'Previous revision'));
      $('thead').innerHTML = `<tr>${cols.map((c) => `<th>${esc(c)}</th>`).join('')}</tr>`;
      let prev = null;
      $('tbody').innerHTML = list.slice(from, from + size).map((r) => {
        const key = r.cat + '|' + r.hh, first = key !== prev; prev = key;
        const sx = r.sex === 'М' ? L3('м', 'м', 'm') : r.sex === 'Ж' ? L3('ж', 'ж', 'f') : '';
        return `<tr${first ? ' class="head1"' : ''}><td>${first ? `${esc(r.hh)}<span class="hhn">${esc(r.cat)}</span>` : ''}</td><td class="raw">${esc(r.fam)}</td><td>${esc(r.name)}${r.ok ? ` <span class="ok" title="${esc(t('checked'))}">✓</span>` : ''}</td><td>${esc(r.rel)}</td><td class="nowrap">${esc(r.age)}${sx ? ' ' + sx : ''}</td>${hasPrev ? `<td>${esc([r.prevN && '№ ' + r.prevN, r.agePrev && r.agePrev + ' ' + L3('лет', 'гадоў', 'y.'), r.out].filter(Boolean).join(' · '))}</td>` : ''}<td class="nowrap">${esc(r.born)}</td><td style="font-size:13px">${esc(r.pl)}</td><td class="nowrap" style="font-size:12px;color:var(--muted)">${esc(r.s)}</td></tr>`;
      }).join('') || `<tr><td colspan="${cols.length}" class="empty">${esc(t('notFound'))}</td></tr>`;
      $('more').innerHTML = `<div class="pager">
        <label>${esc(t('perPage'))} <select id="per">${[25, 50, 100, 200, 0].map((n) => `<option value="${n}"${n === per ? ' selected' : ''}>${n || esc(t('all'))}</option>`).join('')}</select></label>
        ${pages > 1 ? `<span class="pages"><button type="button" id="pg-prev"${page === 0 ? ' disabled' : ''}>${esc(t('prev'))}</button><span>${esc(t('pageOf').replace('%', page + 1).replace('#', pages))}</span><button type="button" id="pg-next"${page >= pages - 1 ? ' disabled' : ''}>${esc(t('next'))}</button></span>` : ''}</div>`;
      $('per').addEventListener('change', (e) => { try { localStorage.setItem('janka-per', e.target.value); } catch (er) {} page = 0; drawTable(); });
      const pv = $('pg-prev'), nx = $('pg-next');
      if (pv) pv.addEventListener('click', () => { page--; drawTable(); });
      if (nx) nx.addEventListener('click', () => { page++; drawTable(); });
      $('count').textContent = list.length ? t('shown').replace('%', `${fmt(from + 1)}–${fmt(Math.min(from + size, list.length))}`).replace('#', fmt(list.length)) : '';
    }
    setYear();
  }

  /* скачать */
  if (v.downloads && v.downloads.length) {
    $('dl-sec').hidden = false;
    $('dl-title').textContent = L3('Скачать сказки деревни', 'Спампаваць казкі вёскі', 'Download the village lists');
    $('dl-text').textContent = t('dlText');
    $('dl-links').innerHTML = v.downloads.map((x) => `<a href="${esc(x.href === 'xlsx' ? sheetXLSX(v.sheet) : x.href)}" download${x.primary ? ' class="primary"' : ''}>${esc(x.label)}</a>`).join('');
  }
  /* источники */
  let src = v.sources || [];
  try {
    const s = await fromSheet('Источники', 'Архив, шифр');
    const ss = s.filter((r) => r['Архив, шифр'] || r['Документ']).map((r) => ({ code: r['Архив, шифр'], doc: r['Документ'], years: r['Годы'], leaves: r['Листы / кадры'], records: r['Записей в индексе'], link: /^https?:/.test(r['Сканы онлайн'] || '') ? r['Сканы онлайн'] : '' }));
    if (ss.length) src = ss;
  } catch (e) {}
  if (src.length) {
    $('src-sec').hidden = false; $('src-title').textContent = t('sourcesTitle');
    $('src-head').innerHTML = `<tr><th>${esc(t('code'))}</th><th>${esc(L3('Документ', 'Дакумент', 'Document'))}</th><th>${esc(t('years'))}</th><th>${esc(t('what'))}</th><th>${esc(t('scans'))}</th></tr>`;
    $('src-body').innerHTML = src.map((x) => `<tr><td>${esc(x.code)}</td><td style="font-size:13px">${esc(x.doc)}${x.leaves ? `<span class="hhn">${esc(x.leaves)}</span>` : ''}</td><td class="nowrap">${esc(x.years)}</td><td>${esc(x.records)}</td><td>${x.link ? `<a href="${esc(x.link)}" target="_blank" rel="noopener" style="color:var(--teal)">FamilySearch</a>` : '—'}</td></tr>`).join('');
  }
})();
