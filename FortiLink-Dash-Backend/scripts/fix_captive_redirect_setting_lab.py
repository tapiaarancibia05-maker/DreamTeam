#!/usr/bin/env python3
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

REDIRECT = "http://www.google.com"
load_env()
cfg = get_fortigate_config()
fortigate_json(
    cfg,
    "PUT",
    "/api/v2/cmdb/user/setting",
    {"redirect-url": REDIRECT, "auth-http-basic": "disable"},
)
fortigate_json(
    cfg,
    "PUT",
    "/api/v2/cmdb/firewall/policy/3",
    {"captive-portal-exempt": "enable", "nat": "enable"},
)
_, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/setting")
s = res.get("results") or res
print(json.dumps({k: s.get(k) for k in ("redirect-url", "auth-http-basic")}, indent=2))
