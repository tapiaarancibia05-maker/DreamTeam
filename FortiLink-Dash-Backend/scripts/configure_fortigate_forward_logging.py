#!/usr/bin/env python3
"""Habilita logging de tráfico forward en políticas lan/lan2/lan3 → wan1 (FortiOS API)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

POLICY_IDS = (5, 6, 7)
SRC_INTERFACES = ("lan", "lan2", "lan3")


def _policy_list(cfg) -> list[dict]:
    ok, _, res, raw = fortigate_json(cfg, "GET", "/api/v2/cmdb/firewall/policy")
    if not ok or not res:
        print("GET policies failed:", raw[:500])
        return []
    return res.get("results") or []


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        print("FortiGate no configurado")
        sys.exit(1)

    policies = _policy_list(cfg)
    targets = [p for p in policies if int(p.get("policyid", -1)) in POLICY_IDS]
    if not targets:
        targets = [
            p
            for p in policies
            if any(
                (i.get("name") or i) in SRC_INTERFACES
                for i in (p.get("srcintf") or [])
                if isinstance(i, dict)
            )
            and any(
                (i.get("name") or i) == "wan1"
                for i in (p.get("dstintf") or [])
                if isinstance(i, dict)
            )
        ]

    print(f"Políticas a actualizar: {len(targets)}")
    updated = 0
    for p in targets:
        pid = p.get("policyid")
        name = p.get("name", "")
        src = [x.get("name") for x in (p.get("srcintf") or []) if isinstance(x, dict)]
        print(f"\n--- policy {pid} ({name}) src={src}")
        print("  antes logtraffic=", p.get("logtraffic"), "logtraffic-start=", p.get("logtraffic-start"))

        body = {
            "logtraffic": "all",
            "logtraffic-start": "enable",
        }
        ok, status, res, raw = fortigate_json(
            cfg, "PUT", f"/api/v2/cmdb/firewall/policy/{pid}", body
        )
        print(f"  PUT {status} ok={ok}")
        if not ok:
            print(" ", raw[:400])
            continue
        updated += 1

        ok2, _, after, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/firewall/policy/{pid}")
        if after and after.get("results"):
            r = after["results"]
            if isinstance(r, list):
                r = r[0] if r else {}
            print(
                "  después logtraffic=",
                r.get("logtraffic"),
                "logtraffic-start=",
                r.get("logtraffic-start"),
                "groups=",
                [g.get("name") for g in (r.get("groups") or []) if isinstance(g, dict)],
            )

    # Log settings: asegurar que traffic forward se envía por syslog
    ok, _, logset, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/log/eventfilter")
    if logset:
        print("\nlog/eventfilter sample:", json.dumps(logset, indent=2)[:400])

    print(f"\nActualizadas: {updated}/{len(targets)}")
    sys.exit(0 if updated else 1)


if __name__ == "__main__":
    main()
