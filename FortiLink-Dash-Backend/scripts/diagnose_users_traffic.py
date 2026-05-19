#!/usr/bin/env python3
"""Diagnóstico: users vs traffic_sessions.user_name"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env
from app.db import db_connection, get_db_config

load_env()
cfg = get_db_config()
if not cfg:
    print("NO_DB")
    sys.exit(1)

with db_connection(cfg) as conn:
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) AS n FROM users")
    print("users count:", cur.fetchone())
    cur.execute("SELECT ID, Username FROM users ORDER BY ID")
    for r in cur.fetchall():
        print("  user:", r)

    cur.execute(
        """
        SELECT COUNT(*) AS total,
               SUM(CASE WHEN user_name IS NOT NULL AND user_name != '' THEN 1 ELSE 0 END) AS with_user,
               COUNT(DISTINCT NULLIF(user_name, '')) AS distinct_users
        FROM traffic_sessions WHERE event_ts >= NOW() - INTERVAL 7 DAY
        """
    )
    print("traffic 7d:", cur.fetchone())

    cur.execute(
        """
        SELECT user_name, COUNT(*) c, MAX(event_ts) last_ts
        FROM traffic_sessions
        WHERE user_name IS NOT NULL AND user_name != ''
        GROUP BY user_name ORDER BY last_ts DESC LIMIT 20
        """
    )
    print("traffic by user_name:")
    for r in cur.fetchall():
        print(" ", r)

    cur.execute(
        """
        SELECT COUNT(*) FROM traffic_sessions
        WHERE event_ts >= NOW() - INTERVAL 1 DAY
          AND (src_intf LIKE '%lan2%' OR src_intf = 'lan2')
        """
    )
    print("lan2 sessions 24h:", cur.fetchone())

    cur.execute(
        """
        SELECT event_ts, user_name, service, src_intf, action, src_ip, domain
        FROM traffic_sessions ORDER BY id DESC LIMIT 12
        """
    )
    print("latest traffic_sessions:")
    for r in cur.fetchall():
        print(" ", r)

    cur.execute("SELECT byte_offset, lines_processed, updated_at FROM ingest_cursor")
    print("ingest_cursor:", cur.fetchall())
