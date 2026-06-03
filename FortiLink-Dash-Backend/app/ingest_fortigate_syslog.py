#!/usr/bin/env python3
"""Ingest FortiGate syslog file into traffic_sessions (run on syslog server or backend with log path)."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

# Allow running as script from repo root or scripts/
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import load_env
from app.db import db_connection, get_db_config
from app.fortigate_syslog_parser import parse_log_line

DEFAULT_LOG = "/var/log/fortigate/fortigate.log"
SOURCE_KEY = "fortigate.log"
BATCH_SIZE = 500


def _get_cursor(conn, source: str) -> int:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT byte_offset FROM ingest_cursor WHERE source_key=%s",
            (source,),
        )
        row = cur.fetchone()
        return int(row["byte_offset"]) if row else 0


def _set_cursor(conn, source: str, offset: int, lines: int) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO ingest_cursor (source_key, byte_offset, lines_processed)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE
              byte_offset=VALUES(byte_offset),
              lines_processed=lines_processed + VALUES(lines_processed)
            """,
            (source, offset, lines),
        )


def ingest(log_path: Path, reset: bool = False, max_lines: int | None = None) -> dict:
    cfg = get_db_config()
    if not cfg:
        raise RuntimeError("DB_* env vars required")

    if not log_path.exists():
        raise FileNotFoundError(log_path)

    inserted = 0
    parsed = 0
    skipped = 0

    file_size = log_path.stat().st_size

    with db_connection(cfg) as conn:
        start_offset = 0 if reset else _get_cursor(conn, SOURCE_KEY)
        # Tras rotación/truncado del log el cursor puede quedar > tamaño del archivo → parsed=0
        if start_offset > file_size:
            start_offset = 0

        with log_path.open("rb") as f:
            if start_offset:
                f.seek(start_offset)

            batch: list[dict] = []
            lines_read = 0

            while True:
                if max_lines and lines_read >= max_lines:
                    break
                raw = f.readline()
                if not raw:
                    break
                lines_read += 1
                line = raw.decode("utf-8", errors="ignore")
                row = parse_log_line(line)
                if not row:
                    skipped += 1
                    continue
                parsed += 1
                batch.append(row)

                if len(batch) >= BATCH_SIZE:
                    inserted += _flush_batch(conn, batch)
                    batch.clear()

            if batch:
                inserted += _flush_batch(conn, batch)

            new_offset = f.tell()

        _set_cursor(conn, SOURCE_KEY, new_offset, lines_read)
        conn.commit()

    return {
        "inserted": inserted,
        "parsed": parsed,
        "skipped": skipped,
        "byte_offset": new_offset,
    }


def _flush_batch(conn, batch: list[dict]) -> int:
    sql = """
        INSERT INTO traffic_sessions (
          session_id, event_ts, src_ip, src_name, src_mac, dst_ip, dst_port,
          src_intf, dst_intf, service, domain, protocol, action, user_name,
          sent_bytes, rcvd_bytes, sent_pkt, rcvd_pkt, duration, policy_id, raw_log
        ) VALUES (
          %(session_id)s, %(event_ts)s, %(src_ip)s, %(src_name)s, %(src_mac)s, %(dst_ip)s, %(dst_port)s,
          %(src_intf)s, %(dst_intf)s, %(service)s, %(domain)s, %(protocol)s, %(action)s, %(user_name)s,
          %(sent_bytes)s, %(rcvd_bytes)s, %(sent_pkt)s, %(rcvd_pkt)s, %(duration)s, %(policy_id)s, %(raw_log)s
        )
    """
    with conn.cursor() as cur:
        cur.executemany(sql, batch)
    return len(batch)


def main() -> None:
    load_env()
    parser = argparse.ArgumentParser(description="Ingest FortiGate syslog into RDS")
    parser.add_argument(
        "--log-path",
        default=os.getenv("SYSLOG_FORTIGATE_PATH", DEFAULT_LOG),
        help="Path to fortigate.log",
    )
    parser.add_argument("--reset", action="store_true", help="Re-read from start of file")
    parser.add_argument("--max-lines", type=int, default=None, help="Limit lines per run")
    args = parser.parse_args()

    result = ingest(Path(args.log_path), reset=args.reset, max_lines=args.max_lines)
    print(result)


if __name__ == "__main__":
    main()
