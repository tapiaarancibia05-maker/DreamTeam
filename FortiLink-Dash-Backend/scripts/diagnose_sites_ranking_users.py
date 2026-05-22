#!/usr/bin/env python3
"""Diagnóstico: usuarios en users vs traffic_sessions para sites-ranking."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env
from app.db import db_connection, get_db_config

load_env()


def main() -> None:
    with db_connection(get_db_config()) as conn:
        cur = conn.cursor()
        cur.execute("SELECT ID, Username FROM users ORDER BY ID")
        print("=== users (RDS) ===")
        for r in cur.fetchall():
            print(r)

        cur.execute(
            """
            SELECT
              CASE
                WHEN user_name IS NULL OR TRIM(user_name) = '' THEN 'sin_usuario'
                WHEN user_name LIKE %s THEN REPLACE(user_name, '.cl', '')
                ELSE user_name
              END AS label,
              COUNT(*) AS total,
              SUM(CASE WHEN domain IS NOT NULL AND TRIM(domain) != '' THEN 1 ELSE 0 END) AS with_domain,
              SUM(CASE
                WHEN domain IS NOT NULL AND TRIM(domain) != ''
                  AND (service IS NULL OR service NOT IN ('AUTH','DNS','udp/53'))
                  AND (dst_port IS NULL OR dst_port != 53)
                  AND LOWER(TRIM(domain)) NOT IN ('radius','rds_radius')
                THEN 1 ELSE 0 END) AS ranking_eligible
            FROM traffic_sessions
            WHERE event_ts >= NOW() - INTERVAL 7 DAY
            GROUP BY label
            ORDER BY total DESC
            """
            ,
            ("%@duocuc.cl",),
        )
        print("\n=== traffic_sessions 7d por usuario ===")
        for r in cur.fetchall():
            print(r)

        cur.execute(
            """
            SELECT user_name, MAX(event_ts) last_ts, COUNT(*) c
            FROM traffic_sessions
            WHERE user_name LIKE %s OR user_name LIKE %s
            GROUP BY user_name
            """,
            ("%borzone%", "%cri.tapia%"),
        )
        print("\n=== actividad borzone / tapia ===")
        for r in cur.fetchall():
            print(r)

        cur.execute(
            """
            SELECT service, domain, dst_port, COUNT(*) n
            FROM traffic_sessions
            WHERE user_name LIKE %s AND event_ts >= NOW() - INTERVAL 7 DAY
            GROUP BY service, domain, dst_port
            ORDER BY n DESC
            LIMIT 20
            """,
            ("%borzone%",),
        )
        print("\n=== gi.borzone desglose (top) ===")
        for r in cur.fetchall():
            print(r)

        cur.execute(
            """
            SELECT
              SUM(CASE WHEN raw_log LIKE %s THEN 1 ELSE 0 END) has_dstname,
              SUM(CASE WHEN domain IS NULL OR TRIM(domain)='' THEN 1 ELSE 0 END) no_domain
            FROM traffic_sessions
            WHERE user_name LIKE %s AND event_ts >= NOW() - INTERVAL 7 DAY
              AND service IN ('HTTPS','HTTP','udp/443')
            """,
            ("%dstname=%", "%borzone%"),
        )
        print("\n=== borzone HTTPS/HTTP con dstname en raw_log ===", cur.fetchone())


if __name__ == "__main__":
    main()
