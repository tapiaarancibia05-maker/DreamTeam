#!/bin/bash
# Instala y configura FreeRADIUS en backend lab (.110) igual que produccion
set -euo pipefail

LAB_DB_HOST="${LAB_DB_HOST:-192.168.1.112}"
FORTIGATE_IP="${FORTIGATE_IP:-192.168.1.101}"
RADIUS_SECRET="${RADIUS_SECRET:-FortiLink_Radius_Lab_2025!}"

run_sudo() {
  if [ -n "${FORTILINK_SUDO_PASSWORD:-}" ]; then
    echo "$FORTILINK_SUDO_PASSWORD" | sudo -S "$@"
  else
    sudo "$@"
  fi
}

export DEBIAN_FRONTEND=noninteractive
run_sudo apt-get update -qq
run_sudo apt-get install -y -qq freeradius freeradius-mysql freeradius-utils mariadb-client

# Plantilla oficial del paquete
if [ ! -f /tmp/fr/etc/freeradius/3.0/mods-available/sql ]; then
  cd /tmp && run_sudo apt-get download -qq freeradius-config
  run_sudo dpkg-deb -x freeradius-config*.deb /tmp/fr
fi

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
for f in patch_sql.py patch_radius_filter_lab.py fix-freeradius-clients.sh; do
  [ -f "$SCRIPT_DIR/$f" ] && cp "$SCRIPT_DIR/$f" /tmp/
done

run_sudo python3 /tmp/patch_sql.py
run_sudo python3 /tmp/patch_radius_filter_lab.py
run_sudo bash /tmp/fix-freeradius-clients.sh 2>/dev/null || run_sudo bash "$SCRIPT_DIR/fix-freeradius-clients.sh"

# SQL en authorize
run_sudo sed -i '/^authorize {/,/^}/ { s/^[[:space:]]*-sql[[:space:]]*$/\tsql/; }' /etc/freeradius/3.0/sites-enabled/default
run_sudo sed -i '/^authenticate {/,/^}/ { /^[[:space:]]*sql[[:space:]]*$/d; }' /etc/freeradius/3.0/sites-enabled/default

run_sudo ln -sf ../mods-available/sql /etc/freeradius/3.0/mods-enabled/sql
run_sudo freeradius -XC 2>&1 | tail -2
run_sudo systemctl enable --now freeradius

USER=$(mysql -h "$LAB_DB_HOST" -u fortilink -pFortiLink_Lab_2025! -N -e "SELECT Username FROM users LIMIT 1;" logs_seguridad)
PASS=$(mysql -h "$LAB_DB_HOST" -u fortilink -pFortiLink_Lab_2025! -N -e "SELECT Password FROM users LIMIT 1;" logs_seguridad)
radtest "$USER" "$PASS" 127.0.0.1 0 "$RADIUS_SECRET" | tail -3

echo "OK FreeRADIUS lab secret=$RADIUS_SECRET fortigate=$FORTIGATE_IP db=$LAB_DB_HOST"
