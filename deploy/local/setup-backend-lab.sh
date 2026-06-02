#!/usr/bin/env bash
# Backend VM — codigo produccion (GitHub backup-prod)
set -euo pipefail

run_sudo() {
  if [ -n "${FORTILINK_SUDO_PASSWORD:-}" ]; then
    echo "$FORTILINK_SUDO_PASSWORD" | sudo -S "$@"
  else
    sudo "$@"
  fi
}

BACKEND="$HOME/FortiLink-Dash-Backend"
cd "$BACKEND"

if [ -f /tmp/fortilink-env-backend.bak ]; then
  cp /tmp/fortilink-env-backend.bak .env.local
fi

python3 -m venv .venv
. .venv/bin/activate
pip install -q -r requirements.txt
python3 scripts/seed_dashboard_admin.py 2>/dev/null || true

cat > start-backend.sh << 'EOF'
#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
exec .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
EOF
chmod +x start-backend.sh

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
UNIT="/tmp/fortilink-backend.service"
sed "s/__DEPLOY_USER__/$(whoami)/g" "$ROOT/deploy/local/fortilink-backend-lab.service" | tr -d '\r' > "$UNIT"
run_sudo cp "$UNIT" /etc/systemd/system/fortilink-backend.service

run_sudo systemctl stop fortilink-backend-v2 2>/dev/null || true
run_sudo systemctl disable fortilink-backend-v2 2>/dev/null || true
run_sudo systemctl mask fortilink-backend-v2 2>/dev/null || true
run_sudo systemctl daemon-reload
run_sudo systemctl enable fortilink-backend
run_sudo systemctl restart fortilink-backend
run_sudo systemctl status fortilink-backend --no-pager

echo "OK backend: http://$(hostname -I | awk '{print $1}'):8000/"
