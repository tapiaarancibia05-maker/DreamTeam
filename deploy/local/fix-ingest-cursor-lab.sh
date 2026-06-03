#!/bin/bash
# Repara ingesta syslog cuando byte_offset > tamaño de fortigate.log
set -euo pipefail

LOG="${SYSLOG_FORTIGATE_PATH:-/var/log/fortigate/fortigate.log}"
INGEST_DIR="${INGEST_DIR:-/opt/fortilink-ingest}"

if [ ! -f "$LOG" ]; then
  echo "No existe $LOG"
  exit 1
fi

SIZE=$(stat -c%s "$LOG")
echo "fortigate.log size=$SIZE bytes"

if [ -d "$INGEST_DIR" ] && [ -f "$INGEST_DIR/.env" ]; then
  cd "$INGEST_DIR"
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
  export SYSLOG_FORTIGATE_PATH="$LOG"
  python3 scripts/ingest_fortigate_syslog.py --reset
  echo "Ingesta completa (reset)."
else
  echo "Sin $INGEST_DIR; solo reset SQL del cursor..."
  mysql -h "${DB_HOST:-192.168.1.112}" -u "${DB_USER:-fortilink}" -p"${DB_PASSWORD}" "${DB_NAME:-logs_seguridad}" -e \
    "UPDATE ingest_cursor SET byte_offset=0, lines_processed=0 WHERE source_key='fortigate.log';"
fi
