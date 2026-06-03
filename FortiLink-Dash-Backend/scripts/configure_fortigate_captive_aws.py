#!/usr/bin/env python3
"""Portal cautivo AWS: RADIUS -> backend EC2, redirect pagina exito."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

RADIUS_NAME = os.environ.get("FORTILINK_RADIUS_NAME", "RDS_RADIUS")
RADIUS_SERVER = os.environ.get("FORTILINK_RADIUS_SERVER", "34.231.132.86")
RADIUS_SECRET = os.environ.get("FORTILINK_RADIUS_SECRET", "FortiLink_Radius_Lab_2025!")
RADIUS_GROUP = os.environ.get("FORTILINK_RADIUS_GROUP", "FL_RADIUS_CP")
REDIRECT = os.environ.get(
    "FORTILINK_CAPTIVE_REDIRECT",
    f"http://{RADIUS_SERVER}:8000/conexion-exitosa",
)


def main() -> int:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        print("FortiGate no configurado")
        return 1

    rb = {
        "name": RADIUS_NAME,
        "server": RADIUS_SERVER,
        "secret": RADIUS_SECRET,
        "authport": 1812,
        "acctport": 1813,
        "rsso": "disable",
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", f"/api/v2/cmdb/user/radius/{RADIUS_NAME}", rb)
    print(f"RADIUS {RADIUS_NAME} -> {RADIUS_SERVER}: {st} ok={ok}")
    if not ok:
        print(raw[:500])
        return 1

    ok, st, _, _ = fortigate_json(
        cfg,
        "PUT",
        "/api/v2/cmdb/user/setting",
        {
            "auth-secure-http": "disable",
            "auth-http-basic": "enable",
            "redirect-url": REDIRECT,
        },
    )
    print(f"user/setting redirect -> {st} ok={ok} url={REDIRECT}")

    gb = {
        "group-type": "firewall",
        "member": [{"name": RADIUS_NAME}],
        "match": [{"server-name": RADIUS_NAME, "group-name": "*"}],
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", f"/api/v2/cmdb/user/group/{RADIUS_GROUP}", gb)
    print(f"group {RADIUS_GROUP} -> {st} ok={ok}")
    if not ok:
        print(raw[:400])

    ok2, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/user/radius/{RADIUS_NAME}")
    if res:
        r = (res.get("results") or [res])[0] if isinstance(res.get("results"), list) else res
        if isinstance(r, list) and r:
            r = r[0]
        print("Verificado:", json.dumps({"server": r.get("server"), "authport": r.get("authport")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
