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
ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/firewall/policy/5")
p = res.get("results") or res
if isinstance(p, list):
    p = p[0] if p else {}
print(json.dumps(p, indent=2))
