#!/usr/bin/env python3
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

load_env()
cfg = get_fortigate_config()
for iface in ("lan", "lan2", "lan3", "lan4", "lan5"):
    ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/system/interface/{iface}")
    r = (res.get("results") or res)
    if isinstance(r, list):
        r = r[0]
    print(f"{iface}: ip={r.get('ip')} sec={r.get('security-mode')} type={r.get('type')}")

ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/radius/RDS_RADIUS")
r = (res.get("results") or res)
if isinstance(r, list):
    r = r[0]
print("RDS_RADIUS:", json.dumps({k: r.get(k) for k in ("server", "radius-port", "nas-ip", "secret")}, indent=2))

ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/group/RDS_CAPTIVE_GROUP")
r = (res.get("results") or res)
if isinstance(r, list):
    r = r[0]
print("GROUP:", json.dumps(r, indent=2)[:1200])
