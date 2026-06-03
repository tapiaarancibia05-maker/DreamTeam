#!/usr/bin/env python3
"""Diagnóstico profundo portal cautivo FortiGate lab."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json


def dump(label: str, res: dict | None) -> None:
    print(f"\n=== {label} ===")
    if not res:
        print(" (vacío)")
        return
    r = res.get("results") if isinstance(res, dict) else res
    if isinstance(r, list) and len(r) == 1:
        r = r[0]
    print(json.dumps(r, indent=2)[:2500])


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("FortiGate no configurado")

    for path in (
        "/api/v2/cmdb/user/radius/RDS_RADIUS",
        "/api/v2/cmdb/user/group/RDS_CAPTIVE_GROUP",
        "/api/v2/cmdb/firewall/authentication/setting",
        "/api/v2/cmdb/system/global",
    ):
        ok, st, res, raw = fortigate_json(cfg, "GET", path)
        print(f"GET {path} -> {st} ok={ok}")
        if ok:
            dump(path, res)
        else:
            print(raw[:400])

    ok, st, res, _ = fortigate_json(cfg, "GET", "/api/v2/monitor/system/interface?interface=lan,lan2,lan3,lan4,lan5")
    print(f"\nGET interfaces -> {st} ok={ok}")
    if res:
        for iface in res.get("results") or []:
            print(
                f"  {iface.get('name')}: ip={iface.get('ip')} "
                f"status={iface.get('status')} dhcp={iface.get('dhcp_server')}"
            )


if __name__ == "__main__":
    main()
