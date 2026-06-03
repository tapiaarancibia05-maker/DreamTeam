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
for pid in (4, 5, 6, 7, 8):
    ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/firewall/policy/{pid}")
    p = (res.get("results") or res)[0]
    svc = [s.get("name") for s in (p.get("service") or []) if isinstance(s, dict)]
    print(
        pid,
        p.get("name"),
        "svc=",
        svc or "ALL",
        "dns-filter=",
        p.get("dns-filter"),
        "webfilter=",
        p.get("webfilter-profile"),
        "utm-status=",
        p.get("utm-status"),
    )
