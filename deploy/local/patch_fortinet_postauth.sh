#!/bin/bash
# FortiOS captive portal: Fortinet-Group-Name en Access-Accept
set -euo pipefail
FILE=/etc/freeradius/3.0/sites-enabled/default
if sudo grep -q 'Fortinet-Group-Name' "$FILE"; then
  echo "post-auth Fortinet ya configurado"
  exit 0
fi
sudo sed -i '/^[[:space:]]*remove_reply_message_if_eap/i\
\tsql\
\tif (ok) {\
\t\tupdate reply {\
\t\t\tFortinet-Group-Name := "*"\
\t\t}\
\t}\
' "$FILE"
sudo freeradius -XC 2>&1 | tail -2
echo "OK Fortinet post-auth"
