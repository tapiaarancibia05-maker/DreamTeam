#!/bin/bash
set -euo pipefail
set -a
source /opt/fortilink-ingest/.env
set +a
mysqldump -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" -p"$DB_PASSWORD" \
  --single-transaction --routines --triggers \
  logs_seguridad | gzip -1 > /tmp/logs_seguridad.sql.gz
ls -lh /tmp/logs_seguridad.sql.gz
