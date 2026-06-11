#!/usr/bin/env python3
"""Diagnóstico RDS + tabla dashboard_users."""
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
    print("FAIL: DB_HOST/DB_USER/DB_PASSWORD incompletos en .env.local")
    sys.exit(1)

print(f"host={cfg.host} port={cfg.port} user={cfg.user} db={cfg.database}")
try:
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT VERSION() AS v")
            print("OK connect", cur.fetchone())
            cur.execute("SHOW TABLES LIKE 'dashboard_users'")
            if not cur.fetchone():
                print("FAIL: tabla dashboard_users no existe")
                sys.exit(2)
            cur.execute("DESCRIBE dashboard_users")
            cols = [r["Field"] for r in cur.fetchall()]
            print("columns:", ", ".join(cols))
            cur.execute("SELECT COUNT(*) AS c FROM dashboard_users")
            print("users_count", cur.fetchone()["c"])
            cur.execute(
                "SELECT id, username, role, is_active FROM dashboard_users ORDER BY id LIMIT 10"
            )
            for row in cur.fetchall():
                print(" user", row)
except Exception as exc:
    print("FAIL connect/query:", type(exc).__name__, exc)
    sys.exit(3)
print("OK RDS dashboard_users")
