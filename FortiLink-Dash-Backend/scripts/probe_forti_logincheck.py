#!/usr/bin/env python3
"""Prueba autenticación HTTPS admin (8443) para posible consola CLI."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env

load_env()
host = (os.getenv("FORTIGATE_SSH_HOST") or "fortidream.fortiddns.com").split(":")[0]
user = os.getenv("FORTIGATE_USERNAME", "admin")
password = os.getenv("FORTIGATE_PASSWORD", "")
port = int(os.getenv("FORTIGATE_HTTPS_PORT", "8443"))

base = f"https://{host}:{port}"
with httpx.Client(verify=False, timeout=20.0) as c:
    r = c.post(
        f"{base}/logincheck",
        data={"username": user, "secretkey": password, "ajax": 1},
    )
    print("logincheck", r.status_code, r.headers.get("set-cookie", "")[:200])
    for path in (
        "/api/v2/monitor/system/status",
        "/api/v2/cmdb/system/interface/wan1",
    ):
        r2 = c.get(f"{base}{path}")
        print(path, r2.status_code, r2.text[:120])
