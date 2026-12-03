/* Страница «Правила» (01.12.2026): сословия, права, гроши — по спецификации автора (план, раздел 3а).
   SOON — пункты, которых ещё нет в коде сервера; пока true, у них значок «скоро». Когда сделано — убрать ключ. */
(function () {
  renderHeader('rules');
  renderFooter();
  const L3 = (ru, be, en) => (LANG === 'en' ? en : LANG === 'be' ? be : ru);
  const SOON = { share: false, check: false, appoint: false, kal20: false, derzChurch: false, kalName: false, empty: false, ai: false };
  const soon = (k) => (SOON[k] ? ` <span class="r-soon">${esc(L3('скоро', 'хутка', 'coming soon'))}</span>` : '');
  const coin = (n) => `<img class="r-coin" src="img/coins/grosz.webp" alt="" width="18" height="18">`.repeat(n || 1);
  document.title = t('rules') + ' — Янка | Janka';

  /* сословия: ava — картинка, land — что держит, free — где правит без проверки, n — 1 грош с каждых n чужих правок,
     pct — доля от дел на его земле, more — что ещё может */
  const R = [
    { id: 'k', ava: 'k-m2', name: L3('Крестьянин', 'Селянін', 'Peasant'), land: L3('с этого начинает каждый', 'з гэтага пачынае кожны', 'where everyone starts'),
      free: '', n: 0, pct: 0,
      more: [L3('Предлагает правки записей, названий и точек деревень, пишет воспоминания — всё идёт на проверку.', 'Прапануе праўкі запісаў, назваў і пунктаў вёсак, піша ўспаміны — усё ідзе на праверку.', 'Suggests corrections to records, village names and map points, and writes memories; everything goes to review.'),
        L3('За каждую принятую правку или воспоминание — 1 грош.', 'За кожную прынятую праўку ці ўспамін — 1 грош.', '1 grosz for every accepted correction or memory.')] },
    { id: 'd', ava: 's-m1', name: L3('Дедич', 'Дзедзіч', 'Dziedzic'), land: L3('деревня', 'вёска', 'a village'),
      free: L3('в своей деревне', 'у сваёй вёсцы', 'in their village'), n: 10, pct: 2, more: [] },
    { id: 'kal', ava: 's-f3', name: L3('Калятар', 'Калятар', 'Kolator'), land: L3('храм (калятаров может быть несколько)', 'храм (калятараў можа быць некалькі)', 'a church (it may have several kolators)'),
      free: L3('в своём храме', 'у сваім храме', 'in their church'), n: 20, nSoon: 'kal20', pct: 0.5,
      more: [L3('Добавляет и убирает деревни прихода.', 'Дадае і прыбірае вёскі парафіі.', 'Adds and removes the villages of the parish.'),
        L3('Ведёт страницу своего храма: меняет название и точку на карте.', 'Вядзе старонку свайго храма: мяняе назву і пункт на мапе.', 'Looks after their church’s page: changes its name and map location.')] },
    { id: 'w', ava: 's-m4', name: L3('Державца', 'Дзяржаўца', 'Dzierżawca'), land: L3('волость', 'воласць', 'a volost'),
      free: L3('во всей волости — деревни и храмы', 'ва ўсёй воласці — вёскі і храмы', 'in the whole volost, villages and churches'), freeSoon: 'derzChurch', n: 25, pct: 1,
      more: [L3('Добавляет и убирает деревни волости.', 'Дадае і прыбірае вёскі воласці.', 'Adds and removes the villages of the volost.')] },
    { id: 'st', ava: 'st-m1', name: L3('Староста', 'Стараста', 'Starosta'), land: L3('уезд', 'павет', 'a district'),
      free: L3('во всём уезде', 'ва ўсім павеце', 'in the whole district'), n: 50, pct: 0.5,
      more: [L3('Всё, что может державца, во всём уезде.', 'Усё, што можа дзяржаўца, ва ўсім павеце.', 'Everything a dzierżawca can do, across the district.'),
        L3('Распределяет деревни между волостями.', 'Размяркоўвае вёскі паміж валасцямі.', 'Assigns villages to volosts.'),
        L3('Назначает дедичей, калятаров и державцев в своём уезде.', 'Прызначае дзедзічаў, калятараў і дзяржаўцаў у сваім павеце.', 'Appoints dziedzics, kolators and dzierżawcas in their district.') + soon('appoint'),
        L3('Может быть дедичем и калятаром в своём уезде, но не державцей.', 'Можа быць дзедзічам і калятарам у сваім павеце, але не дзяржаўцам.', 'May also be a dziedzic or kolator in their district, but not a dzierżawca.')] },
    { id: 'gk', ava: 'gk-m1', name: L3('Великий князь', 'Вялікі князь', 'Grand Duke'), land: L3('весь сайт', 'увесь сайт', 'the whole site'),
      free: L3('везде', 'усюды', 'everywhere'), n: 100, pct: 0.1,   /* 0,1 % от всех присланных дел (решение автора 01.12.2026) */
      more: [L3('Может всё: раздаёт деревни, храмы, волости и уезды.', 'Можа ўсё: раздае вёскі, храмы, воласці і паветы.', 'Can do everything: grants villages, churches, volosts and districts.')] },
  ];
  const pctS = (p) => (LANG === 'en' ? String(p) : String(p).replace('.', ',')) + ' %';
  const perN = (n) => L3(`1 грош с каждых ${n} чужих правок`, `1 грош з кожных ${n} чужых правак`, `1 grosz per ${n} corrections by others`);

  const card = (r) => `<article class="r-card r-${r.id}">
    <img class="r-ava" src="img/ava/${r.ava}.webp" alt="" width="56" height="56" loading="lazy">
    <div class="r-body">
      <h3>${esc(r.name)}</h3>
      <p class="r-land">${esc(r.land)}</p>
      <dl>
        <dt>${esc(L3('Без проверки', 'Без праверкі', 'No review'))}</dt><dd>${r.free ? esc(r.free) + (r.freeSoon ? soon(r.freeSoon) : '') : '—'}</dd>
        <dt>${esc(L3('Доход с правок', 'Даход з правак', 'Income from edits'))}</dt><dd>${r.n ? `<span class="r-ratio">${coin()}<b>1</b> / ${r.n}</span>` + (r.nSoon ? soon(r.nSoon) : '') : '—'}</dd>
        <dt>${esc(L3('Доля от дел', 'Доля ад спраў', 'Share of documents'))}</dt><dd>${r.pct ? `<b>${pctS(r.pct)}</b>` + soon('share') : '—'}</dd>
      </dl>
      ${r.more.length ? `<div class="r-more"><button type="button" class="r-more-b" aria-expanded="false">${esc(L3('Что ещё может', 'Што яшчэ можа', 'What else'))} <span aria-hidden="true">▾</span></button><ul>${r.more.map((m) => `<li>${m}</li>`).join('')}</ul></div>` : ''}
    </div>
  </article>`;

  /* пример доли от дела: 600 грошей отправителю */
  const EX = 600, ex = R.filter((r) => r.pct && r.id !== 'kal' && r.id !== 'gk');   /* калятар получает только за дела по своему храму (уточнение автора 01.12.2026) */
  const exRows = ex.map((r) => { const g = Math.floor(EX * r.pct / 100); return `<div class="r-bar"><span class="r-bar-l">${esc(r.name)} · ${pctS(r.pct)}</span><span class="r-bar-t"><i style="width:${g / 12 * 100}%"></i></span><b>${g}</b></div>`; }).join('');

  const tick = '<span class="r-tick" aria-hidden="true">✓</span>';
  const el = document.getElementById('rules');
  el.insertAdjacentHTML('beforeend', `
  <h1 class="r-h1">${esc(t('rules'))}</h1>
  <p class="r-lead">${esc(L3('О проекте и о том, как он устроен: сословия, кто что может делать на сайте и за что начисляются гроши.', 'Пра праект і пра тое, як ён уладкаваны: саслоўі, хто што можа рабіць на сайце і за што налічваюцца грошы.', 'About the project and how it works: the estates, who can do what on the site and what earns grosze.'))}</p>

  <section class="r-sec r-why">
    <div>
      <h2>${esc(t('whyTitle'))}</h2>
      <p>${esc(t('why1'))}</p>
      <p>${esc(t('why2'))}</p>
      <p class="r-nums" id="r-nums"><span><b data-k="rec">…</b> ${esc(L3('записей в индексе', 'запісаў у індэксе', 'records indexed'))}</span><span><b data-k="ch">…</b> ${esc(L3('храмов', 'храмаў', 'churches'))}</span><span><b data-k="pl">…</b> ${esc(L3('мест на карте', 'месцаў на мапе', 'places on the map'))}</span><a href="index.html">${esc(L3('Открыть карту →', 'Адкрыць мапу →', 'Open the map →'))}</a></p>
    </div>
    <aside class="r-top" id="r-top" aria-label="${esc(L3('Первые в Державе', 'Першыя ў Дзяржаве', 'First in the Realm'))}">
      <h3>${esc(L3('Первые в Державе', 'Першыя ў Дзяржаве', 'First in the Realm'))}</h3>
      <div class="r-top-list">${esc(t('loading'))}</div>
    </aside>
  </section>

  <section class="r-sec">
    <h2>${esc(L3('Монеты', 'Манеты', 'Coins'))}</h2>
    <div class="r-coins">
      <div><img src="img/coins/grosz.webp" alt="" width="40" height="40"><b>${esc(L3('Грош', 'Грош', 'Grosz'))}</b><small>${esc(L3('медь, основная монета', 'медзь, асноўная манета', 'copper, the basic coin'))}</small></div>
      <div><img src="img/coins/zloty.webp" alt="" width="40" height="40"><b>${esc(L3('Злотый', 'Злоты', 'Złoty'))}</b><small>= 30 ${esc(L3('грошей', 'грошаў', 'grosze'))}</small></div>
      <div><img src="img/coins/taler.webp" alt="" width="40" height="40"><b>${esc(L3('Талер', 'Талер', 'Thaler'))}</b><small>= 8 ${esc(L3('злотых', 'злотых', 'złote'))} = 240 ${esc(L3('грошей', 'грошаў', 'grosze'))}</small></div>
    </div>
  </section>

  <section class="r-sec">
    <h2>${esc(L3('Как получить грош', 'Як атрымаць грош', 'How to earn a grosz'))}</h2>
    <p class="r-note">${esc(L3('Любому человеку — по 1 грошу за каждое из этих дел, когда его примут:', 'Любому чалавеку — па 1 грошу за кожную з гэтых спраў, калі яе прымуць:', 'Anyone gets 1 grosz for each of these once it is accepted:'))}</p>
    <ul class="r-earn">
      <li><span>${coin()}</span><span>${esc(L3('правка записи', 'праўка запісу', 'a correction to a record'))}<small class="r-sub">${esc(L3('вся запись целиком, сколько бы полей в ней ни исправили', 'увесь запіс цалкам, колькі б палёў у ім ні выправілі', 'the whole record, however many fields were corrected'))}</small></span></li>
      <li><span>${coin()}</span>${esc(L3('перенесённая точка деревни на карте', 'перанесены пункт вёскі на мапе', 'a village point moved on the map'))}</li>
      <li><span>${coin()}</span>${esc(L3('исправленное название деревни', 'выпраўленая назва вёскі', 'a corrected village name'))}</li>
      <li><span>${coin()}</span>${esc(L3('воспоминание', 'успамін', 'a memory'))}</li>
    </ul>
    <p class="r-note">${esc(L3('Гроши начисляются и за присланные документы, и за другую помощь проекту.', 'Грошы налічваюцца і за дасланыя дакументы, і за іншую дапамогу праекту.', 'Grosze are also given for documents sent in and for other help with the project.'))}</p>
  </section>

  <section class="r-sec">
    <h2>${esc(L3('Сословия', 'Саслоўі', 'Estates'))}</h2>
    <p class="r-note">${esc(L3('Деревню, храм, волость или уезд даёт великий князь (или староста в своём уезде). На своей земле держатель правит без проверки, разбирает чужие правки и получает доход. За её пределами у всех те же права, что у крестьянина.', 'Вёску, храм, воласць або павет дае вялікі князь (або стараста ў сваім павеце). На сваёй зямлі трымальнік правіць без праверкі, разбірае чужыя праўкі і атрымлівае даход. За яе межамі ва ўсіх тыя ж правы, што ў селяніна.', 'A village, church, volost or district is granted by the grand duke (or by a starosta within their district). On their own land a holder edits without review, handles other people’s corrections and receives income. Outside it, everyone has the same rights as a peasant.'))}</p>
    <div class="r-cards">${R.map(card).join('')}</div>
  </section>

  <section class="r-sec">
    <h2>${esc(L3('Доход с правок', 'Даход з правак', 'Income from corrections'))}</h2>
    <ul class="r-list">
      <li>${esc(L3('Считаются чужие правки на земле держателя, которые уже разобраны: и принятые, и отклонённые — работа сделана.', 'Лічацца чужыя праўкі на зямлі трымальніка, якія ўжо разабраныя: і прынятыя, і адхіленыя — праца зроблена.', 'Corrections by others on the holder’s land count once they have been handled, whether accepted or declined: the work was done.'))}</li>
      <li>${esc(L3('Разобрать правку может любой, кто держит это место. Доход получают все держатели: если староста разобрал 10 правок в деревне дедича, дедич всё равно получает свой грош, а державца и староста — свою долю.', 'Разабраць праўку можа любы, хто трымае гэтае месца. Даход атрымліваюць усе трымальнікі: калі стараста разабраў 10 правак у вёсцы дзедзіча, дзедзіч усё роўна атрымлівае свой грош, а дзяржаўца і стараста — сваю долю.', 'Any holder of the place may handle a correction. All holders receive income regardless of who handled it: if the starosta handles 10 corrections in a dziedzic’s village, the dziedzic still gets their grosz, and the dzierżawca and starosta get their share.'))}</li>
      <li>${esc(L3('Свои правки дохода не дают.', 'Свае праўкі даходу не даюць.', 'Your own corrections bring no income.'))}</li>
      <li>${esc(L3('Исключение — записи ИИ-индексации: за свою правку в них держатель получает 1 грош.', 'Выключэнне — запісы ШІ-індэксацыі: за сваю праўку ў іх трымальнік атрымлівае 1 грош.', 'The exception is AI-indexed records: a holder gets 1 grosz for their own correction there.'))}${soon('ai')}</li>
    </ul>
  </section>

  <section class="r-sec">
    <h2>${esc(L3('Доля от присланных дел', 'Доля ад дасланых спраў', 'Share of documents sent in'))}${soon('share')}</h2>
    <p class="r-note">${esc(L3('Когда кто-то присылает дело (документ) по земле держателя, держатель получает долю от суммы, которую за это дело получил отправитель. Своё дело доли не даёт. Великий князь получает 0,1 % от каждого присланного дела, где бы оно ни было. Доля округляется вниз до гроша; остаток копится и выплачивается, когда наберётся целый грош.', 'Калі нехта дасылае справу (дакумент) па зямлі трымальніка, трымальнік атрымлівае долю ад сумы, якую за гэтую справу атрымаў адпраўнік. Сваёй справы доля не дае. Вялікі князь атрымлівае 0,1 % ад кожнай дасланай справы, дзе б яна ні была. Доля акругляецца ўніз да граша; рэшта збіраецца і выплачваецца, калі набярэцца цэлы грош.', 'When someone sends in a document about a holder’s land, the holder gets a share of the amount the sender received for it. Your own documents bring no share. The Grand Duke gets 0.1% of every document sent in, wherever it is. The share is rounded down to a whole grosz; the remainder accumulates and is paid out once it makes a whole grosz.'))}</p>
    <div class="r-example">
      <p><b>${esc(L3('Пример', 'Прыклад', 'Example'))}:</b> ${esc(L3(`отправитель получил за дело по деревне ${EX} грошей. Держатели этой деревни получают:`, `адпраўнік атрымаў за справу па вёсцы ${EX} грошаў. Трымальнікі гэтай вёскі атрымліваюць:`, `the sender received ${EX} grosze for a document about a village. The holders of that village receive:`))}</p>
      ${exRows}
      <p class="r-ex2">${esc(L3(`Калятар получает долю только за дела по своему храму (метрики, списки прихожан): 0,5 % — ${Math.floor(EX * 0.005)} гроша с ${EX}. За дела по деревням прихода ему доли нет.`, `Калятар атрымлівае долю толькі за справы па сваім храме (метрыкі, спісы парафіян): 0,5 % — ${Math.floor(EX * 0.005)} грошы з ${EX}. За справы па вёсках парафіі яму долі няма.`, `A kolator gets a share only for documents about their own church (registers, parish lists): 0.5 % — ${Math.floor(EX * 0.005)} grosze of ${EX}. Documents about the parish villages give them no share.`))}</p>
    </div>
  </section>

  <section class="r-sec">
    <h2>${esc(L3('Сверенные записи', 'Звераныя запісы', 'Verified records'))} ${tick}${soon('check')}</h2>
    <p class="r-note">${esc(L3('Запись с галочкой уже сверена со сканом. Если в ней всё же нашлась ошибка:', 'Запіс з птушкай ужо звераны са сканам. Калі ў ім усё ж знайшлася памылка:', 'A record with a tick has already been checked against the scan. If a mistake is still found in it:'))}</p>
    <div class="r-check">
      <div><b class="r-plus">+1</b><span>${esc(L3('тот, кто её заметил, получает грош, когда правку примут;', 'той, хто яе заўважыў, атрымлівае грош, калі праўку прымуць;', 'whoever spotted it gets a grosz once the correction is accepted;'))}</span></div>
      <div><b class="r-minus">−1</b><span>${esc(L3('тот, чья прежняя правка этого поля была принята, теряет грош;', 'той, чыя ранейшая праўка гэтага поля была прынятая, губляе грош;', 'whoever’s earlier accepted correction of that field loses a grosz;'))}</span></div>
      <div><b class="r-zero">0</b><span>${esc(L3('повторная правка того же человека и доход держателей — без грошей.', 'паўторная праўка таго ж чалавека і даход трымальнікаў — без грошаў.', 'a repeat correction by the same person, and holders’ income, bring nothing.'))}</span></div>
    </div>
  </section>

  <section class="r-sec">
    <h2>${esc(L3('Деревни: добавить и убрать', 'Вёскі: дадаць і прыбраць', 'Villages: adding and removing'))}</h2>
    <ul class="r-list">
      <li>${esc(L3('Добавлять и убирать деревни могут калятар (в приходе), державца (в волости), староста (в уезде) и великий князь.', 'Дадаваць і прыбіраць вёскі могуць калятар (у парафіі), дзяржаўца (у воласці), стараста (у павеце) і вялікі князь.', 'Villages can be added and removed by a kolator (in the parish), a dzierżawca (in the volost), a starosta (in the district) and the grand duke.'))}</li>
      <li>${esc(L3('Убрать деревню из волости можно, только если она пуста: у неё нет дедича, записей, воспоминаний и упоминаний в документах. Перенести в другую волость можно всегда.', 'Прыбраць вёску з воласці можна, толькі калі яна пустая: у яе няма дзедзіча, запісаў, успамінаў і згадак у дакументах. Перанесці ў іншую воласць можна заўсёды.', 'A village can be removed from a volost only if it is empty: no dziedzic, records, memories or mentions in documents. Moving it to another volost is always allowed.'))}${soon('empty')}</li>
      <li>${esc(L3('Ту же деревню в той же точке второй раз добавить нельзя: сервер откажет, если деревня с тем же названием уже стоит ближе 300 м.', 'Тую ж вёску ў тым жа пункце другі раз дадаць нельга: сервер адмовіць, калі вёска з той жа назвай ужо стаіць бліжэй за 300 м.', 'The same village cannot be added twice at the same point: the server refuses if a village with the same name already stands within 300 m.'))}${soon('empty')}</li>
    </ul>
  </section>

  <section class="r-sec">
    <h2>${esc(L3('Всё вместе', 'Усё разам', 'At a glance'))}</h2>
    <div class="tablebox r-tbl"><table>
      <thead><tr><th>${esc(L3('Сословие', 'Саслоўе', 'Estate'))}</th><th>${esc(L3('Держит', 'Трымае', 'Holds'))}</th><th>${esc(L3('Без проверки', 'Без праверкі', 'No review'))}</th><th>${esc(L3('Доход с правок', 'Даход з правак', 'Income from edits'))}</th><th>${esc(L3('Доля от дел', 'Доля ад спраў', 'Share of documents'))}</th></tr></thead>
      <tbody>${R.map((r) => `<tr><td><b>${esc(r.name)}</b></td><td>${esc(r.id === 'k' ? '—' : r.land.replace(/ \(.*\)$/, ''))}</td><td>${esc(r.free || '—')}</td><td>${r.n ? esc(perN(r.n)) : '—'}</td><td>${r.pct ? pctS(r.pct) : '—'}</td></tr>`).join('')}</tbody>
    </table></div>
  </section>

  <p class="r-lost"><button type="button" class="linkbtn" id="r-lost">${esc(L3('Ничего не понятно', 'Нічога незразумела', 'None of this makes sense'))}</button></p>`);
  /* «Ничего не понятно» (замысел автора 01.12.2026): шуточная ачивка «Ничего ты не знаешь, Ян из Снова» (флажок в localStorage, nagrady.js)
     и окно с двумя простыми делами — воспоминание о своей деревне или прислать документы */
  /* порядок (решение автора 01.12.2026): сначала окно достижения, потом выбор из двух дел; дела ведут в аккаунт:
     akkaunt.html#add-memory — окно «Добавить воспоминание» (vosp.js), #add-docs — письмо Янке о документах (koshyk.js) */
  document.getElementById('r-lost').addEventListener('click', () => {
    let fresh = false;
    try { const f = JSON.parse(localStorage.getItem('janka-flags') || '[]'); if (f.indexOf('confused') < 0) { fresh = true; f.push('confused'); localStorage.setItem('janka-flags', JSON.stringify(f)); } } catch (e) {}
    const signed = !!window.JankaUser;
    if (signed && fresh) { document.dispatchEvent(new CustomEvent('janka-flag')); setTimeout(choice, 3800); } else choice();
  });
  function choice() {
    document.querySelectorAll('.ach-pop').forEach((p) => p.remove());
    let d = document.getElementById('lost-dlg');
    if (!d) { d = document.createElement('dialog'); d.id = 'lost-dlg'; d.className = 'acct-dlg mem-dlg r-lost-dlg'; document.body.appendChild(d); }
    const signed = !!window.JankaUser;
    d.innerHTML = `<button type="button" class="al-x" aria-label="${esc(L3('Закрыть', 'Закрыць', 'Close'))}">×</button>
      <h2>${esc(L3('Зима близко', 'Зіма блізка', 'Winter is coming'))}</h2>
      <p class="mem-lead">${esc(L3('…а Статут можно и не читать. Начните с одного из двух простых дел:', '…а Статут можна і не чытаць. Пачніце з адной з дзвюх простых спраў:', '…and you don’t have to read the Statute. Start with one of two simple things:'))}</p>
      <div class="r-lost-go">
        <a class="r-lost-b" href="akkaunt.html#add-memory"><b>${esc(L3('Добавить воспоминание', 'Дадаць успамін', 'Add a memory'))}</b><span>${esc(L3('Расскажите о своей деревне, о людях и семьях.', 'Раскажыце пра сваю вёску, пра людзей і сем’і.', 'Tell the story of your village, its people and families.'))}</span></a>
        <a class="r-lost-b" href="akkaunt.html#add-docs"><b>${esc(L3('Прислать документы', 'Даслаць дакументы', 'Send documents'))}</b><span>${esc(L3('Если у вас есть сканы метрик, ревизий или семейные бумаги — пока через письмо Янке.', 'Калі ў вас ёсць сканы метрык, рэвізій або сямейныя паперы — пакуль праз ліст Янку.', 'If you have scans of registers, revisions or family papers, for now by a letter to Janka.'))}</span></a>
      </div>
      ${signed ? '' : `<p class="mem-none">${esc(L3('Войдите на сайт — и за эту кнопку вас будет ждать небольшое достижение.', 'Увайдзіце на сайт — і за гэтую кнопку вас будзе чакаць невялікае дасягненне.', 'Sign in, and a small achievement will be waiting for you for this button.'))}</p>`}`;
    d.querySelector('.al-x').onclick = () => d.close();
    d.showModal();
  }
  /* «Янка в цифрах» — записи из data/schetchik.json, как счётчик на главной (map.js); без файла — по местам */
  Promise.all([loadJSON('data/places.json'), loadJSON('data/villages.json').catch(() => []), loadJSON('data/schetchik.json').catch(() => null)]).then(([places, villages, sch]) => {
    const rec = (sch && sch.total) || places.reduce((s, p) => s + (p.stats ? Object.values(p.stats).reduce((a, b) => a + b, 0) : 0) + [].concat(p.listStats || []).reduce((a, l) => a + (l.people || 0), 0), 0)
      + villages.reduce((s, v) => s + (v.revisions || []).reduce((a, r) => a + (r.state === 'indexed' && !r.dup ? r.n || (r.m || 0) + (r.f || 0) : 0), 0), 0);
    const fmt = (n) => n.toLocaleString(LANG === 'en' ? 'en-US' : 'ru-RU').replace(/\s/g, '\u00a0');
    const set = { rec, ch: places.length, pl: villages.length };
    document.querySelectorAll('#r-nums [data-k]').forEach((b) => { b.textContent = fmt(set[b.dataset.k]); });
  }).catch(() => { const n = document.getElementById('r-nums'); if (n) n.hidden = true; });
  /* «Первые в Янке» (замысел автора 01.12.2026): самый богатый, больше всего новых записей (строки присланных документов), больше всего правок —
     без чисел, человек в полном статусе. Сервер: action rating (имя — первое слово; великий князь не участвует). */
  const andJoin = (a) => (a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + L3(' и ', ' і ', ' and ') + a[a.length - 1]);
  async function landNames(lands) {
    const N = {};
    try { const U = await loadUezd(); Object.entries(U.u).forEach(([k, n]) => { N['u:' + k] = n; }); Object.entries(U.w || {}).forEach(([k, n]) => { N['w:' + k] = n; }); } catch (e) {}
    try { const [p, v] = await Promise.all([loadJSON('data/places.json'), loadJSON('data/villages.json')]); p.forEach((x) => { N['p:' + x.id] = x.name; }); v.forEach((x) => { N['v:' + x.id] = x.name; }); } catch (e) {}
    try { Object.assign(N, await osmNames(lands)); } catch (e) {}
    return (w) => { const n = N[w]; return n ? pick(n) : ''; };
  }
  /* полный статус (решение автора 01.12.2026): уезд и волость — прилагательным в роде человека, без слов «уезд»/«волость»
     («староста Вилейская», «державца Обчугский»); храмы и деревни — в родительном падеже («дедичка Довгелишек, Пухишек и Зупынишек»).
     Если по правилам не склоняется — название как есть. */
  /* прилагательное от «Вилейский уезд» / «Обчугская волость» в роде человека: f — женский */
  const adj = (name, lang, f) => {
    const w = String(name || '').trim().replace(/\s+(уезд|волость|павет|воласць)$/i, '');
    if (!w || /\s/.test(w)) return null;
    if (lang === 'be') {
      if (f) { if (/(с|ц)кі$/.test(w)) return w.replace(/кі$/, 'кая'); if (/ая$/.test(w)) return w; if (/ы$/.test(w)) return w.replace(/ы$/, 'ая'); return null; }
      if (/(с|ц)кая$/.test(w)) return w.replace(/кая$/, 'кі'); if (/ая$/.test(w)) return w.replace(/ая$/, 'ы'); if (/(кі|ы)$/.test(w)) return w; return null;
    }
    if (f) { if (/(ий|ый|ой)$/.test(w)) return w.replace(/(ий|ый|ой)$/, 'ая'); if (/ая$/.test(w)) return w; return null; }
    if (/([кгхжшчщ])ая$/.test(w)) return w.replace(/ая$/, 'ий'); if (/ая$/.test(w)) return w.replace(/ая$/, 'ый'); if (/(ий|ый|ой)$/.test(w)) return w; return null;
  };
  /* родительный падеж названия деревни или храма (ru/be): «дедич Довгелишек и Пухишек». Правила для частых окончаний;
     если не подошло (беглая гласная, несколько слов) — название как есть */
  const gen = (name, lang) => {
    const n = String(name || '').trim();
    /* два слова «прилагательное + существительное»: «Великое Село» → «Великого Села», «Вялікае Сяло» → «Вялікага Сяла» */
    const two = /^(\S+)\s+(\S+)$/.exec(n);
    if (two) {
      const A = lang === 'be' ? [[/ае$/, 'ага'], [/ая$/, 'ай'], [/(і|ы)$/, 'ага'], [/(ія|ыя)$/, 'іх']]
        : [[/ое$/, 'ого'], [/ее$/, 'его'], [/ая$/, 'ой'], [/яя$/, 'ей'], [/([кгх])ий$/, '$1ого'], [/ий$/, 'его'], [/(ый|ой)$/, 'ого'], [/(ие|ые)$/, 'их']];
      const hit = A.find(([re]) => re.test(two[1])), g2 = gen(two[2], lang);
      return hit && g2 ? two[1].replace(hit[0], hit[1]) + ' ' + g2 : null;
    }
    if (!n || /[\s,()«»-]/.test(n) || /(ок|ец|ак|ёк)$/.test(n)) return null;
    const R = lang === 'be' ? [
      [/ічы$/, 'ічаў'], [/([шжч])кі$/, '$1ак'], [/укі$/, 'ук'], [/([аіыя])кі$/, '$1каў'], [/кі$/, 'ак'],
      [/цы$/, 'цаў'], [/([ая])ны$/, '$1н'], [/ары$/, 'араў'],
      [/(шчын|зн)а$/, '$1ы'], [/(ава|ева|іна|ына|ішча|ышча)$/, '$1'], [/ае$/, 'ага'], [/([гкх])а$/, '$1і'], [/а$/, 'ы'],
      [/ўе$/, 'ўя'], [/ў$/, 'ва'], [/([бвдзлмнпрстф])ы$/, '$1аў'], [/о$/, 'а'], [/([бвгдзклмнпрстфхцчшж])$/, '$1а'],
    ] : [
      [/ичи$/, 'ичей'], [/([шжч])ки$/, '$1ек'], [/уки$/, 'ук'], [/([аия])ки$/, '$1ков'], [/ьки$/, 'ек'], [/ки$/, 'ок'],
      [/([аеоуя])вцы$/, '$1вцев'], [/нцы$/, 'нцев'], [/ицы$/, 'иц'], [/([ая])ны$/, '$1н'], [/ары$/, 'ар'],
      [/(ов|ев|ин|ын)о$/, '$1а'], [/ище$/, 'ища'], [/ое$/, 'ого'], [/ье$/, 'ья'],
      [/([бвдзлмнпрстф])ы$/, '$1ов'], [/о$/, 'а'],
      [/([гкхжшчщ])а$/, '$1и'], [/ца$/, 'цы'], [/а$/, 'ы'], [/я$/, 'и'], [/([бвгдзклмнпрстфхцчшщж])$/, '$1а'],
    ];
    for (const [re, to] of R) if (re.test(n)) return n.replace(re, to);
    return null;
  };
  const status = (P, nm) => {
    const ls = P.lands || [], f = P.sex === 'f', by = (c) => ls.filter((x) => c.includes(x[0])).map(nm).filter(Boolean);
    const lang = LANG === 'be' ? 'be' : 'ru';
    const role = (title, names, isAdj) => {
      if (!names.length) return '';
      if (LANG === 'en') return `${title} of ${names.length > 4 ? names.slice(0, 3).join(', ') + ` and ${names.length - 3} more` : andJoin(names)}`;
      const g = names.map((x) => (isAdj ? adj(x, lang, f) : gen(x, lang)));
      const d = g.every(Boolean) ? g : names;   /* не склоняется хоть одно — вся строка в именительном, без смешения (01.12.2026) */
      /* длинный список — первые три и «ещё N» */
      return `${title} ${d.length > 4 ? d.slice(0, 3).join(', ') + L3(` и ещё ${d.length - 3}`, ` і яшчэ ${d.length - 3}`, ` and ${d.length - 3} more`) : andJoin(d)}`;
    };
    const parts = [
      role(rankName('староста', P.sex), by('u'), true),
      role(rankName('державца', P.sex), by('w'), true),
      role(kalName(P.sex).toLowerCase(), by('p')),
      role(f ? L3('дедичка', 'дзедзічка', 'dziedziczka') : L3('дедич', 'дзедзіч', 'dziedzic'), by('vo')),
    ].filter(Boolean);
    if (!parts.length) parts.push(rankName(P.rank || 'крестьянин', P.sex));
    return parts.join(LANG === 'en' ? '; ' : ', ');
  };
  const AV = { 'крестьянин': 'k', 'шляхтич': 's', 'державца': 's', 'староста': 'st' };
  const CAT = [['rich', (f) => (f ? L3('Самая богатая', 'Самая багатая', 'The wealthiest') : L3('Самый богатый', 'Самы багаты', 'The wealthiest'))], ['fresh', L3('Больше всего новых записей', 'Больш за ўсё новых запісаў', 'Most new records')], ['edits', L3('Больше всего правок', 'Больш за ўсё правак', 'Most corrections')], ['lands', L3('Больше всего дедичных владений', 'Больш за ўсё дзедзічных уладанняў', 'Most villages held')]];   /* порядок — решение автора 01.12.2026 */
  /* «Что ещё может» — всплывающий список: по наведению (компьютер) и по нажатию (телефон) (решение автора 01.12.2026) */
  document.addEventListener('click', (e) => {
    const b = e.target.closest('.r-more-b');
    document.querySelectorAll('.r-more.open').forEach((m) => { if (!b || m !== b.parentNode) { m.classList.remove('open'); m.firstElementChild.setAttribute('aria-expanded', 'false'); } });
    if (b) { const on = b.parentNode.classList.toggle('open'); b.setAttribute('aria-expanded', on ? 'true' : 'false'); }
  });
  /* титулы в «Первых в Державе» — не больше двух строк (решение автора 03.12.2026): лишнее с конца убирается, в конце «и др.» */
  function fitTitles(box) {
    const etc = L3(' и др.', ' і інш.', ' etc.');
    box.querySelectorAll('.r-top-it span[data-full]').forEach((el) => {
      el.textContent = el.dataset.full;
      const lh = parseFloat(getComputedStyle(el).lineHeight) || 13, max = lh * 2 + 2;
      if (el.scrollHeight <= max) return;
      let toks = el.dataset.full.split(/(?=, |; )/);
      while (toks.length > 1 && el.scrollHeight > max) {
        toks = toks.slice(0, -1);
        const last = toks.length - 1;
        toks[last] = toks[last].replace(/ (и ещё|і яшчэ|and) \d+( more)?$/, '');
        el.textContent = toks.join('') + etc;
      }
    });
  }
  async function loadRating() {
    const box = document.getElementById('r-top'); if (!box) return;
    try {
      for (let i = 0; i < 30 && !window.JANKA_EDITS; i++) await new Promise((r) => setTimeout(r, 100));
      const ac = new AbortController(), tm = setTimeout(() => ac.abort(), 60000);   /* сервер не ответил за минуту — блок прячется, а не висит на «Загрузка…» */
      const r = await (await fetch(window.JANKA_EDITS, { method: 'POST', headers: { 'Content-Type': 'text/plain;charset=utf-8' }, body: '{"action":"rating"}', signal: ac.signal })).json();
      clearTimeout(tm);
      if (r && !r.ok) console.warn('rating:', r.err, r.msg || '');
      if (!r || !r.ok) throw 0;
      const got = CAT.filter(([k]) => r[k]);
      if (!got.length) throw 0;
      const nm = await landNames(got.flatMap(([k]) => r[k].lands || []));
      box.querySelector('.r-top-list').innerHTML = got.map(([k, title]) => { const P = r[k], sx = P.sex === 'f' ? 'f' : 'm';
        return `<div class="r-top-it"><img src="img/ava/${AV[P.rank] || 'k'}-${sx}1.webp" alt="" width="52" height="52" loading="lazy"><div><small>${esc(typeof title === 'function' ? title(P.sex === 'f') : title)}</small>${P.uid ? `<span class="ded" tabindex="0" data-person="${esc(P.uid)}" data-keep="1"><b>${esc(P.name)}</b><span class="ded-card" role="tooltip"><span class="ded-h"><b>${esc(P.name)}</b></span></span></span>` : `<b>${esc(P.name)}</b>`}<span data-full="${esc(status(P, nm))}">${esc(status(P, nm))}</span></div></div>`; }).join('');
      fitTitles(box);
      (function cl(n) { if (window.JankaPersonClouds) window.JankaPersonClouds(box); else if (n < 40) setTimeout(() => cl(n + 1), 250); })(0);   /* облачко человека, как у держателей (03.12.2026) */ if (!window.__rTopRz) { window.__rTopRz = 1; let t; window.addEventListener('resize', () => { clearTimeout(t); t = setTimeout(() => fitTitles(box), 150); }); }
    } catch (e) { box.hidden = true; }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', loadRating); else setTimeout(loadRating, 0);
})();
