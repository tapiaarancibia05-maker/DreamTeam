#!/usr/bin/env python3
"""Inserta una alerta §9 de prueba (manual) para demo popup emergencia."""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env
from app.security_alerts_store import insert_alert


def main() -> None:
    load_env()
    stamp = int(time.time())
    user = f"demo-prueba-{stamp}"
    aid = insert_alert(
        alert_type="traffic_spike",
        rule_id="V2",
        severity="high",
        user_label=user,
        src_ip="203.0.113.77",
        target=user,
        message=(
            f"[PRUEBA E2E] Usuario {user} superó umbral de tráfico "
            f"(650 MB en 60 min, límite 500 MB)."
        ),
        source="manual",
        dedup_minutes=1,
    )
    if not aid:
        print("SKIP: duplicado reciente (ejecute de nuevo)")
        sys.exit(1)
    print(f"OK alert_id={aid} user={user}")


if __name__ == "__main__":
    main()
