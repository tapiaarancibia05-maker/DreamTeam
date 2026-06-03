#!/usr/bin/env python3
"""Corrige grupo cautivo: radius-server en lugar de member incorrecto."""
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
        sys.exit("FortiGate no configurado")

    # FortiOS 6.2 lab: member + match juntos (obligatorio para RADIUS cautivo).
    body = {
        "name": GROUP,
        "group-type": "firewall",
        "member": [{"name": RADIUS}],
        "match": [
            {"id": 1, "server-name": RADIUS, "group-name": "*"},
        ],
    }
    ok, st, res, raw = fortigate_json(cfg, "PUT", f"/api/v2/cmdb/user/group/{GROUP}", body)
    print(f"PUT group member+match -> {st} ok={ok}")
    if not ok:
        print(raw[:500])

    ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/user/group/{GROUP}")
    r = (res.get("results") or res) if res else {}
    if isinstance(r, list):
        r = r[0]
    print("after:", json.dumps(r, indent=2)[:800])

    # Ping RADIUS desde Forti
    for target in ("192.168.1.110", "192.168.1.112"):
        ok, st, res, raw = fortigate_json(
            cfg,
            "POST",
            "/api/v2/monitor/system/traceroute",
            {"host": target, "count": 2},
        )
        print(f"traceroute {target}: {st} ok={ok}")
        if res:
            print(json.dumps(res, indent=2)[:400])
        elif raw:
            print(raw[:300])


if __name__ == "__main__":
    main()
