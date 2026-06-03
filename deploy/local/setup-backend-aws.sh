#!/usr/bin/env bash
set -euo pipefail
BACKEND="$HOME/FortiLink-Dash-Backend"
cd "$BACKEND"

: "${FORTIGATE_HOST:=fortidream.fortiddns.com:443}"
: "${FORTIGATE_API_KEY:=}"
: "${DB_HOST:?DB_HOST required}"
: "${DB_PASSWORD:?DB_PASSWORD required}"
: "${DB_USER:=admin}"
: "${DB_NAME:=logs_seguridad}"
: "${FRONTEND_PUBLIC_URL:=http://127.0.0.1:3000}"

cat > .env.local <<EOF
FORTIGATE_HOST=${FORTIGATE_HOST}
FORTIGATE_API_KEY=${FORTIGATE_API_KEY}
FORTIGATE_USERNAME=
FORTIGATE_PASSWORD=
FORTIGATE_VDOM=root
FORTIGATE_VERIFY_SSL=false
FORTIGATE_TOKEN_IN_QUERY=true
FORTIGATE_PROTECTED_INTERFACES=wan1
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000,${FRONTEND_PUBLIC_URL}
DB_HOST=${DB_HOST}
DB_PORT=3306
DB_USER=${DB_USER}
DB_PASSWORD=${DB_PASSWORD}
DB_NAME=${DB_NAME}
SOC_SYSLOG_HOST=${SOC_SYSLOG_HOST:-32.192.27.94}
SOC_SYSLOG_PORT=514
SOC_BASELINE_ENABLE_WEB_FILTER=false
FORTIGATE_API_USER=Dream
FORTILINK_BACKEND_PUBLIC_IP=${FORTILINK_BACKEND_PUBLIC_IP:-34.231.132.86}
FORTILINK_RADIUS_NAME=RDS_RADIUS
FORTILINK_RADIUS_GROUP=FL_RADIUS_CP
EOF
chmod 600 .env.local

python3 -m venv .venv
. .venv/bin/activate
pip install -q -r requirements.txt
python3 scripts/seed_dashboard_admin.py 2>/dev/null || true

mysql -h "$DB_HOST" -u "$DB_USER" -p"$DB_PASSWORD" "$DB_NAME" < scripts/create_analytics_tables.sql
mysql -h "$DB_HOST" -u "$DB_USER" -p"$DB_PASSWORD" "$DB_NAME" < scripts/create_users_radius_schema.sql 2>/dev/null || true
mysql -h "$DB_HOST" -u "$DB_USER" -p"$DB_PASSWORD" "$DB_NAME" < scripts/add_dashboard_user_permissions.sql 2>/dev/null || true

cat > start-backend.sh <<'EOF'
#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
exec .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
EOF
chmod +x start-backend.sh

UNIT="/tmp/fortilink-backend.service"
sed "s/__DEPLOY_USER__/$(whoami)/g" "$HOME/deploy/local/fortilink-backend-lab.service" | tr -d '\r' > "$UNIT"
sudo cp "$UNIT" /etc/systemd/system/fortilink-backend.service
sudo systemctl daemon-reload
sudo systemctl enable fortilink-backend
sudo systemctl restart fortilink-backend
sudo systemctl status fortilink-backend --no-pager || true
echo "OK backend AWS"
