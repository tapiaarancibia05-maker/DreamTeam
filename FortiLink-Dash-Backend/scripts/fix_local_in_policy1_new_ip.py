#!/usr/bin/env python3
"""Apunta local-in policy 1 (ALL) a la IP actual del backend AWS."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import os

from app.config import get_fortigate_config, load_env
from app.fortigate_client import fortigate_json

ADDR = "FL_AWS_BACKEND_SSH"


def main() -> int:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        return 1
    body = {
        "policyid": 1,
        "intf": "wan1",
        "srcaddr": [{"name": ADDR}],
        "dstaddr": [{"name": "all"}],
        "action": "accept",
        "service": [{"name": "ALL"}],
        "schedule": "always",
        "status": "enable",
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", "/api/v2/cmdb/firewall/local-in-policy/1", body)
    print(f"PUT policy 1 -> {ADDR}: {st} ok={ok}")
    if not ok:
        print(raw[:400])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
