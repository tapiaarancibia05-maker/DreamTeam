#!/usr/bin/env python3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.config import load_env
from app.db import db_connection, get_db_config
from app.fortigate_syslog_parser import _extract_domain, _parse_kv

load_env()
with db_connection(get_db_config()) as conn:
    cur = conn.cursor()
    cur.execute(
        "SELECT id, raw_log FROM traffic_sessions WHERE id=93979"
    )
    row = cur.fetchone()
    fields = _parse_kv(row["raw_log"] or "")
    print("dstname field:", fields.get("dstname"))
    print("hostname field:", fields.get("hostname"))
    print("extracted:", _extract_domain(fields))
