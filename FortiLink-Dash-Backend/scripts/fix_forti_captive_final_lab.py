#!/usr/bin/env python3
"""Aplica correcciones finales portal cautivo lab."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

SECRET = os.environ.get("RADIUS_SECRET", "FortiLink_Radius_Lab_2025!")
RADIUS = "RDS_RADIUS"
RADIUS_GROUP = "FL_RADIUS_CP"
LOCAL_GROUP = "FL_LOCAL_CP"


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("FortiGate no configurado")

    ok, st, _, raw = fortigate_json(
        cfg, "PUT", "/api/v2/cmdb/user/setting", {"auth-http-basic": "enable"}
    )
    print(f"auth-http-basic enable -> {st} ok={ok}")

    body_r = {
        "server": "192.168.1.110",
        "radius-port": 1812,
        "secret": SECRET,
        "source-ip": "192.168.1.101",
        "nas-ip": "192.168.1.101",
        "auth-type": "pap",
        "all-usergroup": "enable",
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", f"/api/v2/cmdb/user/radius/{RADIUS}", body_r)
    print(f"radius sync -> {st} ok={ok}")

    body_g = {
        "group-type": "firewall",
        "member": [{"name": RADIUS}],
        "match": [{"id": 1, "server-name": RADIUS, "group-name": "*"}],
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", f"/api/v2/cmdb/user/group/{RADIUS_GROUP}", body_g)
    print(f"group {RADIUS_GROUP} -> {st} ok={ok}")

    # lan3 = usuario local (prueba); lan4 = RADIUS
    for iface, group in (("lan3", LOCAL_GROUP), ("lan4", RADIUS_GROUP)):
        ok, st, _, raw = fortigate_json(
            cfg,
            "PUT",
            f"/api/v2/cmdb/system/interface/{iface}",
            {"security-mode": "captive-portal", "security-groups": [{"name": group}]},
        )
        print(f"{iface} -> {group}: {st} ok={ok}")

    ok, st, _, raw = fortigate_json(
        cfg, "PUT", "/api/v2/cmdb/firewall/policy/7", {"groups": [{"name": LOCAL_GROUP}]}
    )
    ok2, st2, _, _ = fortigate_json(
        cfg, "PUT", "/api/v2/cmdb/firewall/policy/4", {"groups": [{"name": RADIUS_GROUP}]}
    )
    print(f"policy 7 (lan3) local -> {st} ok={ok}")
    print(f"policy 4 (lan4) radius -> {st2} ok={ok2}")

    ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/user/group/{RADIUS_GROUP}")
    g = (res.get("results") or res)[0]
    print("RADIUS GROUP:", json.dumps({k: g.get(k) for k in ("member", "match")}, indent=2))


if __name__ == "__main__":
    main()
