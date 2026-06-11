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
ok, st, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/system/admin")
print("status", st, "ok", ok)
if not res:
    sys.exit(1)
rows = res.get("results") or []
print("count", len(rows))
for row in rows:
    name = row.get("name") or row.get("q_origin_key")
    acc = row.get("accprofile") or row.get("profileid")
    th = [row.get(f"trusthost{i}") for i in range(1, 6) if row.get(f"trusthost{i}")]
    ssh = row.get("ssh-public-key1") or row.get("ssh-public-key")
    print(json.dumps({"name": name, "accprofile": acc, "trusthosts": th, "has_ssh_key": bool(ssh)}, ensure_ascii=False))
