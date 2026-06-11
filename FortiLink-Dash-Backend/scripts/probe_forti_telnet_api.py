#!/usr/bin/env python3
"""Prueba si FortiOS 6.2 permite execute telnet vía API (sin SSH :22)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import get_fortigate_config, load_env
from app.fortigate_client import fortigate_json

load_env()
cfg = get_fortigate_config()
if not cfg:
    sys.exit("FortiGate no configurado")

bodies = [
    ("get system status", {"commands": ["get system status"]}),
    ("execute telnet", {"commands": ["execute telnet 192.168.50.10 23"]}),
    ("command single", {"command": "get system status"}),
]

for label, body in bodies:
    ok, status, data, raw = fortigate_json(
        cfg, "POST", "/api/v2/monitor/system/config/execute", body
    )
    print(f"--- {label} ---")
    print("ok", ok, "http", status)
    print(raw[:800].replace("\n", " "))
