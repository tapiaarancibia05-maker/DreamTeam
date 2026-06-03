#!/usr/bin/env python3
"""Lab: redirect HTTP (sin TLS) + syslog UDP hacia .111."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

REDIRECT = os.environ.get(
    "FORTILINK_CAPTIVE_REDIRECT_URL", "http://192.168.1.110:8000/conexion-exitosa"
)
REDIRECT_ADDR = os.environ.get("FORTILINK_CAPTIVE_REDIRECT_ADDR", "192.168.1.110")
SYSLOG_SERVER = os.environ.get("FORTILINK_SYSLOG_SERVER", "192.168.1.111")
CAPTIVE_POLICY_IDS = (4, 5, 6, 7, 8)


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("FortiGate no configurado")

    body = {
        "auth-secure-http": "disable",
        "auth-redirect-addr": REDIRECT_ADDR,
        "redirect-url": REDIRECT,
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", "/api/v2/cmdb/user/setting", body)
    print(f"user/setting auth-secure-http=disable -> {st} ok={ok}")
    if not ok:
        print(raw[:500])

    for pid in CAPTIVE_POLICY_IDS:
        ok, st, _, raw = fortigate_json(
            cfg,
            "PUT",
            f"/api/v2/cmdb/firewall/policy/{pid}",
            {
                "auth-redirect-addr": REDIRECT_ADDR,
                "redirect-url": REDIRECT,
                "auth-path": "enable",
            },
        )
        print(f"policy {pid} redirect -> {st} ok={ok}")

    slog = {
        "status": "enable",
        "server": SYSLOG_SERVER,
        "port": "514",
        "mode": "udp",
        "enc-algorithm": "disable",
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", "/api/v2/cmdb/log.syslogd/setting", slog)
    print(f"syslog -> {SYSLOG_SERVER}:514 udp -> {st} ok={ok}")
    if not ok:
        print(raw[:400])

    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/setting")
    r = (res.get("results") or res) if res else {}
    if isinstance(r, list):
        r = r[0]
    print(
        "verify user/setting:",
        json.dumps(
            {k: r.get(k) for k in ("auth-secure-http", "auth-redirect-addr", "redirect-url") if k in r},
            indent=2,
        ),
    )
    ok, _, slog_after, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/log.syslogd/setting")
    sa = (slog_after.get("results") or slog_after) if slog_after else {}
    if isinstance(sa, list):
        sa = sa[0]
    print(
        "verify syslog:",
        json.dumps({k: sa.get(k) for k in ("status", "server", "port", "mode")}, indent=2),
    )


if __name__ == "__main__":
    main()
