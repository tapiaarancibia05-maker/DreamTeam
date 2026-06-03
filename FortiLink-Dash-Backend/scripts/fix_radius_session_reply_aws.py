#!/usr/bin/env python3
"""Atributos RADIUS de sesión para Forti captive (evita timeout 0)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env

load_env()

try:
    import pymysql
except ImportError:
    sys.exit("pip install pymysql")

host = os.environ["DB_HOST"]
user = os.environ["DB_USER"]
password = os.environ["DB_PASSWORD"]
db = os.environ.get("DB_NAME", "logs_seguridad")

SESSION = os.environ.get("RADIUS_SESSION_TIMEOUT", "28800")
IDLE = os.environ.get("RADIUS_IDLE_TIMEOUT", "1800")

ATTRS = (
    ("Session-Timeout", SESSION, ":="),
    ("Idle-Timeout", IDLE, ":="),
)


def main() -> None:
    conn = pymysql.connect(
        host=host, user=user, password=password, database=db, connect_timeout=15
    )
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT Username FROM users")
            users = [r[0] for r in cur.fetchall()]
            for username in users:
                for attr, value, op in ATTRS:
                    cur.execute(
                        "DELETE FROM radreply WHERE username=%s AND attribute=%s",
                        (username, attr),
                    )
                    cur.execute(
                        "INSERT INTO radreply (username, attribute, op, value) "
                        "VALUES (%s, %s, %s, %s)",
                        (username, attr, op, value),
                    )
            conn.commit()
        print(f"OK radreply Session/Idle para {len(users)} usuarios")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
