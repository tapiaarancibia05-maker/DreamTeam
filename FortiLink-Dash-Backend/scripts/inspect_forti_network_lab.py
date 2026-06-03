#!/usr/bin/env python3
"""Lista interfaces Forti y verifica FL_RADIUS_CP en lan3/lan4."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("no cfg")

    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/system/interface")
    print("=== INTERFACES ===")
    for iface in res.get("results") or []:
        name = iface.get("name")
        ip = iface.get("ip") or ""
        print(f"{name:15} ip={ip:22} sec={iface.get('security-mode')} groups={iface.get('security-groups')}")

    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/group/FL_RADIUS_CP")
    g = (res.get("results") or res)
    if isinstance(g, list):
        g = g[0]
    print("\n=== FL_RADIUS_CP ===")
    print(json.dumps(g, indent=2)[:1500])

    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/monitor/router/ipv4")
    print("\n=== ROUTES (first 20) ===")
    routes = res.get("results") if res else []
    if isinstance(routes, list):
        for r in routes[:20]:
            print(r.get("ip_mask"), "via", r.get("gateway"), "dev", r.get("interface"))


if __name__ == "__main__":
    main()
