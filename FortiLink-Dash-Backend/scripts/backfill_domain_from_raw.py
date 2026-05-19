#!/usr/bin/env python3
"""Rellena domain desde dstname/hostname en raw_log (ingest histórico sin dstname)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env
from app.db import db_connection, get_db_config
from app.fortigate_syslog_parser import _extract_domain, _parse_kv

BATCH = 2000


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-rows", type=int, default=0, help="0 = sin límite")
    args = parser.parse_args()

    load_env()
    cfg = get_db_config()
    if not cfg:
        print("DB no configurada")
        sys.exit(1)

    updated = 0
    scanned = 0
    last_id = 0
    with db_connection(cfg) as conn:
        while True:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, raw_log FROM traffic_sessions
                    WHERE id > %s
                      AND raw_log IS NOT NULL AND TRIM(raw_log) != ''
                      AND (raw_log LIKE '%%dstname=%%' OR raw_log LIKE '%%dsthostname=%%')
                    ORDER BY id ASC
                    LIMIT %s
                    """,
                    (last_id, BATCH),
                )
                rows = cur.fetchall()
            if not rows:
                break

            last_id = int(rows[-1]["id"])
            batch_updates: list[tuple[str, int]] = []
            for row in rows:
                scanned += 1
                raw = row.get("raw_log") or ""
                fields = _parse_kv(raw)
                domain = _extract_domain(fields)
                if domain and (fields.get("dstname") or fields.get("dsthostname")):
                    batch_updates.append((domain, int(row["id"])))

            if batch_updates:
                with conn.cursor() as cur:
                    cur.executemany(
                        "UPDATE traffic_sessions SET domain = %s WHERE id = %s",
                        batch_updates,
                    )
                conn.commit()
                updated += len(batch_updates)

            print(f"escaneadas={scanned} actualizadas={updated}")
            if args.max_rows and scanned >= args.max_rows:
                break
            if len(rows) < BATCH:
                break

    print(f"Listo. Filas actualizadas: {updated}")


if __name__ == "__main__":
    main()
