#!/usr/bin/env python3
"""Quita redirect externo roto y restaura portal cautivo funcional."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

RADIUS_GROUP = "FL_RADIUS_CP"
CAPTIVE_POLICY_IDS = (4, 5, 6, 7, 8)
INTERFACES = ("lan", "lan2", "lan3", "lan4", "lan5")
# Tras login, ir a Google (siempre alcanzable). Luego se puede volver a .110 cuando haya ruta.
SAFE_REDIRECT = "http://www.google.com"


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("FortiGate no configurado")

    ok, st, _, raw = fortigate_json(
        cfg,
        "PUT",
        "/api/v2/cmdb/user/setting",
        {
            "auth-secure-http": "disable",
            "auth-http-basic": "disable",
            "auth-redirect-addr": "",
            "redirect-url": SAFE_REDIRECT,
        },
    )
    print(f"user/setting -> {st} ok={ok}")
    if not ok:
        print(raw[:400])

    body_g = {
        "group-type": "firewall",
        "member": [{"name": "RDS_RADIUS"}],
        "match": [{"id": 1, "server-name": "RDS_RADIUS", "group-name": "*"}],
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", f"/api/v2/cmdb/user/group/{RADIUS_GROUP}", body_g)
    print(f"group {RADIUS_GROUP} -> {st} ok={ok}")

    for iface in INTERFACES:
        ok, st, _, raw = fortigate_json(
            cfg,
            "PUT",
            f"/api/v2/cmdb/system/interface/{iface}",
            {
                "security-mode": "captive-portal",
                "security-groups": [{"name": RADIUS_GROUP}],
            },
        )
        print(f"interface {iface} -> {RADIUS_GROUP}: {st} ok={ok}")

    for pid in CAPTIVE_POLICY_IDS:
        ok, st, _, raw = fortigate_json(
            cfg,
            "PUT",
            f"/api/v2/cmdb/firewall/policy/{pid}",
            {
                "groups": [{"name": RADIUS_GROUP}],
                "auth-path": "enable",
                "redirect-url": SAFE_REDIRECT,
                "auth-redirect-addr": "",
            },
        )
        print(f"policy {pid} -> {st} ok={ok}")
        if not ok:
            print(raw[:200])

    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/setting")
    s = res.get("results") or res
    print(
        "VERIFY:",
        json.dumps(
            {k: s.get(k) for k in ("auth-secure-http", "auth-http-basic", "redirect-url")},
            indent=2,
        ),
    )


if __name__ == "__main__":
    main()
