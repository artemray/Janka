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

/* Куда уходят правки посетителей, кошельки, разбор, владения (действия бывшего Apps Script): свой сервер записи
   (с 03.12.2026 — тот же код tools/pravki-apps-script.gs, server/zapis/). Пока пусто — кнопки ✎ нет. */
window.JANKA_EDITS = 'https://api.jankaby.com/api/gas';
/* письма, воспоминания, права дедичей — со своего сервера вместо Firestore (те же правила); модуль — fs-server.js */
window.JANKA_FS = (function () { const me = document.currentScript && document.currentScript.src; return me ? new URL('fs-server.js?v=20261203m', me).href : 'https://jankaby.com/assets/js/fs-server.js'; })();

/* записи открыты всем (монеты пока не нужны для доступа); false — когда записи станут платными */
window.JANKA_OPEN = true;
