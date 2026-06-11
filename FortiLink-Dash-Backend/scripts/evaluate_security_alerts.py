#!/usr/bin/env python3
"""Job periódico: evalúa reglas §9 y crea filas en security_alerts."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env
from app.soc.alert_evaluator import run_all_evaluators


def main() -> None:
    load_env()
    result = run_all_evaluators()
    print(json.dumps(result, indent=2))
    if not result.get("success"):
        sys.exit(1)


if __name__ == "__main__":
    main()
