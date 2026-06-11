#!/usr/bin/env python3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.config import get_fortigate_config, load_env
from app.fortigate_client import fortigate_json

load_env()
cfg = get_fortigate_config()
ok, st, res, raw = fortigate_json(cfg, "GET", "/api/v2/cmdb/system/global")
print("ok", ok, "http", st)
if res:
    rows = res.get("results")
    row = rows[0] if isinstance(rows, list) and rows else res
    if isinstance(row, dict):
        for k in sorted(row):
            if "ssh" in k.lower() or "sport" in k.lower() or "port" in k.lower():
                print(k, row.get(k))
