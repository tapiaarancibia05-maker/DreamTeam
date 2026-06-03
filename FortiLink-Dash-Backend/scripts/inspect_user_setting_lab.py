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
ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/setting")
s = res.get("results") or res
print(json.dumps(s, indent=2)[:2000])
