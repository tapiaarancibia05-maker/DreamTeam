#!/bin/bash
# Reinicio y verificación de servicios lab
set -uo pipefail

ROLE="${1:-all}"
LAB_DB_PASS="${FORTILINK_LAB_DB_PASS:-FortiLink_Lab_2025!}"

run_sudo() {
  if [ -n "${FORTILINK_SUDO_PASSWORD:-}" ]; then
    echo "$FORTILINK_SUDO_PASSWORD" | sudo -S "$@"
  else
    sudo "$@"
  fi
}

restart_db() {
  run_sudo systemctl restart mariadb
  sleep 2
  mysql -u fortilink -p"${LAB_DB_PASS}" -h 127.0.0.1 -e "SELECT 1 AS ok;" logs_seguridad
  echo "[db] mariadb active=$(systemctl is-active mariadb)"
}

restart_syslog() {
  run_sudo systemctl restart rsyslog
  run_sudo systemctl restart fortilink-ingest.timer
  run_sudo systemctl start fortilink-ingest.service || true
  sleep 1
  echo "[syslog] rsyslog=$(systemctl is-active rsyslog) timer=$(systemctl is-active fortilink-ingest.timer)"
  run_sudo ss -tulnp | grep -E ':514|:6514' || true
}

restart_backend() {
  run_sudo systemctl restart fortilink-backend
  sleep 3
  echo "[backend] fortilink-backend=$(systemctl is-active fortilink-backend)"
  python3 - <<'PY' 2>/dev/null || true
import urllib.request
for p in ["/api/users", "/api/analytics/summary", "/api/fortigate/health"]:
    try:
        r = urllib.request.urlopen("http://127.0.0.1:8000"+p, timeout=12)
        print(f"  {p} -> {r.status}")
    except Exception as e:
        print(f"  {p} -> FAIL {e}")
PY
}

restart_frontend() {
  run_sudo systemctl restart fortilink-frontend
  sleep 3
  echo "[frontend] fortilink-frontend=$(systemctl is-active fortilink-frontend)"
  python3 - <<'PY' 2>/dev/null || true
import urllib.request
try:
    r = urllib.request.urlopen("http://127.0.0.1:9002/dashboard", timeout=12)
    print(f"  /dashboard -> {r.status}")
except Exception as e:
    print(f"  /dashboard -> FAIL {e}")
PY
}

case "$ROLE" in
  db) restart_db ;;
  syslog) restart_syslog ;;
  backend) restart_backend ;;
  frontend) restart_frontend ;;
  all)
    echo "=== restart $ROLE on $(hostname -I | awk '{print $1}') ==="
    ;;
  *)
    echo "Uso: restart-and-verify-lab.sh {db|syslog|backend|frontend|all}"
    exit 1
    ;;
esac
