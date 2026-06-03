#!/usr/bin/env bash
set -euo pipefail
BACKEND="$HOME/FortiLink-Dash-Backend"
INGEST="/opt/fortilink-ingest"
: "${DB_HOST:?}"; : "${DB_PASSWORD:?}"; : "${DB_USER:=admin}"; : "${DB_NAME:=logs_seguridad}"

if command -v dnf >/dev/null 2>&1; then
  sudo dnf install -y python3 python3-pip rsyslog
else
  sudo apt-get update -qq
  sudo apt-get install -y -qq python3-venv python3-pip rsyslog
fi

sudo mkdir -p /var/log/fortigate "$INGEST"
sudo tee /etc/rsyslog.d/50-fortilink-fortigate.conf >/dev/null <<'EOF'
module(load="imudp")
input(type="imudp" port="514")
template(name="FortiFile" type="string" string="/var/log/fortigate/fortigate.log")
*.* ?FortiFile
EOF
sudo touch /var/log/fortigate/fortigate.log
sudo chmod 644 /var/log/fortigate/fortigate.log

sudo rsync -a "$BACKEND/app/" "$INGEST/app/"
sudo rsync -a "$BACKEND/scripts/" "$INGEST/scripts/"
sudo tee "$INGEST/.env" >/dev/null <<EOF
DB_HOST=${DB_HOST}
DB_PORT=3306
DB_USER=${DB_USER}
DB_PASSWORD=${DB_PASSWORD}
DB_NAME=${DB_NAME}
SYSLOG_FORTIGATE_PATH=/var/log/fortigate/fortigate.log
EOF
sudo chmod 600 "$INGEST/.env"
sudo python3 -m venv "$INGEST/venv"
sudo "$INGEST/venv/bin/pip" install -q pymysql python-dotenv
sudo cp "$BACKEND/scripts/fortilink-ingest.service" "$BACKEND/scripts/fortilink-ingest.timer" /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now fortilink-ingest.timer
sudo systemctl restart rsyslog
sudo systemctl start fortilink-ingest.service || true
echo "OK syslog AWS ingest -> RDS"
