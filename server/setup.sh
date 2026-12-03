#!/usr/bin/env bash
# Настройка сервера «Янка» (Oracle Cloud, Ubuntu 24.04 ARM). Запускается задачей GitHub
# .github/workflows/server.yml при каждом изменении папки server/. Можно запускать повторно.
# Перезапуск: 03.12.2026 — закрытый ключ заменён.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
echo "== $(date -u) · $(hostname) · $(uname -m)"

# 1. Пакеты: база Postgres, веб-сервер Caddy (сам получает HTTPS-сертификаты), автообновления безопасности
sudo apt-get update -q
sudo apt-get install -y -q postgresql postgresql-contrib caddy unattended-upgrades netfilter-persistent iptables-persistent python3-venv python3-pip curl jq
sudo dpkg-reconfigure -f noninteractive unattended-upgrades || true

# 2. Брандмауэр Ubuntu в образах Oracle пропускает только SSH — открываем 80 и 443 (один раз)
for p in 80 443; do
  if ! sudo iptables -C INPUT -p tcp --dport $p -m state --state NEW -j ACCEPT 2>/dev/null; then
    sudo iptables -I INPUT 5 -p tcp --dport $p -m state --state NEW -j ACCEPT
  fi
done
sudo netfilter-persistent save

# 3. База: пользователь и база janka; пароль — в /etc/janka/db.env (только root)
sudo mkdir -p /etc/janka /srv/janka/www
if [ ! -f /etc/janka/db.env ]; then
  PW=$(openssl rand -hex 24)
  echo "DATABASE_URL=postgresql://janka:${PW}@127.0.0.1:5432/janka" | sudo tee /etc/janka/db.env >/dev/null
  sudo chmod 600 /etc/janka/db.env
  sudo -u postgres psql -v ON_ERROR_STOP=1 -c "CREATE ROLE janka LOGIN PASSWORD '${PW}';"
  sudo -u postgres psql -v ON_ERROR_STOP=1 -c "CREATE DATABASE janka OWNER janka ENCODING 'UTF8' TEMPLATE template0;"
fi
sudo -u postgres psql -d janka -c "CREATE EXTENSION IF NOT EXISTS pg_trgm; CREATE EXTENSION IF NOT EXISTS unaccent;" >/dev/null

# 4. Пробная страница — проверить доступ из России и Беларуси.
#    probe.bin (512 КБ) ловит «заморозку TCP»: при ней страница открывается, а большой файл обрывается после ~16 КБ.
sudo cp "$(dirname "$0")/www/index.html" /srv/janka/www/index.html
[ -f /srv/janka/www/probe.bin ] || sudo head -c 524288 /dev/urandom | sudo tee /srv/janka/www/probe.bin >/dev/null
sudo cp "$(dirname "$0")/Caddyfile" /etc/caddy/Caddyfile
sudo systemctl enable --now caddy
sudo systemctl reload caddy

# 5. Ночная копия Google-таблиц (02:30 UTC) + первый запуск сразу
sudo mkdir -p /opt/janka /srv/janka/backup && sudo chown -R ubuntu:ubuntu /srv/janka/backup
sudo rm -rf /opt/janka/backup && sudo cp -r "$(dirname "$0")/backup" /opt/janka/backup && sudo chmod +x /opt/janka/backup/*.sh
sudo tee /etc/systemd/system/janka-kopija.service >/dev/null <<'U'
[Unit]
Description=Янка: ночная копия Google-таблиц
[Service]
Type=oneshot
User=ubuntu
ExecStart=/opt/janka/backup/kopija-tablic.sh
U
sudo tee /etc/systemd/system/janka-kopija.timer >/dev/null <<'U'
[Unit]
Description=Янка: ночная копия Google-таблиц
[Timer]
OnCalendar=*-*-* 02:30:00 UTC
Persistent=true
[Install]
WantedBy=timers.target
U
sudo systemctl daemon-reload && sudo systemctl enable --now janka-kopija.timer
if [ ! -d "/srv/janka/backup/tablicy/$(date -u +%F)" ]; then
  echo "== первая копия таблиц"; sudo -u ubuntu /opt/janka/backup/kopija-tablic.sh | tail -1
  grep "^НЕТ" "/srv/janka/backup/tablicy/$(date -u +%F)/otchet.txt" | head -40 || true
fi

# 6. Сводка
echo "== версии"; psql --version; caddy version; echo "== диски"; df -h / | tail -1; free -h | sed -n 2p
echo "== проверка с самого сервера"; curl -s -o /dev/null -w "http %{http_code}\n" http://127.0.0.1/
echo "== готово"
