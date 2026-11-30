/* «Возный оглашает» (решение автора 30.11.2026): вести на главной — кто стал дедичем, калятаром, державцей, старостой,
   кто пожалован в сословие, какие документы прибыли (data/added.json), и вести, вписанные автором руками.
   Текст — в духе объявлений канцелярии ВКЛ (как привилей), английский — перевод. Данные — action «vesti» таблицы правок
   (лист «Вести»; см. tools/pravki-apps-script.gs). */
(function () {
  if (!document.getElementById('recent')) return;
  const L3 = (ru, be, en) => (LANG === 'be' ? be : LANG === 'en' ? en : ru);
  const MON = ['генваря', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентебря', 'октебря', 'ноября', 'декабря'];
  const MON_EN = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  const ord = (n) => n + (n % 10 === 1 && n !== 11 ? 'st' : n % 10 === 2 && n !== 12 ? 'nd' : n % 10 === 3 && n !== 13 ? 'rd' : 'th');
  const N = 8;   /* до восьми вестей; сколько влезет до нижней линии «Почему „Янка“» (решение автора 30.11.2026) */

  const day = (iso) => { const d = new Date(String(iso).slice(0, 10) + 'T12:00:00');
    return LANG === 'en' ? `The ${ord(d.getDate())} day of ${MON_EN[d.getMonth()]}` : `Месеца ${MON[d.getMonth()]}, ${d.getDate()} дня`; };
  const yer = (w) => (/[бвгджзклмнпрстфхцчшщ]$/i.test(w) ? w + 'ъ' : w);   /* старое письмо: твёрдый знак на конце */
  const list = (a, and) => (a.length < 2 ? a[0] : a.slice(0, -1).join(', ') + ` ${and} ` + a[a.length - 1]);

  async function names(keys) {
    const [V, P, U] = await Promise.all([loadJSON('data/villages.json').catch(() => []), loadJSON('data/places.json').catch(() => []), loadUezd().catch(() => ({ u: {}, w: {} }))]);
    const vm = Object.fromEntries(V.map((v) => [v.id, v.name])), pm = Object.fromEntries(P.map((p) => [p.id, p.name]));
    const om = keys.some((k) => k[0] === 'o') ? await osmNames(keys.filter((k) => k[0] === 'o')).catch(() => ({})) : {};
    const M = {};
    keys.forEach((l) => { const k = l[0], id = l.slice(2); const n = k === 'v' ? vm[id] : k === 'p' ? pm[id] : k === 'o' ? om[l] : k === 'w' ? (U.w || {})[id] : (U.u || {})[id]; if (n) M[l] = n; });
    return M;
  }
  const link = (k, label) => (k[0] === 'u' || k[0] === 'w' ? esc(label) : `<a href="${targetHref(k)}">${esc(label)}</a>`);

  /* весть о владениях: если в одной строке листа разные виды (первая выгрузка) — по предложению на вид */
  function landText(v, M) {
    const all = v.what.split(',').map((x) => x.trim()).filter((x) => M[x]); if (!all.length) return '';
    const by = {}; all.forEach((x) => { const k = x[0] === 'o' ? 'v' : x[0]; (by[k] = by[k] || []).push(x); });
    const order = ['u', 'w', 'p', 'v'].filter((k) => by[k]);
    return order.map((k, i) => landPart(v, M, by[k], i > 0)).join(' ');
  }
  function landPart(v, M, ks, more) {
    const f = v.sex === 'f', k = ks[0][0], one = ks.length === 1;
    const nm = (x) => (LANG === 'be' ? M[x].be || M[x].ru : LANG === 'en' ? M[x].en || M[x].ru : M[x].ru);
    const who = more ? L3(f ? 'Она же' : 'Онъ же', f ? 'Яна ж' : 'Ён жа', f ? 'She' : 'He') : `<b>${esc(v.name)}</b>`;
    if (LANG === 'en') {
      const items = list(ks.map((x) => link(x, nm(x))), 'and');
      if (k === 'p') return `${who} has been made kolator of ${one ? 'the church at ' : 'the churches at '}${items}.`;
      if (k === 'w') return `${who} has received ${items} to hold as dzierżawca.`;
      if (k === 'u') return `${who} has been made starosta of ${items}.`;
      return `${who} has received ${one ? 'the village of ' : 'the villages of '}${items} to hold as ${f ? 'dziedziczka' : 'dziedzic'}.`;
    }
    const took = f ? 'взяла' : 'взялъ', made = f ? 'учинена' : 'учиненъ';
    if (k === 'p') return `${who} ${made} ${f ? 'калятаркою' : 'калятаромъ'} ${one ? 'храма' : 'храмовъ'} ${list(ks.map((x) => link(x, nm(x))), 'и')}.`;
    if (k === 'w') return `${who} ${took} въ державу ${list(ks.map((x) => link(x, nm(x).replace(/ая(\s)/, 'ую$1'))), 'и')}.`;   /* «Дудичская волость» → «Дудичскую волость» */
    if (k === 'u') return `${who} ${made} старостою: ${list(ks.map((x) => link(x, nm(x))), 'и')}.`;
    return `${who} ${took} въ дедичное владенье ${one ? 'деревню' : 'деревни'} ${list(ks.map((x) => link(x, nm(x))), 'и')}.`;
  }
  function rankText(v) {
    const f = v.sex === 'f', who = `<b>${esc(v.name)}</b>`, r = v.what;
    if (LANG === 'en') return `${who} has been raised to the rank of ${r === 'староста' ? 'starosta' : r === 'державца' ? 'dzierżawca' : f ? 'szlachcianka (noblewoman)' : 'szlachcic (nobleman)'}.`;
    return `${who} ${f ? 'пожалована' : 'пожалованъ'} ${r === 'староста' ? 'въ старосты' : r === 'державца' ? 'въ державцы' : 'въ шляхетский станъ'}.`;
  }
  /* вести о документах — тем же видом, только крупнее; три подачи (VAR, выбирает автор) */
  const VAR = +(new URLSearchParams(location.search).get('vs') || 2);
  const numOf = (a) => { const m = String((a.code || {}).ru || '').match(/([\d\s ]+)\s+запис/); return m ? +m[1].replace(/\D/g, '') : 0; };
  const fmtN = (n) => n.toLocaleString(LANG === 'en' ? 'en-GB' : 'ru-RU');
  const souls = (a) => /список|ревиз|инвентар|перепис|визитац/i.test((a.title || {}).ru || '');
  const duszy = (n) => { const a = n % 10, b = n % 100; return a === 1 && b !== 11 ? 'душа' : a >= 2 && a <= 4 && (b < 12 || b > 14) ? 'души' : 'душъ'; };
  const zap = (n) => { const a = n % 10, b = n % 100; return a === 1 && b !== 11 ? 'запись' : a >= 2 && a <= 4 && (b < 12 || b > 14) ? 'записи' : 'записей'; };
  function docText(a, snd) {
    const t = `<a href="${esc(a.href)}"><b>${esc(pick(a.title))}</b></a>`, n = numOf(a), so = souls(a);
    const who = snd ? `<b>${esc(snd.name)}</b>` : '';
    const f = snd && snd.sex === 'f';
    if (LANG === 'en') {
      const cnt = n ? ` — ${fmtN(n)} ${so ? 'souls' : 'entries'}` : '';
      if (VAR === 1) return `Brought to the chancery and entered in the books: ${t}${cnt}.`;
      if (VAR === 3) return `${t}: ${n ? `${fmtN(n)} ${so ? 'souls written down' : 'entries written down'}` : 'entered in the books'}${who ? `, sent by ${who}` : ''}.`;
      return who ? `${who} has delivered to the chancery ${t}${cnt}.` : `Brought to the chancery: ${t}${cnt}.`;
    }
    const cnt = n ? ` — ${fmtN(n)} ${so ? duszy(n) : zap(n)}` : '';
    if (VAR === 1) return `Въ канцелярию привезено и до книгъ вписано: ${t}${cnt}.`;
    if (VAR === 3) return `${t}: ${n ? (so ? `переписано ${fmtN(n)} ${duszy(n)}` : `вписано ${fmtN(n)} ${zap(n)}`) : 'вписано до книгъ'}${who ? `, ${f ? 'прислала' : 'прислалъ'} ${who}` : ''}.`;
    return who ? `${who} ${f ? 'предоставила' : 'предоставилъ'} въ канцелярию: ${t}${cnt}.` : `Въ канцелярию привезено: ${t}${cnt}.`;
  }
  async function senderOf(a) {   /* кто прислал — из JSON прихода (senders) */
    if (!/^p:/.test(a.key || '')) return null;
    try { const j = await loadJSON(`data/parishes/${a.key.slice(2)}.json`); return (j.senders || [])[0] || null; } catch (e) { return null; }
  }

  (async () => {
    const tip = L3('Возный — служебный человек суда в Великом Княжестве Литовском: вручал позвы, вводил во владение имениями и оглашал решения. Здесь он оглашает, кто чем пожалован на сайте и какие документы прибыли.',
      'Возны — службовы чалавек суда ў Вялікім Княстве Літоўскім: уручаў позвы, уводзіў у валоданне маёнткамі і абвяшчаў рашэнні. Тут ён абвяшчае, хто чым пажалаваны на сайце і якія дакументы прыбылі.',
      'The woźny was a court officer in the Grand Duchy of Lithuania: he served summonses, put people in possession of estates and proclaimed decisions. Here he proclaims who has been granted what on the site and which documents have arrived.');
    for (let i = 0; i < 40 && !window.JANKA_EDITS; i++) await new Promise((r) => setTimeout(r, 100));   /* адрес скрипта — из firebase-config.js */
    const srv = window.JANKA_EDITS ? await fetch(window.JANKA_EDITS, { method: 'POST', headers: { 'Content-Type': 'text/plain;charset=utf-8' }, body: '{"action":"vesti"}' }).then((r) => r.json()).catch(() => null) : null;
    const added = await loadJSON('data/added.json').catch(() => []);
    const items = [];
    ((srv && srv.vesti) || []).forEach((v) => items.push({ date: v.date, v }));
    added.slice(0, N).forEach((a) => items.push({ date: String(a.date || ''), a }));
        const tm = (d) => Date.parse(d.length > 10 ? d : d + 'T12:00:00') || 0;   /* по времени: свежее сверху */
    items.sort((x, y) => tm(y.date) - tm(x.date));
    /* фильтр «все вести / только документы» (решение автора 30.11.2026); выбор помнится в браузере */
    const docsAll = added.slice(0, N).map((a) => ({ date: String(a.date || ''), a }));
    const pickTop = (only) => (only ? docsAll : items).slice(0, N);
    const keys = [...new Set(items.slice(0, N).filter((x) => x.v && x.v.kind === 'land').flatMap((x) => x.v.what.split(',').map((s) => s.trim())))];
    const uniq = [...new Set(items.slice(0, N).concat(docsAll).filter((x) => x.a))];
    const [M, sndList] = await Promise.all([keys.length ? names(keys) : {}, Promise.all(uniq.map((x) => senderOf(x.a)))]);
    const SND = new Map(uniq.map((x, i) => [x.a, sndList[i]]));
    /* дата — только у первой вести дня (решение автора 30.11.2026) */
    const render = (arr) => { let prev = ''; return arr.map((x) => { const d = x.date.slice(0, 10), h = li(x, d !== prev); if (h) prev = d; return h; }).filter(Boolean); };
    const li = (x, withDate) => {
      let t = '';
      if (x.a) t = docText(x.a, SND.get(x.a));
      else if (x.v.kind === 'land') t = landText(x.v, M);
      else if (x.v.kind === 'rank') t = rankText(x.v);
      else if (x.v.kind === 'text') t = esc(L3(x.v.ru, x.v.be || x.v.ru, x.v.en || x.v.ru));
      return t ? `<li class="vs${x.a ? ' vs-doc' : ''}${withDate ? ' vs-day' : ''}">${withDate ? `<time>${esc(day(x.date))}</time>` : ''}<p>${t}</p></li>` : '';
    };
    let only = false; try { only = localStorage.getItem('janka-vesti-docs') === '1'; } catch (e) {}
    const html = render(pickTop(only));
    if (!html.length) return;
    window.JankaVestiOwn = true;   /* колонку рисует возный — map.js её больше не трогает */
    const ul = document.getElementById('recent'); ul.innerHTML = html.join('');
    /* колонка вестей кончается по нижней линии «Почему „Янка“»: лишние вести снизу убираем (не меньше трёх) */
    const left = ul.closest('.recent').previousElementSibling;
    let cur = html;
    const fit = () => {
      ul.innerHTML = cur.join('');
      if (!left || ul.closest('.recent').offsetTop !== left.offsetTop) return;
      const bottom = (el) => el.getBoundingClientRect().bottom;
      ul.style.justifyContent = 'flex-start';
      while (ul.children.length > 3 && bottom(ul.lastElementChild) > bottom(left.lastElementChild) + 2) ul.lastElementChild.remove();
      ul.style.justifyContent = '';
    };
    fit(); let rz; window.addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(fit, 150); });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(fit);
    const h = document.getElementById('recent-title');
    if (h) {
      h.innerHTML = `<span class="tip" tabindex="0" data-tip="${esc(tip)}">${esc(L3('Возный', 'Возны', 'The woźny'))}</span> ${esc(L3('оглашает', 'абвяшчае', 'proclaims'))}`;
      const f = document.createElement('div'); f.className = 'vs-flt'; f.setAttribute('role', 'group');
      f.innerHTML = [[0, L3('все', 'усе', 'all')], [1, L3('документы', 'дакументы', 'documents')]]
        .map(([k, n]) => `<button type="button" data-d="${k}" aria-pressed="${!!k === only}">${esc(n)}</button>`).join('');
      const row = document.createElement('div'); row.className = 'vs-head'; h.replaceWith(row); row.append(h, f);
      f.addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return;
        only = b.dataset.d === '1'; try { localStorage.setItem('janka-vesti-docs', only ? '1' : '0'); } catch (x) {}
        f.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
        cur = render(pickTop(only)); fit(); });
    }
    document.dispatchEvent(new Event('janka-vesti'));
  })();
})();
