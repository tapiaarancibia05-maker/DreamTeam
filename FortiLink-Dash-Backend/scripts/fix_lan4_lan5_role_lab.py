#!/usr/bin/env python3
"""Estado enlace LAN + fix role lan4/lan5."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

IFACES = ("lan", "lan2", "lan3", "lan4", "lan5")


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("no cfg")

    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/monitor/system/interface")
    print("=== LINK STATUS ===")
    data = res.get("results") if isinstance(res, dict) else res
    if isinstance(data, dict):
        data = data.values() if hasattr(data, "values") else [data]
    if isinstance(data, list):
        for iface in data:
            if not isinstance(iface, dict):
                continue
            name = iface.get("name", "")
            if name in IFACES:
                print(
                    f"{name:5} link={iface.get('link')} speed={iface.get('speed')} "
                    f"status={iface.get('status')} rx={iface.get('rx_bytes')} tx={iface.get('tx_bytes')}"
                )

    print("\n=== FIX lan4/lan5 role=lan ===")
    for iface in ("lan4", "lan5"):
        ok, st, _, raw = fortigate_json(
            cfg,
            "PUT",
            f"/api/v2/cmdb/system/interface/{iface}",
            {"role": "lan"},
        )
        print(f"PUT {iface} role=lan -> {st} ok={ok}")
        if not ok:
            print(raw[:300])

    print("\n=== AFTER ===")
    for iface in IFACES:
        ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/system/interface/{iface}")
        r = (res.get("results") or res)[0]
        print(f"{iface:5} role={r.get('role')} status={r.get('status')} sec={r.get('security-mode')}")


if __name__ == "__main__":
    main()
