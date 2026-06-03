#!/usr/bin/env python3
"""Grupo cautivo FortiOS 6.2: match contra servidor RADIUS (todos los usuarios)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

GROUP = "RDS_CAPTIVE_GROUP"
RADIUS = "RDS_RADIUS"


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("no cfg")

    # FortiOS 6.2: member (servidor RADIUS) + match (server-name/group-name) juntos.
    body = {
        "group-type": "firewall",
        "member": [{"name": RADIUS}],
        "match": [
            {
                "id": 1,
                "server-name": RADIUS,
                "group-name": "*",
            }
        ],
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", f"/api/v2/cmdb/user/group/{GROUP}", body)
    print(f"PUT match RADIUS -> {st} ok={ok}")
    if not ok:
        print(raw[:800])

    ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/user/group/{GROUP}")
    print(json.dumps(res, indent=2)[:2000])


if __name__ == "__main__":
    main()
