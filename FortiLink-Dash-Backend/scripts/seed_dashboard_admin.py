#!/usr/bin/env python3
"""Crea tabla dashboard_users (si falta) y usuario administrador inicial."""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.auth import hash_password  # noqa: E402
from app.config import load_env  # noqa: E402
from app.db import db_connection, get_db_config  # noqa: E402

SQL_FILE = Path(__file__).with_name("create_dashboard_users_table.sql")


def _ensure_table(cur) -> None:
    cur.execute("SHOW TABLES LIKE 'dashboard_users'")
    if cur.fetchone():
        return
    ddl = SQL_FILE.read_text(encoding="utf-8")
    ddl = "\n".join(line for line in ddl.splitlines() if not line.strip().upper().startswith("USE "))
    cur.execute(ddl)


def _ensure_permissions_column(cur) -> None:
    cur.execute("SHOW COLUMNS FROM dashboard_users LIKE 'permissions_json'")
    if cur.fetchone():
        return
    cur.execute("ALTER TABLE dashboard_users ADD COLUMN permissions_json JSON NULL")


def main() -> None:
    load_env()
    cfg = get_db_config()
    if not cfg:
        print("ERROR: configure DB_* en .env.local", file=sys.stderr)
        sys.exit(1)

    admin_user = (os.getenv("DASHBOARD_SEED_ADMIN_USER") or "admin").strip()
    admin_pass = (os.getenv("DASHBOARD_SEED_ADMIN_PASSWORD") or "FortiLink_Admin_2026!").strip()

    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            _ensure_table(cur)
            _ensure_permissions_column(cur)
            cur.execute(
                "SELECT id FROM dashboard_users WHERE username = %s LIMIT 1",
                (admin_user,),
            )
            exists = cur.fetchone()
            if not exists:
                cur.execute(
                    """
                    INSERT INTO dashboard_users
                      (username, password_hash, full_name, email, role, is_active)
                    VALUES (%s, %s, %s, %s, 'administrador', 1)
                    """,
                    (
                        admin_user,
                        hash_password(admin_pass),
                        "Administrador del sistema",
                        None,
                    ),
                )
                print(f"Usuario creado: {admin_user} / (ver DASHBOARD_SEED_ADMIN_PASSWORD)")
            else:
                print(f"Usuario {admin_user} ya existe (id={exists['id']})")
        conn.commit()

    print("OK seed dashboard_users")


if __name__ == "__main__":
    main()
