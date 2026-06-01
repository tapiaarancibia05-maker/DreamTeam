#!/bin/bash
# Réplica laboratorio del EC2 syslog AWS (52.4.87.6) en Ubuntu 22.04
set -euo pipefail

BUNDLE="${1:-/home/miguel/fortilink-syslog-bundle.tgz}"
BACKEND="${2:-/home/miguel/FortiLink-Dash-Backend}"
INGEST="/opt/fortilink-ingest"
LAB_DB_PASS="${FORTILINK_LAB_DB_PASS:-FortiLink_Lab_2025!}"

if [[ ! -f "$BUNDLE" ]]; then
  echo "Falta bundle: $BUNDLE" >&2
  exit 1
fi
if [[ ! -d "$BACKEND/app" ]]; then
  echo "Falta backend en: $BACKEND" >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive
sudo apt-get update -qq
sudo apt-get install -y -qq rsyslog rsyslog-openssl mariadb-server python3-venv python3-pip

sudo mkdir -p /etc/rsyslog/keys /var/log/fortigate "$INGEST"
sudo tar xzf "$BUNDLE" -C /tmp
sudo cp -a /tmp/etc/rsyslog.d/10-fortigate.conf /tmp/etc/rsyslog.d/20-fortigate-tls.conf /etc/rsyslog.d/
sudo cp -a /tmp/etc/rsyslog/keys/. /etc/rsyslog/keys/
sudo chmod 755 /etc/rsyslog/keys
sudo chmod 644 /etc/rsyslog/keys/*.crt /etc/rsyslog/keys/ca.srl 2>/dev/null || true
sudo chmod 600 /etc/rsyslog/keys/*.key 2>/dev/null || true

sudo tee /etc/rsyslog.d/00-fortigate-inputs.conf >/dev/null <<'EOF'
module(load="imudp")
module(load="imtcp")
input(type="imudp" port="514")
input(type="imtcp" port="514")
EOF
# TLS file also loads imtcp — quitar duplicado
sudo sed -i '/^module(load="imtcp")/d' /etc/rsyslog.d/20-fortigate-tls.conf

sudo rsync -a --delete "$BACKEND/app/" "$INGEST/app/"
sudo rsync -a "$BACKEND/scripts/" "$INGEST/scripts/"
if [[ -f /tmp/opt/fortilink-ingest/run-ingest.sh ]]; then
  sudo cp /tmp/opt/fortilink-ingest/run-ingest.sh "$INGEST/"
  sudo chmod +x "$INGEST/run-ingest.sh"
fi

sudo tee "$INGEST/.env" >/dev/null <<EOF
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=fortilink
DB_PASSWORD=${LAB_DB_PASS}
DB_NAME=logs_seguridad
SYSLOG_FORTIGATE_PATH=/var/log/fortigate/fortigate.log
EOF
sudo chmod 600 "$INGEST/.env"

if [[ ! -d "$INGEST/venv" ]]; then
  sudo python3 -m venv "$INGEST/venv"
fi
sudo "$INGEST/venv/bin/pip" install -q pymysql python-dotenv

sudo systemctl enable --now mariadb
sudo mysql -e "CREATE DATABASE IF NOT EXISTS logs_seguridad CHARACTER SET utf8mb4;"
sudo mysql -e "CREATE USER IF NOT EXISTS 'fortilink'@'localhost' IDENTIFIED BY '${LAB_DB_PASS}';"
sudo mysql -e "CREATE USER IF NOT EXISTS 'fortilink'@'192.168.1.110' IDENTIFIED BY '${LAB_DB_PASS}';"
sudo mysql -e "GRANT ALL PRIVILEGES ON logs_seguridad.* TO 'fortilink'@'localhost';"
sudo mysql -e "GRANT ALL PRIVILEGES ON logs_seguridad.* TO 'fortilink'@'192.168.1.110';"
sudo mysql -e "FLUSH PRIVILEGES;"
sudo mysql logs_seguridad < "$BACKEND/scripts/create_analytics_tables.sql"

sudo cp "$BACKEND/scripts/fortilink-ingest.service" "$BACKEND/scripts/fortilink-ingest.timer" /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable fortilink-ingest.timer

sudo rsyslogd -N1
sudo systemctl restart rsyslog
sudo systemctl start fortilink-ingest.service || true

echo "OK syslog lab en $(hostname -I | awk '{print $1}')"
sudo ss -tulnp | grep -E '514|6514' || true
systemctl is-active rsyslog fortilink-ingest.timer mariadb
