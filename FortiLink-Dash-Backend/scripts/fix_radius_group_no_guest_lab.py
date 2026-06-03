#!/usr/bin/env python3
"""Quita modo guest (email/auto-password) del grupo cautivo RADIUS."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

GROUP = "FL_RADIUS_CP"
RADIUS = "RDS_RADIUS"


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("no cfg")

    body = {
        "group-type": "firewall",
        "member": [{"name": RADIUS}],
        "match": [{"id": 1, "server-name": RADIUS, "group-name": "*"}],
        "user-id": "disable",
        "password": "disable",
        "user-name": "enable",
        "email": "disable",
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", f"/api/v2/cmdb/user/group/{GROUP}", body)
    print(f"PUT {GROUP}: {st} ok={ok}")
    if not ok:
        print(raw[:500])
        sys.exit(1)

    ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/user/group/{GROUP}")
    g = (res.get("results") or res)[0]
    print(
        json.dumps(
            {k: g.get(k) for k in ("group-type", "user-id", "password", "user-name", "member")},
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
