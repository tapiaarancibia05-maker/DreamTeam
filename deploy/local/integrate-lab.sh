#!/bin/bash
# Integración stack FortiLink Dash en laboratorio
set -euo pipefail

ROLE="${1:-}"
LAB_DB_HOST="${LAB_DB_HOST:-192.168.1.112}"
LAB_SYSLOG_HOST="${LAB_SYSLOG_HOST:-192.168.1.111}"
LAB_BACKEND_HOST="${LAB_BACKEND_HOST:-192.168.1.110}"
LAB_FRONTEND_HOST="${LAB_FRONTEND_HOST:-192.168.1.109}"
LAB_DB_PASS="${FORTILINK_LAB_DB_PASS:-FortiLink_Lab_2025!}"
FORTIGATE_HOST="${FORTIGATE_HOST:-192.168.1.101:8443}"
FORTIGATE_API_KEY="${FORTIGATE_API_KEY:-}"

run_sudo() {
  if [ -n "${FORTILINK_SUDO_PASSWORD:-}" ]; then
    echo "$FORTILINK_SUDO_PASSWORD" | sudo -S "$@"
  else
    sudo "$@"
  fi
}

case "$ROLE" in
  backend)
    B="$HOME/FortiLink-Dash-Backend"
    [ -d "$B" ] || { echo "Falta $B"; exit 1; }
    if [ -f "$B/.env.local" ] && [ -z "$FORTIGATE_API_KEY" ]; then
      # shellcheck disable=SC1090
      set -a; source "$B/.env.local"; set +a
      FORTIGATE_API_KEY="${FORTIGATE_API_KEY:-}"
    fi
    cat > "$B/.env.local" <<EOF
FORTIGATE_HOST=${FORTIGATE_HOST}
FORTIGATE_API_KEY=${FORTIGATE_API_KEY}
FORTIGATE_USERNAME=
FORTIGATE_PASSWORD=
FORTIGATE_VDOM=root
FORTIGATE_VERIFY_SSL=false
FORTIGATE_TOKEN_IN_QUERY=true
CORS_ALLOWED_ORIGINS=http://localhost:9002,http://127.0.0.1:9002,http://${LAB_FRONTEND_HOST}:9002,http://${LAB_FRONTEND_HOST}:3000
DB_HOST=${LAB_DB_HOST}
DB_PORT=3306
DB_USER=fortilink
DB_PASSWORD=${LAB_DB_PASS}
DB_NAME=logs_seguridad
EOF
    chmod 600 "$B/.env.local"
    if command -v freeradius >/dev/null 2>&1; then
      run_sudo bash -c "cat > /etc/freeradius/3.0/mods-available/sql <<'SQLEOF'
sql {
  driver = \"rlm_sql_mysql\"
  dialect = \"mysql\"
  server = \"${LAB_DB_HOST}\"
  port = 3306
  login = \"fortilink\"
  password = \"${LAB_DB_PASS}\"
  radius_db = \"logs_seguridad\"
  read_clients = no
}
SQLEOF"
      run_sudo ln -sf ../mods-available/sql /etc/freeradius/3.0/mods-enabled/sql 2>/dev/null || true
      run_sudo systemctl restart freeradius 2>/dev/null || run_sudo systemctl restart radiusd 2>/dev/null || true
    fi
    if [ -f "$HOME/deploy/local/fortilink-backend-lab.service" ]; then
      UNIT="/tmp/fortilink-backend.service"
      sed "s/__DEPLOY_USER__/$(whoami)/g" "$HOME/deploy/local/fortilink-backend-lab.service" | tr -d '\r' > "$UNIT"
      run_sudo cp "$UNIT" /etc/systemd/system/fortilink-backend.service
      run_sudo systemctl daemon-reload
    fi
    run_sudo systemctl enable fortilink-backend 2>/dev/null || true
    run_sudo systemctl restart fortilink-backend
    sleep 2
    . "$B/.venv/bin/activate" 2>/dev/null || true
    python3 -c "
import urllib.request, json
for path in ['/api/users', '/api/analytics/summary']:
    try:
        r = urllib.request.urlopen('http://127.0.0.1:8000'+path, timeout=10)
        print(path, r.status, r.read()[:80])
    except Exception as e:
        print(path, 'FAIL', e)
" || true
    echo "OK backend role"
    ;;
  frontend)
    F="$HOME/FortiLink-Dash-Frontend"
    [ -d "$F" ] || { echo "Falta $F"; exit 1; }
    echo "NEXT_PUBLIC_API_URL=http://${LAB_BACKEND_HOST}:8000" > "$F/.env.local"
    if [ -d "$F/.next" ]; then
      npm run build
      run_sudo systemctl restart fortilink-frontend
    else
      echo "Frontend sin build; ejecute setup-frontend-lab.sh"
    fi
    echo "OK frontend role"
    ;;
  syslog)
    ENV_SRC="${HOME}/fortilink-ingest-lab.env"
    if [ ! -f "$ENV_SRC" ]; then
      cat > "$ENV_SRC" <<EOF
DB_HOST=${LAB_DB_HOST}
DB_PORT=3306
DB_USER=fortilink
DB_PASSWORD=${LAB_DB_PASS}
DB_NAME=logs_seguridad
SYSLOG_FORTIGATE_PATH=/var/log/fortigate/fortigate.log
EOF
    fi
    run_sudo cp "$ENV_SRC" /opt/fortilink-ingest/.env
    run_sudo chmod 600 /opt/fortilink-ingest/.env
    run_sudo touch /var/log/fortigate/fortigate.log
    run_sudo systemctl restart rsyslog
    run_sudo systemctl enable --now fortilink-ingest.timer
    run_sudo systemctl start fortilink-ingest.service || true
    ss -tulnp 2>/dev/null | grep -E '514|6514' || run_sudo ss -tulnp | grep -E '514|6514' || true
    echo "OK syslog role"
    ;;
  db)
    mysql -u fortilink -p"${LAB_DB_PASS}" -h 127.0.0.1 -e \
      "SELECT COUNT(*) users FROM logs_seguridad.users; SELECT COUNT(*) ts FROM logs_seguridad.traffic_sessions;" 2>/dev/null
    echo "OK db role"
    ;;
  *)
    echo "Uso: integrate-lab.sh {backend|frontend|syslog|db}"
    exit 1
    ;;
esac
