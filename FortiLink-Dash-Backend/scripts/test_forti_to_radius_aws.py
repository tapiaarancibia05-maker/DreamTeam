#!/usr/bin/env python3
"""Prueba conectividad Forti -> backend AWS (RADIUS)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

TARGET = "34.231.132.86"


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("no cfg")

    for label, path, body in (
        ("ping", "/api/v2/monitor/system/csf/ping", {"host": TARGET, "count": 3}),
        (
            "traceroute",
            "/api/v2/monitor/system/traceroute",
            {"host": TARGET, "max-hop": 15},
        ),
    ):
        ok, st, res, raw = fortigate_json(cfg, "POST", path, body)
        print(f"\n=== {label} {TARGET} -> HTTP {st} ok={ok} ===")
        print(json.dumps(res or raw, indent=2)[:1500] if ok else (raw or "")[:500])


if __name__ == "__main__":
    main()
