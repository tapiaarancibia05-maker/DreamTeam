#!/usr/bin/env python3
"""Habilita portal cautivo en interfaces LAN del FortiGate lab."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

LAN_IFACES = ("lan", "lan2", "lan3", "lan4", "lan5")
GROUP = "RDS_CAPTIVE_GROUP"


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("FortiGate no configurado")

    for iface in LAN_IFACES:
        body = {
            "security-mode": "captive-portal",
            "security-groups": [{"name": GROUP}],
        }
        ok, st, _, raw = fortigate_json(
            cfg, "PUT", f"/api/v2/cmdb/system/interface/{iface}", body
        )
        print(f"interface {iface} captive-portal -> {st} ok={ok}")
        if not ok:
            print(raw[:500])

    print("\nVerificacion interfaces:")
    for iface in LAN_IFACES:
        ok, _, res, _ = fortigate_json(
            cfg, "GET", f"/api/v2/cmdb/system/interface/{iface}"
        )
        r = (res.get("results") or res) if res else {}
        if isinstance(r, list):
            r = r[0] if r else {}
        sg = r.get("security-groups") or r.get("security-group") or []
        print(
            f"  {iface}: security-mode={r.get('security-mode')} "
            f"security-groups={sg}"
        )


if __name__ == "__main__":
    main()
