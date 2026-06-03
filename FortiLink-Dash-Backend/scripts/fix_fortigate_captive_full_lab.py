#!/usr/bin/env python3
"""Repara portal cautivo: grupo RADIUS + source-ip Forti + secreto."""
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
RADIUS_SERVER = "RDS_RADIUS"
GROUP = "RDS_CAPTIVE_GROUP"
RADIUS_IP = "192.168.1.110"
FORTI_MGMT_IP = "192.168.1.101"


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("FortiGate no configurado")

    # RADIUS: salida por IP de gestión hacia backend .110
    body_r = {
        "server": RADIUS_IP,
        "radius-port": 1812,
        "secret": SECRET,
        "source-ip": FORTI_MGMT_IP,
        "nas-ip": FORTI_MGMT_IP,
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", f"/api/v2/cmdb/user/radius/{RADIUS_SERVER}", body_r)
    print(f"PUT radius/{RADIUS_SERVER} -> {st} ok={ok}")
    if not ok:
        print(raw[:500])

    # Grupo: member + match (FortiOS 6.2 lab)
    body_g = {
        "name": GROUP,
        "group-type": "firewall",
        "member": [{"name": RADIUS_SERVER}],
        "match": [
            {
                "id": 1,
                "server-name": RADIUS_SERVER,
                "group-name": "*",
            }
        ],
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", f"/api/v2/cmdb/user/group/{GROUP}", body_g)
    print(f"PUT group member+match -> {st} ok={ok}")
    if not ok:
        print(raw[:500])

    ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/user/radius/{RADIUS_SERVER}")
    r = (res.get("results") or res)
    if isinstance(r, list):
        r = r[0]
    print("radius:", json.dumps({k: r.get(k) for k in ("server", "source-ip", "nas-ip", "radius-port")}, indent=2))

    ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/user/group/{GROUP}")
    g = (res.get("results") or res)
    if isinstance(g, list):
        g = g[0]
    print("group:", json.dumps({k: g.get(k) for k in ("member", "radius-server", "group-type") if k in g or g.get(k)}, indent=2))

    # Ping desde Forti al RADIUS
    ok, st, res, raw = fortigate_json(
        cfg, "POST", "/api/v2/monitor/system/traceroute", {"host": RADIUS_IP, "count": 2}
    )
    print(f"traceroute {RADIUS_IP}: {st} ok={ok} {str(res or raw)[:200]}")


if __name__ == "__main__":
    main()
