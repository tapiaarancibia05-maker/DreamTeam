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
        "SELECT COUNT(*) AS n FROM traffic_sessions WHERE domain IS NOT NULL AND TRIM(domain) != ''"
    )
    print("with domain:", cur.fetchone())
    cur.execute(
        """
        SELECT domain, COUNT(*) c FROM traffic_sessions
        WHERE domain IS NOT NULL AND TRIM(domain) != ''
        GROUP BY domain ORDER BY c DESC LIMIT 10
        """
    )
    print("top domains:", cur.fetchall())
    cur.execute(
        """
        SELECT raw_log FROM traffic_sessions
        WHERE user_name LIKE %s AND service = 'HTTPS'
        ORDER BY id DESC LIMIT 1
        """,
        ("%duocuc%",),
    )
    row = cur.fetchone()
    if row and row.get("raw_log"):
        print("sample HTTPS:", row["raw_log"][:600])
