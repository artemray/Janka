#!/usr/bin/env bash
# Ночная копия «Янки» вне Oracle — в приватный репозиторий github.com/artemray/janka-kopii.
#  1) дамп базы; 2) проверка восстановления: дамп разворачивается в пустую базу janka_proverka и сверяется число строк;
#  3) архив: дамп + копия таблиц за ночь + закрытые данные → шифруется ключом автора (age, открытая часть — klyuch.pub);
#  4) в репозитории хранятся последние 7 ночей, история переписывается (место на GitHub не растёт).
# Расшифровать: age -d -i janka-kljuch-kopij.txt kopija-<дата>.tar.age.* (части склеить: cat … > kopija.tar.age)
set -euo pipefail
D=$(date -u +%F); W=/srv/janka/backup/vne; mkdir -p $W/tmp
source /etc/janka/db.env
pg_dump --no-owner --format=custom "$DATABASE_URL" > $W/tmp/baza.dump

# проверка восстановления
sudo -u postgres dropdb --if-exists janka_proverka && sudo -u postgres createdb -O janka janka_proverka
pg_restore --no-owner -d "${DATABASE_URL%/janka}/janka_proverka" $W/tmp/baza.dump || echo "(предупреждения pg_restore)"
a=$(psql "$DATABASE_URL" -tAc "select count(*) from stroki"); b=$(psql "${DATABASE_URL%/janka}/janka_proverka" -tAc "select count(*) from stroki")
sudo -u postgres dropdb janka_proverka
[ "$a" = "$b" ] || { echo "!! восстановление не сходится: $a против $b"; exit 1; }
echo "восстановление проверено: $a строк"

# архив и шифрование
T=$(ls -d /srv/janka/backup/tablicy/*/ | tail -1); Z=$(ls -d /srv/janka/backup/zakrytye/*/ 2>/dev/null | tail -1 || true)
tar cf - -C $W/tmp baza.dump -C "$T" . ${Z:+-C "$Z" .} | age -R /opt/janka/backup/klyuch.pub > $W/tmp/kopija-$D.tar.age
rm -f $W/tmp/baza.dump

# репозиторий: последние 7 ночей, части по 90 МБ (предел GitHub — 100 МБ на файл)
R=$W/repo
[ -d $R/.git ] || { git init -q -b main $R; git -C $R remote add origin git@github.com:artemray/janka-kopii.git; }
mkdir -p $R/kopii && split -b 90m -d $W/tmp/kopija-$D.tar.age $R/kopii/kopija-$D.tar.age. && rm -f $W/tmp/kopija-$D.tar.age
ls -1 $R/kopii | sed 's/\.tar\.age\..*//' | sort -u | head -n -7 | while read -r old; do rm -f $R/kopii/$old.tar.age.*; done
printf '# Копии «Янки»\nЗашифрованы ключом автора (age). Последние 7 ночей. Расшифровка: `cat kopija-ДАТА.tar.age.* | age -d -i janka-kljuch-kopij.txt | tar x`\n' > $R/README.md
cd $R && git checkout -q --orphan new && git add -A && git -c user.name="janka-server" -c user.email="server@janka" commit -q -m "Копия $D" && git branch -M new main
GIT_SSH_COMMAND="ssh -i ~/.ssh/kopii_ed25519 -o StrictHostKeyChecking=accept-new" git push -q -f origin main
echo "копия $D отправлена: $(du -sh $R/kopii | cut -f1)"
