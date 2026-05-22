#!/usr/bin/env python3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.config import load_env
from app.db import db_connection, get_db_config

load_env()
with db_connection(get_db_config()) as conn:
    cur = conn.cursor()
    cur.execute(
        """
        SELECT COUNT(*) n FROM traffic_sessions
        WHERE user_name LIKE %s AND domain IS NOT NULL AND TRIM(domain) != ''
          AND LOWER(domain) NOT IN ('radius', 'rds_radius')
        """,
        ("%duocuc%",),
    )
    print("user+domain:", cur.fetchone())
    cur.execute(
        """
        SELECT domain, COUNT(*) c FROM traffic_sessions
        WHERE user_name LIKE %s AND domain IS NOT NULL AND TRIM(domain) != ''
          AND LOWER(domain) NOT IN ('radius', 'rds_radius')
        GROUP BY domain ORDER BY c DESC LIMIT 8
        """,
        ("%duocuc%",),
    )
    print("top:", cur.fetchall())
    cur.execute(
        "SELECT COUNT(*) n FROM traffic_sessions WHERE domain IS NOT NULL AND TRIM(domain) != ''"
    )
    print("all with domain:", cur.fetchone())
    cur.execute(
        """
        SELECT id, SUBSTRING(raw_log,1,120) s FROM traffic_sessions
        WHERE user_name LIKE %s ORDER BY id DESC LIMIT 1
        """,
        ("%duocuc%",),
    )
    row = cur.fetchone()
    print("latest user row id:", row)
    if row:
        from app.fortigate_syslog_parser import _extract_domain, _parse_kv

        cur.execute("SELECT raw_log FROM traffic_sessions WHERE id=%s", (row["id"],))
        raw = cur.fetchone()["raw_log"]
        dom = _extract_domain(_parse_kv(raw or ""))
        print("parsed domain:", dom)
