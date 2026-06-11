#!/usr/bin/env python3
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
base = f"https://{host}:8443"

paths = [
    "/api/v2/exec",
    "/api/v2/exec?action=cli",
    "/api/v2/monitor/system/config/backup?scope=global",
    "/remote/ssh",
    "/api/v2/cmdb/system/admin",
]

with httpx.Client(verify=False, timeout=15.0) as c:
    c.post(f"{base}/logincheck", data={"username": user, "secretkey": password, "ajax": 1})
    for p in paths:
        for method in ("GET", "POST"):
            try:
                r = c.request(method, f"{base}{p}", json={"command": "get system status"} if method == "POST" else None)
                print(method, p, r.status_code, r.text[:80].replace("\n", " "))
            except Exception as exc:
                print(method, p, "ERR", exc)
