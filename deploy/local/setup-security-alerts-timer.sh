#!/usr/bin/env bash
# Instala timer systemd para evaluate_security_alerts.py en EC2 backend.
set -euo pipefail

BACKEND="${HOME}/FortiLink-Dash-Backend"
DEPLOY_USER="$(whoami)"

if [ ! -d "$BACKEND" ]; then
  echo "ERROR: no existe $BACKEND"
  exit 1
fi

for unit in fortilink-security-alerts.service fortilink-security-alerts.timer; do
  src="$BACKEND/scripts/$unit"
  if [ ! -f "$src" ]; then
    echo "ERROR: falta $src"
    exit 1
  fi
  tmp="/tmp/$unit"
  sed "s/__DEPLOY_USER__/${DEPLOY_USER}/g" "$src" | tr -d '\r' > "$tmp"
  sudo cp "$tmp" "/etc/systemd/system/$unit"
done

sudo systemctl daemon-reload
sudo systemctl enable --now fortilink-security-alerts.timer
sudo systemctl start fortilink-security-alerts.service || true

echo "=== fortilink-security-alerts.timer ==="
systemctl is-active fortilink-security-alerts.timer
systemctl list-timers fortilink-security-alerts.timer --no-pager
echo "OK timer alertas §9"
