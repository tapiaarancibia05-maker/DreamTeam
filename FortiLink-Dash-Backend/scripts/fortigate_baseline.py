#!/usr/bin/env python3
"""
CLI baseline SOC — FortiLink Dash.

Usa FortiLink-Dash-Backend/.env.local (FORTIGATE_HOST, FORTIGATE_API_KEY, Dream).

  python scripts/fortigate_baseline.py --status
  python scripts/fortigate_baseline.py --export-api
  python scripts/fortigate_baseline.py
"""

from __future__ import annotations

import sys
from pathlib import Path

if sys.platform == "win32":
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from app.soc.bootstrap import ensure_installed


def main() -> int | None:
    core = ensure_installed()
    return core.main()


if __name__ == "__main__":
    raise SystemExit(main() or 0)
