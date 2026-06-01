#!/bin/bash
set -euo pipefail
SRC="${1:-/tmp/fr/etc/freeradius/3.0/mods-available/sql}"
DEST=/etc/freeradius/3.0/mods-available/sql
cp "$SRC" "$DEST"
sed -i 's/dialect = "sqlite"/dialect = "mysql"/' "$DEST"
sed -i 's/driver = "rlm_sql_null"/driver = "rlm_sql_mysql"/' "$DEST"
sed -i 's/^radius_db = "radius"/radius_db = "logs_seguridad"/' "$DEST"
sed -i 's/^#server = "localhost"/server = "192.168.1.112"/' "$DEST"
sed -i 's/^#port = 3306/port = 3306/' "$DEST"
sed -i 's/^#login = "radius"/login = "fortilink"/' "$DEST"
sed -i 's/^#password = "radpass"/password = "FortiLink_Lab_2025!"/' "$DEST"
ln -sf ../mods-available/sql /etc/freeradius/3.0/mods-enabled/sql
echo "Applied SQL module from package template"
