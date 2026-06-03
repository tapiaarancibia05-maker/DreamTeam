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
for pid in (3, 4, 5, 6, 7, 8):
    ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/firewall/policy/{pid}")
    p = (res.get("results") or res)[0] if res else {}
    print(
        pid,
        p.get("name"),
        "nat=",
        p.get("nat"),
        "sec=",
        p.get("security-mode"),
        "groups=",
        [g.get("name") for g in (p.get("groups") or [])],
        "action=",
        p.get("action"),
    )
