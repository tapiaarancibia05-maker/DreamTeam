#!/usr/bin/env python3
"""Relee fortigate.log e inserta solo eventos auth de usuario (sin resetear cursor)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env
from app.db import db_connection, get_db_config
from app.fortigate_syslog_parser import parse_user_auth_line

DEFAULT_LOG = "/var/log/fortigate/fortigate.log"
BATCH = 500


def main() -> None:
    load_env()
    parser = argparse.ArgumentParser()
    parser.add_argument("--log-path", default=DEFAULT_LOG)
    args = parser.parse_args()
    log_path = Path(args.log_path)
    cfg = get_db_config()
    if not cfg or not log_path.exists():
        sys.exit(1)

    inserted = 0
    parsed = 0
    batch: list[dict] = []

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

    with db_connection(cfg) as conn:
        with log_path.open("rb") as f:
            for raw in f:
                line = raw.decode("utf-8", errors="ignore")
                row = parse_user_auth_line(line)
                if not row:
                    continue
                parsed += 1
                batch.append(row)
                if len(batch) >= BATCH:
                    with conn.cursor() as cur:
                        cur.executemany(sql, batch)
                    inserted += len(batch)
                    batch.clear()
        if batch:
            with conn.cursor() as cur:
                cur.executemany(sql, batch)
            inserted += len(batch)
        conn.commit()

    print({"parsed": parsed, "inserted": inserted})


if __name__ == "__main__":
    main()
