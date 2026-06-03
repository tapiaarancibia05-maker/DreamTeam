#!/bin/bash
# Acepta RADIUS del Forti vía Internet (NAT) y desde red 192.168.x del lab.
set -euo pipefail
RDIR=/etc/freeradius/3.0
SECRET="${RADIUS_SECRET:-FortiLink_Radius_Lab_2025!}"
WAN="${FORTIGATE_WAN_IP:-186.78.100.185}"

for c in fortigate-wan-aws fortigate-lab-net fortigate-lab; do
  sed -i "/^client ${c} {/,/^}/d" "$RDIR/clients.conf" 2>/dev/null || true
done

cat >>"$RDIR/clients.conf" <<EOF

client fortigate-wan-aws {
    ipaddr = ${WAN}
    secret = ${SECRET}
    require_message_authenticator = no
    nas_type = other
}

client fortigate-lab-net {
    ipaddr = 192.168.0.0/16
    secret = ${SECRET}
    require_message_authenticator = no
    nas_type = other
}

client fortigate-lab {
    ipaddr = 192.168.1.101
    secret = ${SECRET}
    require_message_authenticator = no
    nas_type = other
}
EOF

freeradius -XC >/dev/null 2>&1 && systemctl restart freeradius
echo "OK clients: WAN=${WAN} lab-net + .101"
