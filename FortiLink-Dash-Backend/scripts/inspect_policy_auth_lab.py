#!/usr/bin/env python3
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

load_env()
cfg = get_fortigate_config()
for pid in [7, 8]:
    ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/firewall/policy/{pid}")
    p = (res.get("results") or res)
    if isinstance(p, list):
        p = p[0]
    keys = sorted(k for k in p if any(x in k.lower() for x in ("auth", "radius", "group", "portal", "captive", "redirect")))
    print(f"policy {pid}:", json.dumps({k: p[k] for k in keys}, indent=2))

ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/setting")
print("user/setting:", json.dumps(res, indent=2)[:2500])
