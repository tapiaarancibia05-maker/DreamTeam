#!/usr/bin/env python3
"""Configura servidor RADIUS en FortiGate apuntando al backend lab (.110)."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

RADIUS_NAME = os.environ.get("FORTILINK_RADIUS_NAME", "RDS_RADIUS")
RADIUS_SERVER = os.environ.get("FORTILINK_RADIUS_SERVER", "192.168.1.110")
RADIUS_SECRET = os.environ.get("FORTILINK_RADIUS_SECRET", "FortiLink_Radius_Lab_2025!")
RADIUS_PORT = int(os.environ.get("FORTILINK_RADIUS_PORT", "1812"))


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        print("FortiGate no configurado en .env.local")
        sys.exit(1)

    body = {
        "name": RADIUS_NAME,
        "server": RADIUS_SERVER,
        "secret": RADIUS_SECRET,
        "authport": RADIUS_PORT,
        "acctport": RADIUS_PORT + 1,
        "rsso": "disable",
        "secondary-server": "",
        "secondary-secret": "",
    }
    ok, status, res, raw = fortigate_json(
        cfg, "PUT", f"/api/v2/cmdb/user/radius/{RADIUS_NAME}", body
    )
    print("PUT radius", status, ok)
    if res:
        print(json.dumps(res, indent=2)[:600])
    if not ok:
        print(raw[:800])
        sys.exit(1)

    ok2, _, after, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/user/radius/{RADIUS_NAME}")
    if after:
        r = (after.get("results") or after)
        if isinstance(r, list):
            r = r[0] if r else {}
        print("Config:", json.dumps(r, indent=2)[:500])


if __name__ == "__main__":
    main()
