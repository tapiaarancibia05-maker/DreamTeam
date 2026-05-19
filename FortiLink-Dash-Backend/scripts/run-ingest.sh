#!/bin/bash
set -euo pipefail
cd /opt/fortilink-ingest
set -a
source .env
set +a
exec /opt/fortilink-ingest/venv/bin/python scripts/ingest_fortigate_syslog.py "$@"
