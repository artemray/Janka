#!/usr/bin/env bash
# База-проба janka_proba для записи «Янки» в Node.js до переключения: копия зеркала, куда скрипт пишет, не трогая живое.
#   proba-obnovit.sh        — заново скопировать только таблицу правок (люди, гроши, правки…) — быстро, перед сверкой;
#   proba-obnovit.sh vse    — скопировать всё зеркало (таблицы храмов и мест тоже).
set -euo pipefail
LIVE=$(cut -d= -f2- /etc/janka/db.env)
PROBA=${LIVE%/janka}/janka_proba
PRAVKI=1gdwLJweHuFZLQPu2fTuSMMgudLiKE-3a5DtPTJK-h-g
if ! sudo -u postgres psql -tAc "select 1 from pg_database where datname='janka_proba'" | grep -q 1; then
  sudo -u postgres psql -qc "CREATE DATABASE janka_proba OWNER janka ENCODING 'UTF8' TEMPLATE template0;"
  set -- vse
fi
psql "$PROBA" -q -v ON_ERROR_STOP=1 -f /opt/janka/db/schema.sql
psql "$PROBA" -q -v ON_ERROR_STOP=1 -f /opt/janka/zapis/schema.sql
if [ "${1:-}" = vse ]; then W="true"; else W="istochnik = '$PRAVKI'"; fi
psql "$PROBA" -q -v ON_ERROR_STOP=1 -c "DELETE FROM stroki WHERE $W; DELETE FROM listy WHERE $W; DELETE FROM istochniki WHERE ${W/istochnik/id};"
for T in istochniki listy stroki; do
  C=$W; [ "$T" = istochniki ] && C=${W/istochnik/id}
  psql "$LIVE" -q -c "\\copy (SELECT * FROM $T WHERE $C) TO STDOUT" | psql "$PROBA" -q -c "\\copy $T FROM STDIN"
done
echo "проба обновлена ($( [ "${1:-}" = vse ] && echo всё зеркало || echo таблица правок )): $(psql "$PROBA" -tAc "select count(*) from stroki where removed_at is null") строк"
