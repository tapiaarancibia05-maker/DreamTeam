#!/usr/bin/env bash
# Frontend VM — codigo produccion (GitHub backup-prod)
set -euo pipefail

run_sudo() {
  if [ -n "${FORTILINK_SUDO_PASSWORD:-}" ]; then
    echo "$FORTILINK_SUDO_PASSWORD" | sudo -S "$@"
  else
    sudo "$@"
  fi
}

FRONTEND="$HOME/FortiLink-Dash-Frontend"
cd "$FRONTEND"

if [ -f /tmp/fortilink-env-frontend.bak ]; then
  cp /tmp/fortilink-env-frontend.bak .env.local
fi
if [ ! -f .env.local ]; then
  echo "NEXT_PUBLIC_API_URL=http://192.168.1.110:8000" > .env.local
fi

if ! command -v node >/dev/null 2>&1; then
  echo "Instale Node.js 20+"
  exit 1
fi

npm ci
npm run build

cat > start-frontend.sh << 'EOF'
#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
exec npm run start -- -H 0.0.0.0 -p 9002
EOF
chmod +x start-frontend.sh

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
UNIT="/tmp/fortilink-frontend.service"
sed "s/__DEPLOY_USER__/$(whoami)/g" "$ROOT/deploy/local/fortilink-frontend-lab.service" | tr -d '\r' > "$UNIT"
run_sudo cp "$UNIT" /etc/systemd/system/fortilink-frontend.service

run_sudo systemctl stop fortilink-frontend-v2 2>/dev/null || true
run_sudo systemctl disable fortilink-frontend-v2 2>/dev/null || true
run_sudo systemctl mask fortilink-frontend-v2 2>/dev/null || true
run_sudo systemctl daemon-reload
run_sudo systemctl enable fortilink-frontend
run_sudo systemctl restart fortilink-frontend
run_sudo systemctl status fortilink-frontend --no-pager

echo "OK frontend: http://$(hostname -I | awk '{print $1}'):9002/dashboard"
