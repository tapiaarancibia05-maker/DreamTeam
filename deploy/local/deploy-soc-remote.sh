#!/usr/bin/env bash
# Ejecutado en EC2 backend tras deploy-soc-aws.ps1
set -euo pipefail
BACKEND="${HOME}/FortiLink-Dash-Backend"
SYSLOG_IP="${SOC_SYSLOG_IP:-32.192.27.94}"
BACKEND_IP="${FORTILINK_BACKEND_PUBLIC_IP:-34.231.132.86}"

if [ ! -d "$BACKEND" ]; then
  echo "ERROR: no existe $BACKEND"
  exit 1
fi

tar -xzf "${HOME}/fortilink-soc-patch.tar.gz" -C "${HOME}"
cd "$BACKEND"

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
. .venv/bin/activate
pip install -q -r requirements.txt

touch .env.local
ensure_kv() {
  local key="$1" val="$2"
  if grep -q "^${key}=" .env.local 2>/dev/null; then
    sed -i "s|^${key}=.*|${key}=${val}|" .env.local
  else
    echo "${key}=${val}" >> .env.local
  fi
}
ensure_kv SOC_SYSLOG_HOST "$SYSLOG_IP"
ensure_kv SOC_BASELINE_ENABLE_WEB_FILTER false
ensure_kv FORTIGATE_API_USER Dream
ensure_kv FORTILINK_BACKEND_PUBLIC_IP "$BACKEND_IP"
ensure_kv FORTILINK_RADIUS_NAME RDS_RADIUS
ensure_kv FORTILINK_RADIUS_GROUP FL_RADIUS_CP
ensure_kv CISCO_TRANSPORT forti_ssh
ensure_kv CISCO_LAN5_HOST 192.168.50.10
ensure_kv CISCO_SSH_USER fortilink
ensure_kv CISCO_TELNET_PORT 23
ensure_kv CISCO_PROTECTED_PORTS Gi0/1
ensure_kv CISCO_FORTI_JUMP_TIMEOUT 45
ensure_kv FORTIGATE_SSH_HOST fortidream.fortiddns.com
ensure_kv FORTIGATE_SSH_PORT 22

sudo systemctl restart fortilink-backend
sleep 2
if curl -sf http://127.0.0.1:8000/openapi.json | grep -q soc/baseline; then
  echo "OK rutas SOC en OpenAPI"
else
  echo "WARN soc/baseline no visible"
  exit 1
fi
if curl -sf http://127.0.0.1:8000/openapi.json | grep -q '/api/cisco'; then
  echo "OK rutas Cisco en OpenAPI"
else
  echo "WARN /api/cisco no visible"
  exit 1
fi
systemctl is-active fortilink-backend

SETUP_TIMER="${HOME}/deploy/local/setup-security-alerts-timer.sh"
if [ -f "$SETUP_TIMER" ]; then
  sed -i 's/\r$//' "$SETUP_TIMER" 2>/dev/null || true
  bash "$SETUP_TIMER"
else
  echo "WARN: setup-security-alerts-timer.sh no encontrado; instalar timer manualmente"
fi

echo "OK deploy SOC remoto"
