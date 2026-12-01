/* Страница прихода: prihod.html?p=<id> */
(async function () {
  renderHeader('parishes');
  renderFooter();
  const id = new URLSearchParams(location.search).get('p') || 'samachvalavicy';
  const recId = new URLSearchParams(location.search).get('rec') || '';
  const $ = (s) => document.getElementById(s);
  $('back').textContent = t('back');
  let data;
  try { data = await loadParish(id); }
  catch (e) { $('desc').textContent = t('notFound'); return; }

  const raw = {};
  document.title = `${pick(data.name)} — Янка | Janka`;
  $('hero').innerHTML = `${data.panorama ? `<img src="${esc(data.panorama)}" alt="">` : ''}
    <div><h1>${esc(pick(data.name))}</h1><p>${riteBadge(data.rite, 16)}${esc(churchLine(pick(data.church)))}</p></div>`;
  placeSenders(data);
  document.querySelectorAll('[data-snd]').forEach((b) => b.addEventListener('click', () => { if (window.JankaWrite) window.JankaWrite(b.dataset.snd, b.dataset.name); else if (window.JankaLogin) window.JankaLogin(); }));
  $('desc').textContent = pick(data.description);

  /* интересные находки: 3 случайные, «другие» листает дальше, наведение — полный текст */
  const finds = data.finds || [];
  if (finds.length) {
    $('finds-sec').hidden = false;
    $('finds-title').textContent = t('finds') + ':';
    $('more-finds').textContent = t('moreFinds');
    const order = finds.map((_, i) => i).sort(() => Math.random() - 0.5);
    let off = 0;
    const draw = () => {
      $('finds').innerHTML = [0, 1, 2].slice(0, Math.min(3, finds.length)).map((k) => {
        const f = finds[order[(off + k) % finds.length]];
        const cls = f.kind === 'fact' ? 'tag-fact' : 'tag-record';
        const top = `<span class="top"><b class="${cls}">${esc(pick(f.tag))}</b><span>${esc(f.date)}</span></span>`;
        return `<div class="find">
          <button type="button" aria-expanded="false">${top}<span class="txt">${esc(pick(f.text))}</span><span class="src">${esc(f.source)}</span></button>
          <div class="pop" role="dialog" aria-label="${esc(pick(f.tag))}">${top}<p>${esc(pick(f.long) || pick(f.text))}</p><span class="src">${esc(f.source)}</span></div></div>`;
      }).join('');
      $('finds').querySelectorAll('.find').forEach((el) => {
        const btn = el.querySelector('button');
        const set = (open) => { el.classList.toggle('open', open); btn.setAttribute('aria-expanded', String(open)); };
        el.addEventListener('mouseenter', () => set(true));
        el.addEventListener('mouseleave', () => set(false));
        btn.addEventListener('click', () => set(!el.classList.contains('open')));
      });
    };
    $('more-finds').addEventListener('click', () => { off += 3; draw(); });
    draw();
  }

  /* источники */
  if (data.sources && data.sources.length) {
    $('src-sec').hidden = false;
    $('src-title').textContent = t('sourcesTitle');
    $('src-head').innerHTML = `<tr><th>${esc(t('code'))}</th><th>${esc(t('years'))}</th><th>${esc(t('what'))}</th><th>${esc(t('scans'))}</th></tr>`;
    $('src-body').innerHTML = data.sources.map((s) => srcFix(`<tr><td>${esc(codeNb(s.code))}</td><td class="nowrap">${esc(s.years)}</td><td>${esc(s.records)}</td><td>${s.link ? `<a href="${esc(s.link)}" target="_blank" rel="noopener" style="color:var(--teal)">${esc(/familysearch/i.test(s.link) ? 'FamilySearch' : (s.link.match(/^https?:\/\/(?:www\.)?([^/]+)/) || [, s.link])[1])}</a>` : '—'}</td></tr>`, s)).join('');
  }

  /* скачивание */
  if (data.downloads && data.downloads.length) {
    $('dl-sec').hidden = false;
    $('dl-title').textContent = t('dlTitle');
    $('dl-text').textContent = t('dlText');
    /* с Google-таблицей: Excel и CSV — свежие из таблицы, файл «для ИИ» собирается из загруженных записей */
    const fresh = (d) => {
      if (!data.sheet) return d.href;
      if (/\.xlsx$/.test(d.href)) return sheetXLSX(data.sheet);
      const tp = TYPES.find((x) => d.href.includes(x + '.csv'));
      return tp ? sheetCSV(data.sheet, SHEET_TABS[tp]) : d.href;
    };
    $('dl-links').innerHTML = data.downloads.map((d, i) => `<a href="${esc(fresh(d))}" data-i="${i}" download${d.primary ? ' class="primary"' : ''}>${esc(d.label)}</a>`).join('');
    const ai = data.downloads.findIndex((d) => /\.txt$/.test(d.href));
    const aiLink = ai >= 0 && $('dl-links').querySelector(`[data-i="${ai}"]`);
    if (aiLink && data.sheet) aiLink.addEventListener('click', async (e) => {
      if (!Object.keys(raw).length) return;
      e.preventDefault();
      let head = '';
      try { const txt = await (await fetch(data.downloads[ai].href, { cache: 'no-cache' })).text(); head = txt.split('\n## ')[0].trimEnd() + '\n'; } catch (er) {}
      const q = (v) => (/[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v);
      const body = TYPES.filter((tp) => raw[tp]).map((tp) => {
        const cols = Object.keys(raw[tp][0] || {}).filter((c) => !['Примечание', 'Искомые фамилии'].includes(c));   /* рабочие пометки не выдаём */
        return `\n## ${SHEET_TABS[tp]}\n` + [cols.map(q).join(','), ...raw[tp].map((r) => cols.map((c) => q(r[c] || '')).join(','))].join('\n');
      }).join('\n');
      const url = URL.createObjectURL(new Blob([head + body + '\n'], { type: 'text/plain;charset=utf-8' }));
      const tmp = document.createElement('a'); tmp.href = url; tmp.download = data.downloads[ai].href.split('/').pop(); document.body.appendChild(tmp); tmp.click(); tmp.remove();
      setTimeout(() => URL.revokeObjectURL(url), 2000);
    });
  }

  /* дела о переходе в православие / католичество, где упомянут этот храм */
  if (data.conv && data.conv.length) drawConv();
  if (data.sostav && data.sostav.places && data.sostav.places.length) drawSostav();
  /* состав прихода по справочникам (1878, 1887 …): data/spravochnik/sostav-prihodov.json → tools/sostav.py */
  function drawSostav() {
    const L3 = (ru, be, en) => (LANG === 'en' ? en : LANG === 'be' ? be : ru);
    /* столбцы лет — какие есть в данных: справочники (1878, 1887) или ревизии (1795, 1811…; kind: 'rev' — число жителей в индексе) */
    const S = data.sostav, rev = S.kind === 'rev' || S.kind === 'list', list = S.kind === 'list';
    const ys = [...new Set(S.places.flatMap((x) => Object.keys(x).filter((k) => /^y\d{4}$/.test(k)).map((k) => k.slice(1))))].sort();
    const hasMetr = S.places.some((x) => x.metr);
    $('sostav-sec').hidden = false;
    $('sostav-title').textContent = L3('Деревни прихода', 'Вёскі парафіі', 'Villages of the parish');
    $('sostav-intro').textContent = list
      ? (ys.length > 1
        ? L3(`По спискам прихожан ${ys.join(' и ')} годов: ${S.places.length} мест; ${S.places.filter((x) => x.lat != null).length} из них отмечены на карте.`, `Паводле спісаў парафіян ${ys.join(' і ')} гадоў: ${S.places.length} месцаў; ${S.places.filter((x) => x.lat != null).length} з іх адзначаны на мапе.`, `From the ${ys.join(' and ')} lists of parishioners: ${S.places.length} places, ${S.places.filter((x) => x.lat != null).length} of them on the map.`)
        : L3(`По списку прихожан ${ys[0]} года: ${S.places.length} мест; ${S.places.filter((x) => x.lat != null).length} из них отмечены на карте.`, `Паводле спісу парафіян ${ys[0]} года: ${S.places.length} месцаў; ${S.places.filter((x) => x.lat != null).length} з іх адзначаны на мапе.`, `From the ${ys[0]} list of parishioners: ${S.places.length} places, ${S.places.filter((x) => x.lat != null).length} of them on the map.`))
      : rev
      ? L3(`По ревизским сказкам ${ys[0]}–${ys[ys.length - 1]} годов: ${S.places.length} населённых пунктов прихода.`, `Паводле рэвізскіх казак ${ys[0]}–${ys[ys.length - 1]} гадоў: ${S.places.length} населеных пунктаў парафіі.`, `From the revision lists of ${ys[0]}–${ys[ys.length - 1]}: ${S.places.length} places of the parish.`)
      : L3(`По церковным справочникам ${ys.join(' и ')} годов: ${S.places.length} населённых пунктов. Названия в столбцах лет — как в книге. «(?)» — сопоставление с нынешней деревней не подтверждено.`,
      `Паводле царкоўных даведнікаў ${ys.join(' і ')} гадоў: ${S.places.length} населеных пунктаў. Назвы ў слупках гадоў — як у кнізе. «(?)» — супастаўленне з цяперашняй вёскай не пацверджана.`,
      `From the church directories of ${ys.join(' and ')}: ${S.places.length} places. Names in the year columns are as in the book. “(?)” — the match with today's village is unverified.`);
    $('sthead').innerHTML = `<tr><th>${esc(L3('Деревня (ныне)', 'Вёска (цяпер)', 'Village (today)'))}</th>${ys.map((y) => `<th${rev ? ' class="num"' : ''}>${y}</th>`).join('')}${hasMetr ? `<th>${esc(L3('В метриках', 'У метрыках', 'In the registers'))}</th>` : ''}<th class="num">${esc(L3('от храма', 'ад храма', 'from church'))}</th></tr>`;
    $('stbody').innerHTML = S.places.map((x) => {
      const nm = esc(pick(x)) + (x.unsure ? ' <span class="hhn" style="display:inline">(?)</span>' : '');
      const now = x.now ? ` <span class="hhn" style="display:inline">${esc(L3('ныне', 'цяпер', 'now'))} ${esc(pick(x.now))}</span>` : '';   /* как записано в книге — не показываем (решение автора 30.11.2026), оно есть в alt места для поиска */
      const link = (x.site ? `<a href="derevnja.html?v=${encodeURIComponent(x.site)}">${nm}</a>` : x.parishLink ? `<a href="prihod.html?p=${encodeURIComponent(x.parishLink)}">${nm}</a>` : nm) + now;
      return `<tr><td>${link}</td>${ys.map((y) => `<td${rev ? ' class="num"' : ''}>${esc(x['y' + y] || '—')}</td>`).join('')}${hasMetr ? `<td>${x.metr ? '✓' : ''}</td>` : ''}<td class="num nowrap">${x.km != null && x.km >= 0.5 ? esc(String(x.km).replace('.', LANG === 'en' ? '.' : ',')) + ' ' + L3('км', 'км', 'km') : ''}</td></tr>`;
    }).join('');
    $('sostav-note').textContent = S.note ? pick(S.note) : '';
    $('sostav-src').innerHTML = esc(L3('Источники: ', 'Крыніцы: ', 'Sources: ')) + S.sources.map((s) => s.link ? `<a href="${esc(s.link)}"${/^https?:/.test(s.link) ? ' target="_blank" rel="noopener"' : ''}>${esc(s.ru)}</a>` : esc(s.ru)).join('; ') + '.';
  }
  async function drawConv() {
    const L3 = (ru, be, en) => (LANG === 'en' ? en : LANG === 'be' ? be : ru);
    let idx = [], vills = [];
    try { [idx, vills] = await Promise.all([loadJSON('data/docs/per/index.json'), loadJSON('data/villages.json').catch(() => [])]); } catch (e) { return; }
    const vb = Object.fromEntries(vills.map((x) => [x.id, x]));
    const dd = idx.filter((x) => data.conv.includes(x.key));
    const rows = (await Promise.all(dd.map(async (x) => { try { return (await loadCSV(x.csv)).map((r) => ({ r, x })); } catch (e) { return []; } }))).flat()
      .filter(({ r }) => (r['Приход из (id)'] + ' ' + r['Приход в (id)']).split(' ').includes(id))
      .map(({ r, x }) => {
        const inn = r['Приход в (id)'].split(' ').includes(id);
        const o = { x, r, inn, name: [r['Имя'], r['Отчество'], r['Фамилия (как записано)']].filter(Boolean).join(' '), rel: r['Отношение'] === '—' ? '' : r['Отношение'],
          age: r['Возраст'] || (r['Год рождения'] ? L3('р. ', 'нар. ', 'b. ') + r['Год рождения'] : ''), sex: (r['Пол'] || '').toUpperCase(),
          place: [r['Тип НП'], r['Населённый пункт']].filter(Boolean).join(' '), vid: (r['Место (id)'] || '').split(' ')[0], est: r['Сословие'] };
        o.words = words([o.name, r['Фамилия (норм.)'], o.rel, o.place, o.est].join(' '));
        return o;
      });
    if (!rows.length) return;
    $('conv-sec').hidden = false;
    $('conv-title').textContent = L3('Переход в другое вероисповедание', 'Пераход у іншае веравызнанне', 'Change of denomination');
    const nIn = rows.filter((o) => o.inn).length, nOut = rows.length - nIn;
    $('conv-intro').textContent = L3(`Люди из дел о переходе в православие и католичество (${dd.map((x) => x.shifr).join(', ')}), связанные с этим храмом: `, `Людзі са спраў аб пераходзе ў праваслаўе і каталіцтва (${dd.map((x) => x.shifr).join(', ')}), звязаныя з гэтым храмам: `, `People from the conversion files (${dd.map((x) => x.shifr).join(', ')}) connected with this church: `)
      + [nIn && L3(`${nIn} — перешли сюда`, `${nIn} — перайшлі сюды`, `${nIn} joined it`), nOut && L3(`${nOut} — перешли отсюда`, `${nOut} — перайшлі адсюль`, `${nOut} left it`)].filter(Boolean).join(', ') + '.';
    $('cq').placeholder = t('searchPh'); $('cq-label').textContent = t('searchPh');
    const H = [L3('Дело · год', 'Справа · год', 'File · year'), L3('Имя, отчество, фамилия', 'Імя, імя па бацьку, прозвішча', 'Name'), L3('Отношение', 'Адносіны', 'Relation'), L3('Лет', 'Гадоў', 'Age'), L3('Откуда', 'Адкуль', 'From'), L3('Переход', 'Пераход', 'Change'), L3('Лист', 'Ліст', 'Folio')];
    $('cthead').innerHTML = `<tr>${H.map((c) => `<th>${esc(c)}</th>`).join('')}</tr>`;
    const draw = () => {
      const q = $('cq').value.trim(), m = q ? makeMatcher(q) : null;
      const list = rows.filter((o) => !m || m(o.words));
      $('ctbody').innerHTML = list.map((o) => { const sx = o.sex === 'М' ? L3('м', 'м', 'm') : o.sex === 'Ж' ? L3('ж', 'ж', 'f') : ''; const v = o.vid && vb[o.vid];
        return `<tr><td class="nowrap" style="font-size:12.5px">${esc(o.x.shifr)}<span class="hhn">${esc(o.r['Дата'] || o.x.years)}</span></td><td>${esc(o.name)}</td><td>${esc(o.rel)}</td><td class="nowrap">${esc(o.age)}${sx ? (o.age ? ' ' : '') + sx : ''}</td>
          <td>${v ? `<a href="derevnja.html?v=${encodeURIComponent(v.id)}">${esc(o.place)}</a>` : esc(o.place)}${o.est ? `<span class="hhn">${esc(o.est)}</span>` : ''}</td>
          <td style="font-size:13px">${esc([o.r['Из (прежний приход)'], o.r['В (новый приход)']].filter(Boolean).join(' → '))}</td><td class="nowrap" style="font-size:12px;color:var(--muted)">${esc(o.r['Лист'] ? L3('л. ', 'л. ', 'f. ') + o.r['Лист'] : '')}</td></tr>`; }).join('') || `<tr><td colspan="7" class="empty">${esc(t('notFound'))}</td></tr>`;
      $('ccount').textContent = t('shown').replace('%', list.length.toLocaleString('ru-RU')).replace('#', rows.length.toLocaleString('ru-RU'));
    };
    let tm; $('cq').addEventListener('input', () => { clearTimeout(tm); tm = setTimeout(draw, 200); });
    draw();
  }

  /* списки прихожан / исповедные ведомости (если есть) */
  if (data.lists && data.lists.length) await drawLists();
  if (!data.records) {
    $('no-index').hidden = false; $('no-index').textContent = data.lists && data.lists.length ? t('noMetrics') : data.sostav && data.sostav.kind === 'rev' ? t('noMetricsRev') : t('noIndex');
    /* другие документы прихода (визитации и т. п.): ссылка на документ и его места */
    if (data.docs && data.docs.length) {
      let V = []; try { V = await loadJSON('data/villages.json'); } catch (e) {}
      const nm = (id) => { const v = V.find((x) => x.id === id); return v ? pick(v.name) : id; };
      const L = (ru, be, en) => (LANG === 'en' ? en : LANG === 'be' ? be : ru);
      $('no-index').innerHTML = `${esc(L('Метрические книги этого прихода пока не проиндексированы. Документы прихода:', 'Метрычныя кнігі гэтай парафіі пакуль не праіндэксаваныя. Дакументы парафіі:', 'The registers of this parish are not indexed yet. Documents of the parish:'))} `
        + data.docs.map((d) => `<a href="dokument.html?d=${encodeURIComponent(d.key)}">${esc(pick(d.title))}</a>${(d.places || []).length ? ` (${d.places.map((id) => `<a href="derevnja.html?v=${encodeURIComponent(id)}">${esc(nm(id))}</a>`).join(', ')})` : ''}`).join('; ') + '.';
    }
    return;
  }

  async function drawLists() {
    const sets = {};
    await Promise.all(data.lists.map(async (L) => {
      let rows = [], pls = [];
      try { rows = await loadList(data, L); } catch (e) { /* нет данных */ }
      try { pls = await loadPlaces(data, L); } catch (e) { /* нет листа мест */ }
      sets[L.year] = { rows: rows.map((r) => { const x = shapeListRow(r); x.words = words([x.raw, x.pl, x.fam, x.place, x.est, x.rel].join(' ')); return x; }), places: pls };
    }));
    const years = data.lists.map((L) => L.year).filter((y) => sets[y] && sets[y].rows.length);
    if (!years.length) return;
    $('lists-sec').hidden = false;
    let yr = years[years.length - 1], lpage = 0;
    const fmt = (n) => n.toLocaleString('ru-RU');
    const num = (v) => { const n = parseInt(v, 10); return Number.isFinite(n) ? n : null; };
    if (years.length > 1) {
      $('ltabs').hidden = false;
      $('ltabs').innerHTML = years.map((y) => `<button type="button" role="tab" data-y="${esc(y)}" aria-selected="${y === yr}">${esc(y)}</button>`).join('');
      $('ltabs').addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; yr = b.dataset.y; $('ltabs').querySelectorAll('button').forEach((x) => x.setAttribute('aria-selected', String(x === b))); setYear(); });
    }
    $('lq').placeholder = t('searchPh'); $('lq-label').textContent = t('searchPh'); $('lplace-label').textContent = t('placeCol');
    function setYear() {
      const S = sets[yr], rows = S.rows;
      $('lists-title').textContent = `${t(years.length > 1 ? 'listsTitle' : 'listsOnly')} · ${yr}`;
      const m = rows.filter((r) => r.sex === 'М'), f = rows.filter((r) => r.sex === 'Ж');
      const young = (r) => { const a = num(r.age); return a !== null && a < 15; };
      /* двор — номер внутри места (в Порозове нумерация по каждой улице и деревне); без номера — двор считается по месту */
      /* дворы: нумерация по каждому месту (Порозово) — считаем место+двор; сквозная по всему списку (Глуск) — сам номер двора */
      const hhP = new Set(rows.map((r) => r.place + '|' + (r.hh || ''))).size, hhG = new Set(rows.filter((r) => r.hh).map((r) => r.hh)).size;
      const hh = hhG >= hhP * 0.9 ? hhG : hhP;
      const plNames = [...new Set(rows.map((r) => r.place).filter(Boolean))];
      const ages = rows.map((r) => num(r.age)).filter((a) => a !== null);
      const avg = ages.length ? Math.round(ages.reduce((a, b) => a + b, 0) / ages.length) : null;
      const st = [[t('people'), fmt(rows.length)], [t('men'), fmt(m.length)], [t('women'), fmt(f.length)],
        [t('boys15'), fmt(m.filter(young).length)], [t('girls15'), fmt(f.filter(young).length)],
        [t('hh'), fmt(hh)], [t('placesN'), fmt(plNames.length)]];
      if (avg !== null) st.push([t('avgAge'), String(avg)]);
      $('lstats').innerHTML = st.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${v}</dd></div>`).join('');
      /* по населённым пунктам: лист «Места» или подсчёт по списку */
      const byPl = S.places.length ? S.places.map((p) => ({ name: p['Как в источнике'], hh: p['Дворов'], m: p['Душ м.'], f: p['Душ ж.'], s: p['Листы'] }))
        : plNames.map((n) => { const rr = rows.filter((r) => r.place === n); return { name: n, hh: new Set(rr.map((r) => r.hh)).size, m: rr.filter((r) => r.sex === 'М').length, f: rr.filter((r) => r.sex === 'Ж').length, s: '' }; });
      $('byplace-sum').textContent = `${t('byPlace')} (${byPl.length})`;
      const H = LANG === 'en' ? ['Place', 'Households', 'Men', 'Women', 'Folios'] : LANG === 'be' ? ['Месца', 'Двароў', 'Мужчын', 'Жанчын', 'Лісты'] : ['Место', 'Дворов', 'Мужчин', 'Женщин', 'Листы'];
      $('pl-head').innerHTML = `<tr><th>${esc(H[0])}</th><th class="num">${esc(H[1])}</th><th class="num">${esc(H[2])}</th><th class="num">${esc(H[3])}</th><th>${esc(H[4])}</th></tr>`;
      /* у каждого места списка — своя страница (из «Деревень прихода»), даже у ненайденного: там можно предложить название и точку */
      const PG = {}; ((data.sostav && data.sostav.places) || []).forEach((x) => { if (x.site) (x.asIs || '').split(';').forEach((a) => { PG[a.trim()] = x.site; }); });
      $('pl-body').innerHTML = byPl.map((p) => `<tr data-pl="${esc(p.name)}"><td>${esc(p.name)}${PG[p.name] ? ` <a class="pl-go" href="derevnja.html?v=${encodeURIComponent(PG[p.name])}" title="${esc(LANG === 'en' ? 'place page' : LANG === 'be' ? 'старонка месца' : 'страница места')}">→</a>` : ''}</td><td class="num">${esc(String(p.hh))}</td><td class="num">${esc(String(p.m))}</td><td class="num">${esc(String(p.f))}</td><td class="nowrap" style="font-size:12px;color:var(--muted)">${esc(p.s || '')}</td></tr>`).join('');
      $('lplace').innerHTML = `<option value="">${esc(t('allPlaces'))}</option>` + plNames.map((n) => `<option>${esc(n)}</option>`).join('');
      lpage = 0; drawList();
    }
    $('pl-body').addEventListener('click', (e) => { if (e.target.closest('a')) return; const tr = e.target.closest('tr'); if (!tr) return; $('lplace').value = tr.dataset.pl; lpage = 0; drawList(); $('lplace').scrollIntoView({ behavior: 'smooth', block: 'center' }); });
    $('lplace').addEventListener('change', () => { lpage = 0; drawList(); });
    let lt; $('lq').addEventListener('input', () => { clearTimeout(lt); lt = setTimeout(() => { lpage = 0; drawList(); }, 200); });
    function drawList() {
      const rows = sets[yr].rows, q = $('lq').value.trim(), pl = $('lplace').value;
      const match = q ? makeMatcher(q) : null;
      const all = rows.filter((r) => (!pl || r.place === pl) && (!match || match(r.words)));
      const cap = q && isGuest() && all.length > GUEST_N, list = cap ? all.slice(0, GUEST_N) : all;
      let per = 50; try { per = +(localStorage.getItem('janka-per') || 50); } catch (e) {}
      const size = per > 0 ? per : list.length || 1;
      const pages = Math.max(1, Math.ceil(list.length / size));
      if (lpage >= pages) lpage = pages - 1;
      const from = lpage * size;
      const cols = (LIST_COLS[LANG] || LIST_COLS.ru).slice();
      if (rows.length && rows[0].row['Имя (польск.)'] === undefined && rows[0].row['Фамилия (польск.)'] === undefined) cols[2] = LIST_NAME_RU[LANG] || LIST_NAME_RU.ru;
      $('lthead').innerHTML = `<tr>${cols.map((c) => `<th>${esc(c)}</th>`).join('')}</tr>`;
      let prevHH = null;
      $('ltbody').innerHTML = list.slice(from, from + size).map((r) => {
        const key = r.place + '|' + r.hh, first = key !== prevHH; prevHH = key;
        const sex = r.sex === 'М' ? (LANG === 'en' ? 'm' : 'м') : r.sex === 'Ж' ? (LANG === 'en' ? 'f' : 'ж') : '';
        return `<tr${first ? ' class="head1"' : ''}><td>${first ? `${esc(r.hh)}<span class="hhn">${esc(r.place)}</span>` : ''}</td><td class="raw">${esc(r.raw)}</td><td>${esc(r.pl)}${r.famNote ? ` <span class="fam-n">${esc(r.famNote)}</span>` : ''}${r.est ? `<span class="hhn">${esc(r.est)}</span>` : ''}</td><td>${esc(r.rel)}</td><td class="nowrap">${esc(r.age)}${sex ? ' ' + sex : ''}</td><td class="nowrap" style="font-size:12px;color:var(--muted)">${leafHtml(r.s)}${fixBtn(r.row, (data.lists.find((L) => L.year === yr) || {}).sheet, data.sheet)}</td></tr>`;
      }).join('') || `<tr><td colspan="6" class="empty">${esc(t('notFound'))}</td></tr>`;
      $('lmore').innerHTML = `<div class="pager">
        <label>${esc(t('perPage'))} <select id="lper">${[25, 50, 100, 200, 0].map((n) => `<option value="${n}"${n === per ? ' selected' : ''}>${n || esc(t('all'))}</option>`).join('')}</select></label>
        ${pages > 1 ? `<span class="pages"><button type="button" id="lpg-prev"${lpage === 0 ? ' disabled' : ''}>${esc(t('prev'))}</button><span>${esc(t('pageOf').replace('%', lpage + 1).replace('#', pages))}</span><button type="button" id="lpg-next"${lpage >= pages - 1 ? ' disabled' : ''}>${esc(t('next'))}</button></span>` : ''}</div>`;
      $('lper').addEventListener('change', (e) => { try { localStorage.setItem('janka-per', e.target.value); } catch (er) {} lpage = 0; drawList(); });
      const pv = $('lpg-prev'), nx = $('lpg-next');
      if (pv) pv.addEventListener('click', () => { lpage--; drawList(); });
      if (nx) nx.addEventListener('click', () => { lpage++; drawList(); });
      if (cap) $('lmore').innerHTML = guestNote(all.length);
      $('lcount').textContent = cap ? '' : list.length ? t('shown').replace('%', `${fmt(from + 1)}–${fmt(Math.min(from + size, list.length))}`).replace('#', fmt(list.length)) : '';
      const okN = rows.filter((r) => r.ok).length;
      if (okN && !cap) $('lcount').textContent += ' · ' + t('checkedN').replace('%', `${fmt(okN)} ${LANG === 'en' ? 'of' : LANG === 'be' ? 'з' : 'из'} ${fmt(rows.length)}`);
    }
    setYear();
  }

  /* записи */
  const recs = {};
  const PT = ptypes(data);   /* виды записей этого храма */
  await Promise.all(PT.map(async (tp) => {
    const rows = await loadRecords(data, tp);
    raw[tp] = rows;
    recs[tp] = rows.map((r) => { const s = shapeRow(tp, r); s.words = words([s.a, s.b, s.c, s.e].join(' ')); return s; });
  }));

  /* график по годам */
  const allYears = PT.flatMap((tp) => recs[tp].map((r) => parseInt(r.year, 10)).filter((y) => y > 1500));
  const y0 = Math.min(...allYears), y1 = Math.max(...allYears);
  const COLORS = { kreshchenija: '#2C6E7C', braki: '#C9A45C', pogrebenija: '#8C7F6E', obyski: '#7C6A8E' };
  const PL = { kreshchenija: ['крещение', 'крещения', 'крещений'], braki: ['брак', 'брака', 'браков'], pogrebenija: ['погребение', 'погребения', 'погребений'], obyski: ['обыск', 'обыска', 'обысков'] };
  const plural = (n, f) => { const a = n % 10, b = n % 100; return a === 1 && b !== 11 ? f[0] : a >= 2 && a <= 4 && (b < 12 || b > 14) ? f[1] : f[2]; };
  $('chart-sec').hidden = false;
  $('chart-title').textContent = t('byYear');
  const defaultRead = `${t('hover')}${data.chartNote ? ' · ' + pick(data.chartNote) : ''}`;
  $('readout').textContent = defaultRead;
  $('series').innerHTML = PT.map((tp) => {
    const counts = Array(y1 - y0 + 1).fill(0);
    recs[tp].forEach((r) => { const y = parseInt(r.year, 10); if (y >= y0) counts[y - y0]++; });
    const max = Math.max(1, ...counts);
    return `<div class="series"><span class="lab"><span>${esc(t(TYPE_KEY[tp]))}</span><b>${recs[tp].length.toLocaleString('ru-RU')}</b></span>
      <div class="bars" data-tp="${tp}">${counts.map((v, i) => `<span data-y="${y0 + i}" data-v="${v}"><i style="height:${v ? Math.max(4, Math.round(v / max * 100)) : 0}%;background:${COLORS[tp]}"></i></span>`).join('')}</div></div>`;
  }).join('');
  $('series').addEventListener('mouseover', (e) => {
    const s = e.target.closest('.bars span'); if (!s) return;
    const tp = s.parentElement.dataset.tp, v = +s.dataset.v;
    const word = LANG === 'ru' ? plural(v, PL[tp]) : t(TYPE_KEY[tp]);
    $('readout').textContent = `${s.dataset.y}${LANG === 'en' ? '' : ' ' + t('year')}: ${v} ${word}`;
    $('readout').classList.add('on');
  });
  $('series').addEventListener('mouseleave', () => { $('readout').textContent = defaultRead; $('readout').classList.remove('on'); });
  const step = (y1 - y0) > 40 ? 10 : (y1 - y0) > 12 ? 5 : 1;
  const ticks = []; for (let y = Math.ceil(y0 / step) * step; y <= y1; y += step) ticks.push(y);
  $('axis').innerHTML = ticks.map((y) => `<span style="left:${((y - y0 + 0.5) / (y1 - y0 + 1) * 100).toFixed(1)}%">${y}</span>`).join('');

  /* таблица записей */
  $('records-sec').hidden = false;
  $('rq').placeholder = t('searchPh'); $('rq-label').textContent = t('searchPh');
  let tab = PT.find((tp) => recs[tp].length) || PT[0]; let per = 50; let page = 0;   /* первая вкладка, где есть записи (у Белоруча — только браки) */
  try { per = +(localStorage.getItem('janka-per') || 50); } catch (e) {}
  $('tabs').innerHTML = PT.map((tp) => `<button type="button" role="tab" data-tp="${tp}" aria-selected="${tp === tab}">${esc(t(TYPE_KEY[tp]))}</button>`).join('');
  $('tabs').addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return;
    tab = b.dataset.tp; page = 0;
    $('tabs').querySelectorAll('button').forEach((x) => x.setAttribute('aria-selected', String(x === b)));
    drawTable();
  });
  $('yrs-label').textContent = t('yearsF');
  $('yfrom').placeholder = y0; $('yto').placeholder = y1;
  [$('yfrom'), $('yto')].forEach((el) => { el.min = y0; el.max = y1; });
  $('yclear').title = t('reset'); $('yclear').setAttribute('aria-label', t('reset'));
  const yearVal = (el) => { const v = parseInt(el.value, 10); return v >= 1000 && v <= 2100 ? v : null; };
  let ytimer;
  ['yfrom', 'yto'].forEach((id) => $(id).addEventListener('input', () => { clearTimeout(ytimer); ytimer = setTimeout(() => { page = 0; drawTable(); }, 300); }));
  $('yclear').addEventListener('click', () => { $('yfrom').value = ''; $('yto').value = ''; page = 0; drawTable(); });
  $('series').addEventListener('click', (e) => {
    const sp = e.target.closest('.bars span'); if (!sp) return;
    const y = +sp.dataset.y, tp = sp.parentElement.dataset.tp;
    const f = yearVal($('yfrom')), to = yearVal($('yto'));
    if (e.shiftKey && (f || to)) { $('yfrom').value = Math.min(f || y, to || y, y); $('yto').value = Math.max(f || y, to || y, y); }
    else { $('yfrom').value = y; $('yto').value = y; }
    tab = tp; $('tabs').querySelectorAll('button').forEach((x) => x.setAttribute('aria-selected', String(x.dataset.tp === tp)));
    page = 0; drawTable();
  });
  let timer; $('rq').addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(() => { page = 0; drawTable(); }, 200); });
  function drawTable() {
    const q = $('rq').value.trim();
    const match = q ? makeMatcher(q) : null;
    let a = yearVal($('yfrom')), b = yearVal($('yto'));
    if (a && b && a > b) [a, b] = [b, a];
    $('yclear').hidden = !a && !b;
    const inYears = (r) => { if (!a && !b) return true; const y = parseInt(r.year, 10); return y && (!a || y >= a) && (!b || y <= b); };
    const all = recs[tab].filter((r) => inYears(r) && (!match || match(r.words)));
    const cap = q && isGuest() && all.length > GUEST_N, list = cap ? all.slice(0, GUEST_N) : all;
    const cols = (COLS[tab][LANG] || COLS[tab].ru).slice();
    /* причина смерти — колонка есть только в некоторых книгах (Любоничи) */
    if (tab === 'pogrebenija' && recs[tab].some((r) => r.e)) cols[4] = { ru: 'Причина смерти', be: 'Прычына смерці', en: 'Cause of death' }[LANG] || 'Причина смерти';
    $('thead').innerHTML = `<tr>${cols.map((c) => `<th>${esc(c)}</th>`).join('')}</tr>`;
    const size = per > 0 ? per : list.length || 1;
    const pages = Math.max(1, Math.ceil(list.length / size));
    if (page >= pages) page = pages - 1;
    const from = page * size;
    const SHEET = SHEET_TABS[tab];
    $('tbody').innerHTML = list.slice(from, from + size).map((r) => `<tr${r.id ? ` data-id="${esc(r.id)}"` : ''}${r.id && r.id === recId ? ' class="hl"' : ''}><td class="nowrap">${esc(fmtDate(r.date))}</td><td>${esc(r.a)}</td><td>${esc(r.b)}</td><td>${esc(r.c)}</td><td>${esc(r.e)}</td><td class="nowrap" style="font-size:12px;color:var(--muted)">${leafHtml(r.s)}${fixBtn(r.row, SHEET, data.sheet)}</td></tr>`).join('') || `<tr><td colspan="6" class="empty">${esc(t('notFound'))}</td></tr>`;
    $('more').innerHTML = `<div class="pager">
      <label>${esc(t('perPage'))} <select id="per">${[25, 50, 100, 200, 0].map((n) => `<option value="${n}"${n === per ? ' selected' : ''}>${n || esc(t('all'))}</option>`).join('')}</select></label>
      ${pages > 1 ? `<span class="pages"><button type="button" id="pg-prev"${page === 0 ? ' disabled' : ''}>${esc(t('prev'))}</button><span>${esc(t('pageOf').replace('%', page + 1).replace('#', pages))}</span><button type="button" id="pg-next"${page >= pages - 1 ? ' disabled' : ''}>${esc(t('next'))}</button></span>` : ''}</div>`;
    $('per').addEventListener('change', (e) => { per = +e.target.value; page = 0; try { localStorage.setItem('janka-per', per); } catch (er) {} drawTable(); });
    const pv = $('pg-prev'), nx = $('pg-next');
    if (pv) pv.addEventListener('click', () => { page--; drawTable(); });
    if (nx) nx.addEventListener('click', () => { page++; drawTable(); });
    if (cap) $('more').innerHTML = guestNote(all.length);
    $('count').textContent = cap ? '' : list.length ? t('shown').replace('%', `${(from + 1).toLocaleString('ru-RU')}–${Math.min(from + size, list.length).toLocaleString('ru-RU')}`).replace('#', list.length.toLocaleString('ru-RU')) : '';
    const okN = recs[tab].filter((r) => r.ok).length;
    if (okN && !cap) $('count').textContent += ' · ' + t('checkedN').replace('%', `${okN.toLocaleString('ru-RU')} из ${recs[tab].length.toLocaleString('ru-RU')}`.replace(' из ', LANG === 'en' ? ' of ' : LANG === 'be' ? ' з ' : ' из '));
  }
  /* переход из поиска: prihod.html?p=…&rec=<ID> — открыть вкладку и страницу этой записи и подсветить её (решение автора 01.12.2026) */
  if (recId) {
    const tp = PT.find((x) => recs[x].some((r) => r.id === recId));
    if (tp) {
      tab = tp; $('tabs').querySelectorAll('button').forEach((x) => x.setAttribute('aria-selected', String(x.dataset.tp === tp)));
      const size = per > 0 ? per : recs[tp].length || 1; page = Math.floor(recs[tp].findIndex((r) => r.id === recId) / size);
    }
  }
  drawTable();
  if (recId) { const tr = document.querySelector(`#tbody tr[data-id="${CSS.escape(recId)}"]`); if (tr) setTimeout(() => tr.scrollIntoView({ block: 'center' }), 50); }
  document.addEventListener('janka-user', () => drawTable());
})();

/* «Индекс прислал» — под заголовком того документа, который человек прислал (решение автора 30.11.2026):
   sec: 'records' (метрики — над таблицей записей), 'lists' (под «Списки прихожан · год»), 'sostav' (ревизии — под «Деревни прихода»);
   без sec — метрики, если они есть, иначе списки, иначе «Деревни прихода» */
function placeSenders(data) {
  const all = data.senders || []; if (!all.length) return;
  const def = data.records && Object.keys(data.records).length ? 'records' : data.lists && data.lists.length ? 'lists' : 'sostav';
  const by = {}; all.forEach((x) => { const k = x.sec || def; (by[k] = by[k] || []).push(x); });
  const put = (k, html) => {
    if (k === 'records') { const r = document.getElementById('records-sec'); if (r) r.insertAdjacentHTML('afterbegin', html); }
    else { const h = document.querySelector(`#${k}-sec .lists-head`); if (h) h.insertAdjacentHTML('afterend', html); }
  };
  Object.keys(by).forEach((k) => put(k, senderLine(by[k]).replace('class="votchina sender"', 'class="votchina sender sender-doc"')));
}

