#!/usr/bin/env python3
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

load_env()
cfg = get_fortigate_config()
for pid in [5]:
    ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/firewall/policy/{pid}")
    p = (res.get("results") or res)
    if isinstance(p, list):
        p = p[0]
    keys = [k for k in p if "redirect" in k.lower() or "auth" in k.lower()]
    print(json.dumps({k: p[k] for k in keys}, indent=2))
ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/setting")
r = (res.get("results") or res)
if isinstance(r, list):
    r = r[0]
keys = [k for k in r if "redirect" in k.lower() or "auth-secure" in k.lower()]
print("user/setting:", json.dumps({k: r[k] for k in keys}, indent=2))
