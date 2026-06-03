#!/bin/bash
# FreeRADIUS en backend AWS -> RDS logs_seguridad
set -euo pipefail

ENV_FILE="${HOME}/FortiLink-Dash-Backend/.env.local"
[ -f "$ENV_FILE" ] || { echo "Falta $ENV_FILE"; exit 1; }
set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a

export DB_HOST DB_USER DB_PASSWORD
: "${DB_HOST:?}"; : "${DB_USER:?}"; : "${DB_PASSWORD:?}"

FORTIGATE_IP="${FORTIGATE_IP:-186.78.100.185}"
RADIUS_SECRET="${RADIUS_SECRET:-FortiLink_Radius_Lab_2025!}"
export FORTIGATE_IP RADIUS_SECRET

export DEBIAN_FRONTEND=noninteractive
sudo apt-get update -qq
sudo apt-get install -y -qq freeradius freeradius-mysql freeradius-utils default-mysql-client

if [ ! -f /tmp/fr/etc/freeradius/3.0/mods-available/sql ]; then
  cd /tmp && sudo apt-get download -qq freeradius-config
  sudo dpkg-deb -x freeradius-config*.deb /tmp/fr
fi

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cp "$SCRIPT_DIR/patch_sql_aws.py" "$SCRIPT_DIR/patch_radius_filter_lab.py" "$SCRIPT_DIR/fix-freeradius-clients.sh" /tmp/

sudo python3 /tmp/patch_sql_aws.py
sudo python3 /tmp/patch_radius_filter_lab.py
sudo bash /tmp/fix-freeradius-clients.sh

# NAS adicional: WAN del Forti (RADIUS hacia AWS sale por Internet)
if ! grep -q '^client fortigate-wan-aws' /etc/freeradius/3.0/clients.conf; then
  sudo tee -a /etc/freeradius/3.0/clients.conf >/dev/null <<EOF

client fortigate-wan-aws {
    ipaddr = ${FORTIGATE_IP}
    secret = ${RADIUS_SECRET}
    require_message_authenticator = yes
    nas_type = other
}
EOF
fi

sudo sed -i '/^authorize {/,/^}/ { s/^[[:space:]]*-sql[[:space:]]*$/\tsql/; }' /etc/freeradius/3.0/sites-enabled/default
sudo sed -i '/^authenticate {/,/^}/ { /^[[:space:]]*sql[[:space:]]*$/d; }' /etc/freeradius/3.0/sites-enabled/default
sudo ln -sf ../mods-available/sql /etc/freeradius/3.0/mods-enabled/sql
sudo freeradius -XC 2>&1 | tail -3
sudo systemctl enable --now freeradius
sudo ss -ulnp | grep 1812 || true

USER=$(mysql -h "$DB_HOST" -u "$DB_USER" -p"$DB_PASSWORD" -N -e "SELECT Username FROM users LIMIT 1;" logs_seguridad)
PASS=$(mysql -h "$DB_HOST" -u "$DB_USER" -p"$DB_PASSWORD" -N -e "SELECT Password FROM users LIMIT 1;" logs_seguridad)
radtest "$USER" "$PASS" 127.0.0.1 0 "$RADIUS_SECRET" | tail -4
echo "OK FreeRADIUS AWS db=$DB_HOST fortigate=$FORTIGATE_IP"
