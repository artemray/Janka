#!/usr/bin/env bash
# Ночная копия Google-таблиц сайта: каждая таблица из tablicy.txt скачивается целиком (xlsx, все листы)
# через общий доступ «читатель по ссылке» в /srv/janka/backup/tablicy/<дата>/. Хранятся последние 60 дней.
# Таблица, которая не скачалась (нет общего доступа, удалена), попадает в отчёт — сама копия не прерывается.
set -uo pipefail
DIR=/srv/janka/backup/tablicy/$(date -u +%F)
LIST="$(dirname "$0")/tablicy.txt"
mkdir -p "$DIR"
ok=0; bad=0; : > "$DIR/otchet.txt"
while read -r id; do
  [ -z "$id" ] && continue
  f="$DIR/$id.xlsx"
  code=$(curl -sL --max-time 300 -o "$f" -w '%{http_code}' "https://docs.google.com/spreadsheets/d/$id/export?format=xlsx")
  # настоящий xlsx — zip-архив (начинается с «PK»); страница входа Google — HTML
  if [ "$code" = 200 ] && [ "$(head -c 2 "$f")" = "PK" ]; then
    ok=$((ok+1)); echo "ok   $id $(stat -c %s "$f")" >> "$DIR/otchet.txt"
  else
    bad=$((bad+1)); echo "НЕТ  $id http $code" >> "$DIR/otchet.txt"; rm -f "$f"
  fi
  sleep 1
done < "$LIST"
echo "скачано $ok, не скачано $bad, объём $(du -sh "$DIR" | cut -f1)" | tee -a "$DIR/otchet.txt"
# старше 60 дней — удалить
find /srv/janka/backup/tablicy -mindepth 1 -maxdepth 1 -type d -mtime +60 -exec rm -rf {} +
