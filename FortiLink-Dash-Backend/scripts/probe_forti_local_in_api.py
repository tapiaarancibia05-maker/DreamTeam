#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import get_fortigate_config, load_env
from app.fortigate_client import fortigate_json

load_env()
cfg = get_fortigate_config()
if not cfg:
    sys.exit(1)
for path in (
    "/api/v2/cmdb/firewall/local-in-policy",
    "/api/v2/cmdb/system/admin/Dream",
    "/api/v2/cmdb/system/admin/admin",
):
    ok, st, res, raw = fortigate_json(cfg, "GET", path)
    print(path, "status", st, "ok", ok)
    if res:
        print(json.dumps(res, indent=2)[:2000])
    elif raw:
        print(raw[:400])
