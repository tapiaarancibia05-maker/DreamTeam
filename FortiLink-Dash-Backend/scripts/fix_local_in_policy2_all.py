#!/usr/bin/env python3
"""Actualiza local-in policy 2: servicio ALL (como policy 1)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import get_fortigate_config, load_env
from app.fortigate_client import fortigate_json

ADDR = "FL_AWS_BACKEND_SSH"
WAN = "wan1"


def main() -> int:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        return 1
    body = {
        "policyid": 2,
        "intf": WAN,
        "srcaddr": [{"name": ADDR}],
        "dstaddr": [{"name": "all"}],
        "action": "accept",
        "service": [{"name": "ALL"}],
        "schedule": "always",
        "status": "enable",
    }
    ok, st, res, raw = fortigate_json(
        cfg, "PUT", "/api/v2/cmdb/firewall/local-in-policy/2", body
    )
    print("PUT policy 2", st, ok)
    if res:
        print(json.dumps(res, indent=2)[:600])
    if not ok:
        print(raw[:400])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
