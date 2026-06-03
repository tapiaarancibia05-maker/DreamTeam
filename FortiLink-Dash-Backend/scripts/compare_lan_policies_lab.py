#!/usr/bin/env python3
"""Compara interfaces LAN y políticas cautivas."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

INTERFACES = ("lan", "lan2", "lan3", "lan4", "lan5")


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("FortiGate no configurado")

    print("=== INTERFACES ===")
    for iface in INTERFACES:
        ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/system/interface/{iface}")
        r = (res.get("results") or res)[0]
        print(
            f"{iface:5} status={r.get('status'):4} ip={r.get('ip'):22} "
            f"sec={r.get('security-mode')} "
            f"groups={[g.get('name') for g in (r.get('security-groups') or []) if isinstance(g, dict)]} "
            f"role={r.get('role')} type={r.get('type')}"
        )

    print("\n=== POLICIES (lan*) ===")
    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/firewall/policy")
    for p in sorted(res.get("results") or [], key=lambda x: int(x.get("policyid", 0))):
        src = [x.get("name") for x in (p.get("srcintf") or []) if isinstance(x, dict)]
        if not any(s in INTERFACES for s in src):
            continue
        print(
            f"id={p.get('policyid')} {p.get('name')!r} "
            f"status={p.get('status')} action={p.get('action')} "
            f"src={src} dst={[x.get('name') for x in (p.get('dstintf') or []) if isinstance(x, dict)]} "
            f"auth-path={p.get('auth-path')} "
            f"groups={[g.get('name') for g in (p.get('groups') or []) if isinstance(g, dict)]} "
            f"nat={p.get('nat')} "
            f"redirect={p.get('redirect-url')!r}"
        )

    print("\n=== ADDRESS / VIP refs on lan policies ===")
    for p in sorted(res.get("results") or [], key=lambda x: int(x.get("policyid", 0))):
        src = [x.get("name") for x in (p.get("srcintf") or []) if isinstance(x, dict)]
        if not any(s in INTERFACES for s in src):
            continue
        print(
            f"policy {p.get('policyid')}: srcaddr={[a.get('name') for a in (p.get('srcaddr') or []) if isinstance(a, dict)]} "
            f"dstaddr={[a.get('name') for a in (p.get('dstaddr') or []) if isinstance(a, dict)]} "
            f"service={[s.get('name') for s in (p.get('service') or []) if isinstance(s, dict)]}"
        )


if __name__ == "__main__":
    main()
