/* Страница «Конфиденциальность» (02.12.2026): что сайт хранит о посетителях и участниках.
   Ссылка нужна для экрана входа Google (Google Cloud → Branding → Application privacy policy link).
   Текст сверен с кодом: auth.js, koshyk.js, vosp.js, pisma.js, apps-script/Code.gs (лист «Люди», «Операции», правки). */
(function () {
  renderHeader('');
  renderFooter();
  const L3 = (ru, be, en) => (LANG === 'en' ? en : LANG === 'be' ? be : ru);
  const T = L3('Конфиденциальность', 'Канфідэнцыйнасць', 'Privacy');
  document.title = T + ' — Янка | Janka';
  const P = (ru, be, en) => `<p>${esc(L3(ru, be, en))}</p>`;
  const LI = (list) => `<ul>${list.map((x) => `<li>${esc(L3(...x))}</li>`).join('')}</ul>`;
  const sec = (h, body) => `<section class="r-sec"><h2>${esc(L3(...h))}</h2>${body}</section>`;

  document.getElementById('priv').insertAdjacentHTML('beforeend', `
  <h1 class="r-h1">${esc(T)}</h1>
  <p class="r-lead">${esc(L3(
    'Какие данные хранит сайт «Янка | Janka», зачем они нужны и как их удалить.',
    'Якія даныя захоўвае сайт «Янка | Janka», навошта яны патрэбныя і як іх выдаліць.',
    'What data the Janka website keeps, why it is needed and how to delete it.'))}</p>
  <p class="desc">${esc(L3('Обновлено 2 декабря 2026 г.', 'Абноўлена 2 снежня 2026 г.', 'Updated 2 December 2026.'))}</p>

  ${sec(['Без входа', 'Без уваходу', 'Without signing in'],
    P('Читать сайт, искать записи и скачивать таблицы можно без регистрации.',
      'Чытаць сайт, шукаць запісы і спампоўваць табліцы можна без рэгістрацыі.',
      'Reading the site, searching the records and downloading the tables need no account.') +
    LI([
      ['Посещения считает GoatCounter — без cookies, без имени и почты. Передаётся только адрес страницы (храм или место); поисковые запросы не передаются.',
        'Наведванні лічыць GoatCounter — без cookies, без імя і пошты. Перадаецца толькі адрас старонкі (храм ці месца); пошукавыя запыты не перадаюцца.',
        'Visits are counted by GoatCounter, without cookies, names or email addresses. Only the page address (a church or a place) is sent; search queries are not.'],
      ['Настройки — язык, число строк на странице и подобное — запоминаются в браузере (localStorage) и остаются на этом устройстве.',
        'Налады — мова, колькасць радкоў на старонцы і падобнае — запамінаюцца ў браўзеры (localStorage) і застаюцца на гэтай прыладзе.',
        'Settings such as the language or rows per page are kept in the browser (localStorage) and stay on that device.'],
      ['Сайт размещён на GitHub Pages, шрифты загружаются с Google Fonts. Эти службы, как любой веб-сервер, получают технические данные запроса (например, IP-адрес).',
        'Сайт размешчаны на GitHub Pages, шрыфты загружаюцца з Google Fonts. Гэтыя службы, як любы вэб-сервер, атрымліваюць тэхнічныя даныя запыту (напрыклад, IP-адрас).',
        'The site is hosted on GitHub Pages and loads fonts from Google Fonts. Like any web server, these services receive technical request data such as the IP address.'],
    ]))}

  ${sec(['Вход', 'Уваход', 'Signing in'],
    P('Вход через Google или по почте работает через Firebase Authentication (сервис Google). При входе через Google сайт получает только имя и адрес почты. Пароль при входе по почте хранит Firebase; сайту он не виден.',
      'Уваход праз Google ці па пошце працуе праз Firebase Authentication (сэрвіс Google). Пры ўваходзе праз Google сайт атрымлівае толькі імя і адрас пошты. Пароль пры ўваходзе па пошце захоўвае Firebase; сайту ён не бачны.',
      'Sign-in with Google or with email is handled by Firebase Authentication (a Google service). With Google sign-in the site receives only your name and email address. For email sign-in the password is kept by Firebase and is never visible to the site.'))}

  ${sec(['Что хранится об участнике', 'Што захоўваецца пра ўдзельніка', 'What is stored about a member'],
    LI([
      ['В Firebase: почта, имя, дата регистрации, выбранный портрет.',
        'У Firebase: пошта, імя, дата рэгістрацыі, абраны партрэт.',
        'In Firebase: email, name, sign-up date and the chosen portrait.'],
      ['В служебной таблице сайта (Google Sheets, доступ только у владельца сайта): идентификатор аккаунта, имя, почта, даты первого и последнего входа, пол (для окончаний слов), сословие, владения, тег, гроши и их история, предложенные правки и решения по ним.',
        'У службовай табліцы сайта (Google Sheets, доступ толькі ва ўладальніка сайта): ідэнтыфікатар акаўнта, імя, пошта, даты першага і апошняга ўваходу, пол (для канчаткаў слоў), саслоўе, уладанні, тэг, грошы і іх гісторыя, прапанаваныя праўкі і рашэнні па іх.',
        'In the site’s working spreadsheet (Google Sheets, accessible only to the site owner): account ID, name, email, first and last sign-in dates, gender (for word endings), estate, holdings, tag, grosze and their history, suggested corrections and decisions on them.'],
      ['В базе Firestore (Firebase): письма между участниками и воспоминания о местах.',
        'У базе Firestore (Firebase): лісты паміж удзельнікамі і ўспаміны пра месцы.',
        'In the Firestore database (Firebase): letters between members and memories of places.'],
    ]))}

  ${sec(['Что видно другим', 'Што бачна іншым', 'What others can see'],
    LI([
      ['Имя и тег — в вестях, у держателей мест, в рейтинге «Первые в Державе» и у получателя письма. От рейтинга можно отказаться на странице аккаунта.',
        'Імя і тэг — у вестках, ва ўладальнікаў месцаў, у рэйтынгу «Першыя ў Дзяржаве» і ў атрымальніка ліста. Ад рэйтынгу можна адмовіцца на старонцы акаўнта.',
        'Your name and tag appear in the news feed, among the holders of places, in the “First in the Realm” ranking and to the recipient of a letter. You can opt out of the ranking on the account page.'],
      ['Воспоминания публикуются с именем автора или без него — по выбору автора.',
        'Успаміны публікуюцца з імем аўтара ці без яго — на выбар аўтара.',
        'Memories are published with or without the author’s name, as the author chooses.'],
      ['Почта нигде на сайте не показывается.',
        'Пошта нідзе на сайце не паказваецца.',
        'Email addresses are never shown on the site.'],
    ]))}

  ${sec(['Для чего почта', 'Навошта пошта', 'What the email address is used for'],
    P('Почта нужна для входа и для уведомления о новом письме на сайте. Рассылок нет. Данные не продаются и не передаются третьим лицам; они хранятся только в названных выше сервисах.',
      'Пошта патрэбная для ўваходу і для апавяшчэння пра новы ліст на сайце. Рассылак няма. Даныя не прадаюцца і не перадаюцца трэцім асобам; яны захоўваюцца толькі ў названых вышэй сэрвісах.',
      'The email address is used for signing in and for notices about a new letter on the site. There are no newsletters. The data is not sold or shared with third parties; it is kept only in the services named above.'))}

  ${sec(['Удаление', 'Выдаленне', 'Deletion'],
    P('Аккаунт можно удалить в любой момент на странице аккаунта, подтвердив паролем (или повторным входом через Google). Удаляются вход в Firebase и почта — из всех служебных таблиц; снимаются тег, пол и владения, участник убирается из рейтинга. Имя в подписях заменяется на «Удалённый аккаунт».',
      'Акаўнт можна выдаліць у любы момант на старонцы акаўнта, пацвердзіўшы паролем (ці паўторным уваходам праз Google). Выдаляюцца ўваход у Firebase і пошта — з усіх службовых табліц; здымаюцца тэг, пол і ўладанні, удзельнік прыбіраецца з рэйтынгу. Імя ў подпісах замяняецца на «Выдалены акаўнт».',
      'The account can be deleted at any time on the account page, confirmed with the password (or by signing in with Google again). The Firebase sign-in and the email address are deleted, the latter from all working spreadsheets; the tag, gender and holdings are removed, and the member leaves the ranking. The name in credits is replaced with “Deleted account”.') +
    P('Присланные документы, принятые правки и воспоминания остаются на сайте с подписью «Удалённый аккаунт». Свои воспоминания можно удалить и целиком — на странице аккаунта, до удаления аккаунта. Письма, уже отправленные другим участникам, остаются у получателей.',
      'Дасланыя дакументы, прынятыя праўкі і ўспаміны застаюцца на сайце з подпісам «Выдалены акаўнт». Свае ўспаміны можна выдаліць і цалкам — на старонцы акаўнта, да выдалення акаўнта. Лісты, ужо адпраўленыя іншым удзельнікам, застаюцца ў атрымальнікаў.',
      'Submitted documents, accepted corrections and memories stay on the site, signed “Deleted account”. Your memories can also be deleted entirely on the account page before the account is deleted. Letters already sent to other members stay with their recipients.') +
    `<p><a href="akkaunt.html">${esc(L3('Страница аккаунта', 'Старонка акаўнта', 'Account page'))}</a></p>`)}
  `);
})();
