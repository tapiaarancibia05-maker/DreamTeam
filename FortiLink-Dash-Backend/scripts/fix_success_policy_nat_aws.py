#!/usr/bin/env python3
"""Política 3: NAT + exempt para pantalla conexion-exitosa (backend AWS)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

POLICY_ID = 3


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("no cfg")

    ok, st, _, raw = fortigate_json(
        cfg,
        "PUT",
        f"/api/v2/cmdb/firewall/policy/{POLICY_ID}",
        {
            "nat": "enable",
            "captive-portal-exempt": "enable",
            "auth-path": "disable",
        },
    )
    print(f"policy {POLICY_ID}: {st} ok={ok}")
    if not ok:
        print(raw[:400])


if __name__ == "__main__":
    main()
