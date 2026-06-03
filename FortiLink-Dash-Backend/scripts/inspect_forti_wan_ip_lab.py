#!/usr/bin/env python3
"""Muestra IP WAN / interfaces monitor para RADIUS source-ip."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("no cfg")

    ok, st, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/system/interface/wan1")
    print("cmdb wan1:", st, json.dumps(res, indent=2)[:800])

    ok, st, res, _ = fortigate_json(
        cfg, "GET", "/api/v2/monitor/system/interface?interface=wan1"
    )
    print("\nmonitor wan1:", st, json.dumps(res, indent=2)[:800])

    ok, st, res, _ = fortigate_json(cfg, "GET", "/api/v2/monitor/system/interface")
    if res:
        results = res.get("results") or res
        if isinstance(results, dict):
            results = [results]
        for iface in results or []:
            name = iface.get("name") or iface.get("interface")
            if name in ("wan1", "wan"):
                print(f"\nmonitor {name}:", json.dumps(iface, indent=2)[:600])


if __name__ == "__main__":
    main()
