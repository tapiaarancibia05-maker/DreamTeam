#!/usr/bin/env python3
"""Prueba API FortiGate usando .env.local del backend lab."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json


def main() -> int:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        print("FORTIGATE_HOST + FORTIGATE_API_KEY requeridos en .env.local")
        return 1

    print(f"Probando https://{cfg.host}/api/v2/monitor/system/status ...")
    ok, status, res, raw = fortigate_json(cfg, "GET", "/api/v2/monitor/system/status")
    if not ok:
        print(f"FALLO HTTP {status}")
        print(raw[:800])
        return 1

    row = res.get("results") if res else {}
    if isinstance(row, list) and row:
        row = row[0]
    print("OK — FortiGate alcanzable")
    print(json.dumps({k: row.get(k) for k in ("hostname", "version", "serial") if row}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
