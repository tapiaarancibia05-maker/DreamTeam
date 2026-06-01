#!/bin/bash
set -euo pipefail
DUMP="${1:-/home/miguel/logs_seguridad.sql.gz}"
echo "Restaurando $DUMP ..."
gunzip -c "$DUMP" \
  | sed 's/utf8mb4_0900_ai_ci/utf8mb4_unicode_ci/g' \
  | sed 's/DEFINER=`[^`]*`@`[^`]*`//g' \
  | sudo mysql logs_seguridad
echo "Verificando tablas..."
mysql -u fortilink -p"${FORTILINK_LAB_DB_PASS:-FortiLink_Lab_2025!}" logs_seguridad -e "
SHOW FULL TABLES;
SELECT COUNT(*) AS users FROM users;
SELECT COUNT(*) AS traffic_sessions FROM traffic_sessions;
SELECT COUNT(*) AS security_events FROM security_events;
"
