#!/usr/bin/env python3
"""Agrega permissions_json a dashboard_users si falta."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env  # noqa: E402
from app.db import db_connection, get_db_config  # noqa: E402


def main() -> None:
    load_env()
    cfg = get_db_config()
    if not cfg:
        print("ERROR: DB no configurada", file=sys.stderr)
        sys.exit(1)
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute("SHOW COLUMNS FROM dashboard_users LIKE 'permissions_json'")
            if cur.fetchone():
                print("permissions_json ya existe")
            else:
                cur.execute(
                    "ALTER TABLE dashboard_users ADD COLUMN permissions_json JSON NULL"
                )
                print("permissions_json agregada")
        conn.commit()
    print("OK migrate")


if __name__ == "__main__":
    main()
