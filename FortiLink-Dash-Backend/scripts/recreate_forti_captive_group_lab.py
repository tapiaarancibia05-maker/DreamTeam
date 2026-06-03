#!/usr/bin/env python3
"""Recrea RDS_CAPTIVE_GROUP con match RADIUS (FortiOS 6.2 lab)."""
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
POLICY_IDS = (4, 5, 6, 7, 8)


def _group(res: dict) -> dict:
    r = res.get("results") or res
    if isinstance(r, list):
        return r[0] if r else {}
    return r if isinstance(r, dict) else {}


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("FortiGate no configurado")

    ok, st, _, raw = fortigate_json(cfg, "DELETE", f"/api/v2/cmdb/user/group/{GROUP}")
    print(f"DELETE group -> {st} ok={ok}")
    if not ok and st not in (404, 500):
        print(raw[:600])

    body = {
        "name": GROUP,
        "group-type": "firewall",
        "member": [{"name": RADIUS}],
        "match": [{"server-name": RADIUS, "group-name": "*"}],
    }
    ok, st, res, raw = fortigate_json(cfg, "POST", "/api/v2/cmdb/user/group", body)
    print(f"POST new group -> {st} ok={ok}")
    if not ok:
        print(raw[:800])
        # Fallback: member reference (legacy)
        body2 = {
            "name": GROUP,
            "group-type": "firewall",
            "member": [{"name": RADIUS}],
        }
        ok2, st2, _, raw2 = fortigate_json(cfg, "POST", "/api/v2/cmdb/user/group", body2)
        print(f"POST fallback member -> {st2} ok={ok2}")
        if not ok2:
            print(raw2[:800])
            sys.exit(1)

    ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/user/group/{GROUP}")
    g = _group(res)
    print("GROUP:", json.dumps({k: g.get(k) for k in ("member", "match", "group-type", "user-id", "password")}, indent=2))

    for pid in POLICY_IDS:
        ok, st, _, raw = fortigate_json(
            cfg,
            "PUT",
            f"/api/v2/cmdb/firewall/policy/{pid}",
            {"groups": [{"name": GROUP}]},
        )
        print(f"policy {pid} groups -> {st} ok={ok}")
        if not ok:
            print(raw[:200])


if __name__ == "__main__":
    main()
