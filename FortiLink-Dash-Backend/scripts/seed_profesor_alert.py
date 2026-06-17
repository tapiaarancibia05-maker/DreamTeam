#!/usr/bin/env python3
"""Alerta manual de demo: Profesor en linea."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env
from app.security_alerts_store import insert_alert


def main() -> None:
    load_env()
    aid = insert_alert(
        alert_type="manual_demo",
        rule_id="V2",
        severity="high",
        user_label="profesor",
        src_ip="203.0.113.1",
        target="profesor-en-linea",
        message="Profesor en linea",
        source="manual",
        dedup_minutes=1,
    )
    if not aid:
        print("SKIP: duplicado reciente (ejecute de nuevo en 1 min)")
        sys.exit(1)
    print(f"OK alert_id={aid}")


if __name__ == "__main__":
    main()
