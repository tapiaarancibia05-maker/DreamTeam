#!/usr/bin/env python3
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

load_env()
cfg = get_fortigate_config()

ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/group/RDS_CAPTIVE_GROUP")
print("GROUP FULL:", json.dumps(res, indent=2))

ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/local")
locals_ = (res.get("results") or res) if res else []
print("LOCAL USERS:", [x.get("name") for x in (locals_ if isinstance(locals_, list) else [locals_])][:20])

ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/group/RDS_CAPTIVE_GROUP")
g = (res.get("results") or res)
if isinstance(g, list):
    g = g[0]
print("SUMMARY:", json.dumps({k: g.get(k) for k in ("member", "group-type", "match")}, indent=2))
