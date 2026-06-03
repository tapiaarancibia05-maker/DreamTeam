#!/usr/bin/env python3
"""Sincroniza secreto RADIUS en FortiGate lab."""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

SECRET = os.environ.get("RADIUS_SECRET", "FortiLink_Radius_Lab_2025!")


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("FortiGate no configurado")
    body = {
        "server": "192.168.1.110",
        "radius-port": 1812,
        "secret": SECRET,
        "nas-ip": "0.0.0.0",
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", "/api/v2/cmdb/user/radius/RDS_RADIUS", body)
    print(f"PUT RDS_RADIUS secret -> {st} ok={ok}")
    if not ok:
        print(raw[:500])
        sys.exit(1)


if __name__ == "__main__":
    main()
