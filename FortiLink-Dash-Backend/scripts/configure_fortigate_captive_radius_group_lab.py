#!/usr/bin/env python3
"""Asocia el grupo cautivo del FortiGate al servidor RADIUS RDS (lab)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

GROUP_NAME = "RDS_CAPTIVE_GROUP"
RADIUS_NAME = "RDS_RADIUS"


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        print("FortiGate no configurado")
        sys.exit(1)

    # FortiOS 6.2: member + match RADIUS (solo member no envía tráfico RADIUS).
    body = {
        "name": GROUP_NAME,
        "group-type": "firewall",
        "member": [{"name": RADIUS_NAME}],
        "match": [
            {
                "id": 1,
                "server-name": RADIUS_NAME,
                "group-name": "*",
            }
        ],
    }
    ok, status, res, raw = fortigate_json(
        cfg, "PUT", f"/api/v2/cmdb/user/group/{GROUP_NAME}", body
    )
    print(f"PUT user/group/{GROUP_NAME} -> {status} ok={ok}")
    if res:
        print(json.dumps(res, indent=2)[:800])
    if not ok:
        print(raw[:800])
        # Intento alternativo (algunos firmwares)
        body2 = {"radius-server": RADIUS_NAME}
        ok2, st2, res2, raw2 = fortigate_json(
            cfg, "PUT", f"/api/v2/cmdb/user/group/{GROUP_NAME}", body2
        )
        print(f"PUT radius-server only -> {st2} ok={ok2}")
        if not ok2:
            print(raw2[:800])
        sys.exit(0 if ok2 else 1)

    ok_g, _, after, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/user/group/{GROUP_NAME}")
    if after:
        r = after.get("results") or after
        if isinstance(r, list) and r:
            r = r[0]
        print("Config actual:", json.dumps(r, indent=2)[:1000])


if __name__ == "__main__":
    main()
