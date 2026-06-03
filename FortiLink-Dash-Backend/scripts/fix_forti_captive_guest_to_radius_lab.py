#!/usr/bin/env python3
"""Reemplaza RDS_CAPTIVE_GROUP (modo guest) por grupo firewall RADIUS limpio."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

OLD_GROUP = "RDS_CAPTIVE_GROUP"
NEW_GROUP = "FL_RADIUS_CP"
RADIUS = "RDS_RADIUS"
INTERFACES = ("lan", "lan2", "lan3", "lan4", "lan5")
POLICY_IDS = (4, 5, 6, 7, 8)


def _one(res: dict) -> dict:
    r = res.get("results") or res
    if isinstance(r, list):
        return r[0] if r else {}
    return r if isinstance(r, dict) else {}


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("FortiGate no configurado")

    ok, st, _, raw = fortigate_json(cfg, "GET", f"/api/v2/cmdb/user/group/{NEW_GROUP}")
    if ok:
        print(f"Grupo {NEW_GROUP} ya existe")
    else:
        body = {
            "name": NEW_GROUP,
            "group-type": "firewall",
            "member": [{"name": RADIUS}],
            "match": [{"server-name": RADIUS, "group-name": "*"}],
        }
        ok, st, res, raw = fortigate_json(cfg, "POST", "/api/v2/cmdb/user/group", body)
        print(f"POST {NEW_GROUP} -> {st} ok={ok}")
        if not ok:
            print(raw[:800])
            sys.exit(1)

    g = _one((fortigate_json(cfg, "GET", f"/api/v2/cmdb/user/group/{NEW_GROUP}")[2] or {}))
    print(
        "NEW GROUP:",
        json.dumps(
            {k: g.get(k) for k in ("group-type", "member", "match", "user-id", "password", "email")},
            indent=2,
        ),
    )

    for iface in INTERFACES:
        ok, st, _, raw = fortigate_json(
            cfg,
            "PUT",
            f"/api/v2/cmdb/system/interface/{iface}",
            {
                "security-mode": "captive-portal",
                "security-groups": [{"name": NEW_GROUP}],
            },
        )
        print(f"interface {iface} -> {st} ok={ok}")
        if not ok:
            print(raw[:300])

    for pid in POLICY_IDS:
        ok, st, _, raw = fortigate_json(
            cfg,
            "PUT",
            f"/api/v2/cmdb/firewall/policy/{pid}",
            {"groups": [{"name": NEW_GROUP}]},
        )
        print(f"policy {pid} -> {st} ok={ok}")
        if not ok:
            print(raw[:300])

    ok, st, _, raw = fortigate_json(
        cfg,
        "PUT",
        f"/api/v2/cmdb/user/radius/{RADIUS}",
        {
            "server": "192.168.1.110",
            "radius-port": 1812,
            "source-ip": "192.168.1.101",
            "nas-ip": "192.168.1.101",
            "all-usergroup": "enable",
            "auth-type": "pap",
        },
    )
    print(f"radius tune -> {st} ok={ok}")

    print("\nListo. Prueba login en lan3/lan4 con cri.tapiaa@duocuc / Duoc.2026")


if __name__ == "__main__":
    main()
