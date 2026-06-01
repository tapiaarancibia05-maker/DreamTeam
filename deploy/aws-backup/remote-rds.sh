#!/usr/bin/env bash
set -uo pipefail
echo "=== .env files ==="
mapfile -t ENVS < <(sudo find / -maxdepth 7 -name ".env.local" 2>/dev/null | grep -vi venv)
for f in "${ENVS[@]}"; do
  echo "FILE: $f"
  sudo grep -E '^(DB_HOST|DB_PORT|DB_NAME|DB_USER|NEXT_PUBLIC_API_URL|CORS_ALLOWED_ORIGINS|FORTIGATE_HOST)=' "$f" 2>/dev/null
done
echo "=== resolver DB_HOST ==="
for f in "${ENVS[@]}"; do
  dbh=$(sudo grep -E '^DB_HOST=' "$f" 2>/dev/null | head -1 | cut -d= -f2 | tr -d '\r')
  if [ -n "$dbh" ]; then echo "DB_HOST=$dbh"; getent hosts "$dbh" || true; fi
done
echo "=== puertos en escucha (sudo) ==="
sudo ss -tlnp 2>/dev/null | grep -E ':(8000|1812|514|6514|443|80|3000|9002)\b' || echo "(ninguno)"
echo "(fin)"
