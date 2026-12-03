/* «Янка | Janka» — Apps Script после переезда на свой сервер (03.12.2026).
   Весь код правок, кошельков и доступа теперь работает на сервере https://api.jankaby.com (тот же файл
   tools/pravki-apps-script.gs). Этот скрипт только пересылает запросы старых страниц (у кого сайт ещё не обновился)
   на сервер и возвращает его ответ. В Google-таблицы он больше ничего не пишет — они остаются архивом.
   Вставить вместо всего Code.gs → Save → Deploy → Manage deployments → ✎ → Version: New version → Deploy. */
const SERVER = 'https://api.jankaby.com/api/gas';

function doPost(e) {
  try {
    const r = UrlFetchApp.fetch(SERVER, { method: 'post', contentType: 'text/plain;charset=utf-8', payload: e.postData.contents, muteHttpExceptions: true });
    return ContentService.createTextOutput(r.getContentText()).setMimeType(ContentService.MimeType.JSON);
  } catch (err) {
    return ContentService.createTextOutput(JSON.stringify({ ok: false, err: 'server', msg: 'Сервер сайта недоступен, попробуйте чуть позже.' })).setMimeType(ContentService.MimeType.JSON);
  }
}
function doGet() { return ContentService.createTextOutput('Янка | Janka: запись переехала на https://api.jankaby.com'); }
