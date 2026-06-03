#!/usr/bin/env bash
# Frontend ya compilado (.next en tarball). Solo deps de produccion + systemd.
set -euo pipefail
FRONTEND="$HOME/FortiLink-Dash-Frontend"
: "${NEXT_PUBLIC_API_URL:?NEXT_PUBLIC_API_URL required}"
cd "$FRONTEND"
echo "NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL}" > .env.local
export NODE_OPTIONS="${NODE_OPTIONS:---max-old-space-size=768}"
npm ci --omit=dev --no-audit --no-fund
cat > start-frontend.sh <<'EOF'
#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
exec npm run start -- -H 0.0.0.0 -p 3000
EOF
chmod +x start-frontend.sh
UNIT="/tmp/fortilink-frontend.service"
sed "s/__DEPLOY_USER__/$(whoami)/g" "$HOME/deploy/local/fortilink-frontend-lab.service" | tr -d '\r' > "$UNIT"
sudo cp "$UNIT" /etc/systemd/system/fortilink-frontend.service
sudo systemctl daemon-reload
sudo systemctl enable fortilink-frontend
sudo systemctl restart fortilink-frontend
sudo systemctl status fortilink-frontend --no-pager || true
echo "OK frontend AWS prebuilt :3000"
