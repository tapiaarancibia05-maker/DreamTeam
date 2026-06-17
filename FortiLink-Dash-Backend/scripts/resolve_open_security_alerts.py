#!/usr/bin/env python3
"""Marca como resolved todas las alertas open/acked (detener demos / limpieza)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env
from app.db import db_connection, get_db_config


def main() -> None:
    load_env()
    with db_connection(get_db_config()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE security_alerts
                SET status = 'resolved',
                    resolved_at = NOW(),
                    resolved_by = 'ops-stop',
                    note = CONCAT(COALESCE(note, ''), ' [cerrada: detener alertas]')
                WHERE status IN ('open', 'acked')
                """
            )
            n = cur.rowcount
        conn.commit()
    print(f"OK resolved={n}")


if __name__ == "__main__":
    main()
