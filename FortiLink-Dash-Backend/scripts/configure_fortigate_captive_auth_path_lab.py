#!/usr/bin/env python3
"""Habilita auth-path en políticas cautivas del lab (FortiOS 6.2)."""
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
    for pid in CAPTIVE_POLICY_IDS:
        body = {"auth-path": "enable"}
        ok, st, _, raw = fortigate_json(
            cfg, "PUT", f"/api/v2/cmdb/firewall/policy/{pid}", body
        )
        print(f"policy {pid} auth-path=enable -> {st} ok={ok}")
        if not ok:
            print(raw[:400])


if __name__ == "__main__":
    main()
