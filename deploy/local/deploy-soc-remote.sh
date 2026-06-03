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

sudo systemctl restart fortilink-backend
sleep 2
if curl -sf http://127.0.0.1:8000/openapi.json | grep -q soc/baseline; then
  echo "OK rutas SOC en OpenAPI"
else
  echo "WARN soc/baseline no visible"
  exit 1
fi
systemctl is-active fortilink-backend
echo "OK deploy SOC remoto"
