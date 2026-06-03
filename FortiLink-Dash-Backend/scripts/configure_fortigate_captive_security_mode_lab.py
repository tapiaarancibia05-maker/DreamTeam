#!/usr/bin/env python3
"""Restaura security-mode=captive-portal en políticas del lab (FortiOS 6.2)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

CAPTIVE_POLICY_IDS = (4, 5, 6, 7, 8)


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("FortiGate no configurado")

    # Puerto RADIUS explícito (0 = ambiguo en algunos firmwares)
    ok, st, _, raw = fortigate_json(
        cfg,
        "PUT",
        "/api/v2/cmdb/user/radius/RDS_RADIUS",
        {"radius-port": 1812, "authport": 1812},
    )
    print(f"RDS_RADIUS radius-port=1812 -> {st} ok={ok}")
    if not ok:
        print(raw[:400])

    for pid in CAPTIVE_POLICY_IDS:
        body = {
            "auth-path": "enable",
            "security-mode": "captive-portal",
            "captive-portal-exempt": "disable",
        }
        ok, st, _, raw = fortigate_json(
            cfg, "PUT", f"/api/v2/cmdb/firewall/policy/{pid}", body
        )
        print(f"policy {pid} captive-portal -> {st} ok={ok}")
        if not ok:
            print(raw[:400])

    print("\nVerificacion:")
    for pid in CAPTIVE_POLICY_IDS:
        ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/firewall/policy/{pid}")
        p = (res.get("results") or res) if res else {}
        if isinstance(p, list):
            p = p[0] if p else {}
        print(
            f"  {pid}: security-mode={p.get('security-mode')} "
            f"auth-path={p.get('auth-path')} "
            f"groups={[g.get('name') for g in (p.get('groups') or []) if isinstance(g, dict)]}"
        )


if __name__ == "__main__":
    main()
