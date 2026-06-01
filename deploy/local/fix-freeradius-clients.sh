#!/bin/bash
set -euo pipefail
RDIR=/etc/freeradius/3.0
SECRET="${RADIUS_SECRET:-FortiLink_Radius_Lab_2025!}"
FGIP="${FORTIGATE_IP:-192.168.1.101}"

# Quitar basura y clientes duplicados de intentos previos
sed -i '/^Duoc\.2025$/d' "$RDIR/clients.conf"
sed -i '/^client fortigate-lab-local/,/^}/d' "$RDIR/clients.conf"

# localhost (127.0.0.1) — radtest
if grep -q '^client localhost {' "$RDIR/clients.conf"; then
  sed -i "/^client localhost {/,/^}/ {
    s/^[[:space:]]*secret = .*/\tsecret = ${SECRET}/
    s/^[[:space:]]*require_message_authenticator = .*/\trequire_message_authenticator = yes/
  }" "$RDIR/clients.conf"
fi

# FortiGate
if ! grep -q '^client fortigate-lab {' "$RDIR/clients.conf"; then
  cat >> "$RDIR/clients.conf" <<EOF

client fortigate-lab {
    ipaddr = ${FGIP}
    secret = ${SECRET}
    require_message_authenticator = yes
    nas_type = other
}
EOF
fi
