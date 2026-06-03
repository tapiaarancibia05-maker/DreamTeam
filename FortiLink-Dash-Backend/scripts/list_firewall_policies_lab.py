#!/usr/bin/env python3
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

load_env()
cfg = get_fortigate_config()
for pid in range(1, 12):
    ok, st, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/firewall/policy/{pid}")
    if not ok:
        continue
    p = (res.get("results") or res)[0]
    srcs = [i.get("name") for i in (p.get("srcintf") or [])]
    if "lan" not in srcs:
        continue
    print(
        pid,
        p.get("name"),
        "action=",
        p.get("action"),
        "auth-path=",
        p.get("auth-path"),
        "exempt=",
        p.get("captive-portal-exempt"),
        "dst=",
        [d.get("name") for d in (p.get("dstaddr") or [])],
        "svc=",
        [s.get("name") for s in (p.get("service") or [])],
    )
