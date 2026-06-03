#!/usr/bin/env python3
"""Crea usuario local Forti + grupo temporal para validar portal cautivo."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

LOCAL_USER = "cri.tapiaa@duocuc"
LOCAL_PASS = "Duoc.2026"
LOCAL_GROUP = "FL_LOCAL_CP"
TEST_IFACE = "lan3"


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("FortiGate no configurado")

    body_u = {"name": LOCAL_USER, "passwd": LOCAL_PASS, "status": "enable"}
    ok, st, _, raw = fortigate_json(cfg, "POST", "/api/v2/cmdb/user/local", body_u)
    if not ok and st != 500:
        ok, st, _, raw = fortigate_json(cfg, "PUT", f"/api/v2/cmdb/user/local/{LOCAL_USER}", body_u)
    print(f"user local -> {st} ok={ok}")
    if not ok:
        print(raw[:400])

    ok, st, _, raw = fortigate_json(cfg, "GET", f"/api/v2/cmdb/user/group/{LOCAL_GROUP}")
    if not ok:
        body_g = {
            "name": LOCAL_GROUP,
            "group-type": "firewall",
            "member": [{"name": LOCAL_USER}],
        }
        ok, st, _, raw = fortigate_json(cfg, "POST", "/api/v2/cmdb/user/group", body_g)
        print(f"POST group {LOCAL_GROUP} -> {st} ok={ok}")
    else:
        ok, st, _, raw = fortigate_json(
            cfg,
            "PUT",
            f"/api/v2/cmdb/user/group/{LOCAL_GROUP}",
            {"group-type": "firewall", "member": [{"name": LOCAL_USER}]},
        )
        print(f"PUT group {LOCAL_GROUP} -> {st} ok={ok}")
    if not ok:
        print(raw[:400])

    ok, st, _, raw = fortigate_json(
        cfg,
        "PUT",
        f"/api/v2/cmdb/system/interface/{TEST_IFACE}",
        {"security-mode": "captive-portal", "security-groups": [{"name": LOCAL_GROUP}]},
    )
    print(f"interface {TEST_IFACE} -> {LOCAL_GROUP}: {st} ok={ok}")

    ok, st, _, raw = fortigate_json(
        cfg,
        "PUT",
        "/api/v2/cmdb/firewall/policy/7",
        {"groups": [{"name": LOCAL_GROUP}]},
    )
    print(f"policy 7 -> {LOCAL_GROUP}: {st} ok={ok}")

    ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/user/group/{LOCAL_GROUP}")
    g = (res.get("results") or res)
    if isinstance(g, list):
        g = g[0]
    print("GROUP:", json.dumps({k: g.get(k) for k in ("member", "match", "password", "user-id")}, indent=2))


if __name__ == "__main__":
    main()
