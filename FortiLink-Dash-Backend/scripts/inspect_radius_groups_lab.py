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
for g in ("FL_RADIUS_CP", "RDS_CAPTIVE_GROUP"):
    ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/user/group/{g}")
    x = (res.get("results") or res)
    if isinstance(x, list):
        x = x[0]
    print(
        g,
        json.dumps(
            {k: x.get(k) for k in ("group-type", "member", "match", "user-id", "password")},
            indent=2,
        ),
    )
