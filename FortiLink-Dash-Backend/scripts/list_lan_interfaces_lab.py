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
ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/system/interface")
for iface in res.get("results") or []:
    name = iface.get("name") or ""
    if not name.lower().startswith("lan"):
        continue
    print(
        name,
        iface.get("type"),
        iface.get("ip"),
        iface.get("security-mode"),
        "allow=",
        iface.get("allowaccess"),
        "member=",
        iface.get("member"),
    )
