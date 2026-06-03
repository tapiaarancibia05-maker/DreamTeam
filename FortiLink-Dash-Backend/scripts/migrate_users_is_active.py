#!/usr/bin/env python3
"""Agrega users.is_active y recrea vista radcheck (solo usuarios activos)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env
from app.db import db_connection, get_db_config

load_env()

RADCHECK_VIEW = """
DROP VIEW IF EXISTS radcheck;
CREATE VIEW radcheck AS
SELECT
  ID AS id,
  Username AS username,
  'Cleartext-Password' AS attribute,
  Password AS value,
  ':=' AS op
FROM users
WHERE COALESCE(is_active, 1) = 1
"""


def main() -> None:
    cfg = get_db_config()
    if not cfg:
        print("ERROR: DB no configurada (.env.local)")
        sys.exit(1)
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute("SHOW COLUMNS FROM users LIKE 'is_active'")
            if not cur.fetchone():
                cur.execute(
                    """
                    ALTER TABLE users
                    ADD COLUMN is_active TINYINT(1) NOT NULL DEFAULT 1
                    COMMENT '0 = no autentica en RADIUS'
                    """
                )
                print("OK: columna users.is_active creada")
            else:
                print("OK: columna users.is_active ya existe")
            for stmt in RADCHECK_VIEW.strip().split(";"):
                s = stmt.strip()
                if s:
                    cur.execute(s)
            print("OK: vista radcheck actualizada (solo activos)")
        conn.commit()
    print("Migracion users.is_active completada.")


if __name__ == "__main__":
    main()
