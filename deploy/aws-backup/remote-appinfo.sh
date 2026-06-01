#!/usr/bin/env bash
# Recoge info de aplicacion/OS dentro de la EC2 (complemento del IMDS de red).
set -uo pipefail
echo "=== OS ==="
. /etc/os-release 2>/dev/null && echo "$PRETTY_NAME"
uname -r
echo "=== servicios systemd relevantes ==="
systemctl list-units --type=service --state=running 2>/dev/null | grep -Ei 'fortilink|nginx|freeradius|rsyslog|node|next|gunicorn|uvicorn|mysql|maria' || echo "(ninguno coincide)"
echo "=== puertos en escucha ==="
sudo ss -tlnp 2>/dev/null | awk 'NR==1 || /:(22|80|443|3000|8000|9002|1812|514|6514)\b/' || ss -tln
echo "=== RDS endpoint en .env (si backend) ==="
for f in /home/*/FortiLink-Dash-Backend/.env.local /home/*/*/.env.local /opt/*/.env*; do
  [ -f "$f" ] && grep -E '^(DB_HOST|DB_PORT|DB_NAME|DB_USER|RDS|NEXT_PUBLIC_API_URL|CORS|FORTIGATE_HOST)=' "$f" 2>/dev/null | sed 's/\(PASSWORD=\).*/\1***REDACTED***/I'
done
echo "=== resolver DB_HOST ==="
DBH=$(for f in /home/*/FortiLink-Dash-Backend/.env.local; do [ -f "$f" ] && grep -E '^DB_HOST=' "$f" | head -1 | cut -d= -f2; done)
[ -n "${DBH:-}" ] && { echo "DB_HOST=$DBH"; getent hosts "$DBH" || nslookup "$DBH" 2>/dev/null | tail -4; }
echo "=== nginx (si frontend) ==="
sudo nginx -T 2>/dev/null | grep -E 'server_name|listen|proxy_pass|ssl_certificate ' | head -30 || echo "(sin nginx)"
echo "(fin)"
