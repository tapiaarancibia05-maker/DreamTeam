#!/bin/bash
# Ingesta syslog en el backend (.110) cuando la VM syslog (.111) no esta disponible.
set -euo pipefail
BACKEND="${1:-$HOME/FortiLink-Dash-Backend}"
INGEST="/opt/fortilink-ingest"
LAB_DB_HOST="${LAB_DB_HOST:-192.168.1.112}"
LAB_DB_PASS="${FORTILINK_LAB_DB_PASS:-FortiLink_Lab_2025!}"

run_sudo() {
  if [ -n "${FORTILINK_SUDO_PASSWORD:-}" ]; then
    echo "$FORTILINK_SUDO_PASSWORD" | sudo -S "$@"
  else
    sudo "$@"
  fi
}

[ -d "$BACKEND/app" ] || { echo "Falta $BACKEND"; exit 1; }

run_sudo mkdir -p "$INGEST" /var/log/fortigate
run_sudo rsync -a --delete "$BACKEND/app/" "$INGEST/app/"
run_sudo rsync -a "$BACKEND/scripts/" "$INGEST/scripts/"
run_sudo cp "$BACKEND/scripts/run-ingest.sh" "$INGEST/" 2>/dev/null || true
run_sudo chmod +x "$INGEST/run-ingest.sh" 2>/dev/null || true

run_sudo tee "$INGEST/.env" >/dev/null <<EOF
DB_HOST=${LAB_DB_HOST}
DB_PORT=3306
DB_USER=fortilink
DB_PASSWORD=${LAB_DB_PASS}
DB_NAME=logs_seguridad
SYSLOG_FORTIGATE_PATH=/var/log/fortigate/fortigate.log
EOF
run_sudo chmod 600 "$INGEST/.env"

if [ ! -d "$INGEST/venv" ]; then
  run_sudo python3 -m venv "$INGEST/venv"
fi
run_sudo "$INGEST/venv/bin/pip" install -q pymysql python-dotenv

run_sudo cp "$BACKEND/scripts/fortilink-ingest.service" "$BACKEND/scripts/fortilink-ingest.timer" /etc/systemd/system/
run_sudo systemctl daemon-reload
run_sudo systemctl enable fortilink-ingest.timer
run_sudo touch /var/log/fortigate/fortigate.log
run_sudo systemctl restart rsyslog || true
run_sudo systemctl start fortilink-ingest.service || true

echo "OK ingest fallback en $(hostname -I | awk '{print $1}')"
ss -ulnp 2>/dev/null | grep ':514' || run_sudo ss -ulnp | grep ':514' || true
