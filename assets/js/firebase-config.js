/* Настройки проекта Firebase для входа на сайт (Project settings → Your apps → Web → firebaseConfig).
   Эти значения не секретные: они всегда видны в браузере. Если поставить null — кнопки «Войти» не будет. */
window.JANKA_FB = {
  apiKey: 'AIzaSyCVMWVxnbK3tp2t93Sx1rJW3I_VGOvt8Po',
  authDomain: 'janka-9fc86.firebaseapp.com',
  projectId: 'janka-9fc86',
  storageBucket: 'janka-9fc86.firebasestorage.app',
  messagingSenderId: '53060991711',
  appId: '1:53060991711:web:8d254970069e9cb5d5c76a'
};

/* Куда уходят правки посетителей («Предложить правку»): веб-приложение Apps Script при таблице
   «Янка — правки посетителей» (код — tools/pravki-apps-script.gs). Пока пусто — кнопки ✎ нет. */
window.JANKA_EDITS = 'https://script.google.com/macros/s/AKfycbxjlZAr5gBDEcWeMQ2J6-wQykZGKn2IIVMnJ3w213ZMyX0sK89lCZlRIoLUihhwrA79/exec';

/* записи открыты всем (монеты пока не нужны для доступа); false — когда записи станут платными */
window.JANKA_OPEN = true;

/* Свой сервер записи (03.12.2026): тот же скрипт правок, письма и воспоминания — на api.jankaby.com.
   Пока переключение не сделано, сервер включается только у того, кто откроет сайт с ?zapis=server (запомнится в браузере;
   ?zapis=off — вернуть Google). Сервер сейчас в режиме пробы: всё записанное так уходит в копию базы, живые данные не меняются. */
(function () {
  let m = '';
  try { const q = new URLSearchParams(location.search).get('zapis'); if (q) localStorage.setItem('janka-zapis', q); m = localStorage.getItem('janka-zapis') || ''; } catch (e) {}
  if (m !== 'server') return;
  const me = document.currentScript && document.currentScript.src;
  window.JANKA_EDITS = 'https://api.jankaby.com/api/gas';
  window.JANKA_FS = me ? new URL('fs-server.js?v=20261203m', me).href : 'https://jankaby.com/assets/js/fs-server.js';
  document.addEventListener('DOMContentLoaded', () => {
    const b = document.createElement('div');
    b.textContent = 'Запись — свой сервер (проба: изменения уходят в копию базы). Вернуть Google: ?zapis=off';
    b.style.cssText = 'position:fixed;left:8px;bottom:8px;z-index:9999;background:#7a3b00;color:#fff;font:12px/1.4 sans-serif;padding:4px 8px;border-radius:4px;opacity:.9';
    document.body.appendChild(b);
  });
})();
