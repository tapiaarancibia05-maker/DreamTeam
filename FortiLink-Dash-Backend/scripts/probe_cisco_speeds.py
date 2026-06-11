#!/usr/bin/env python3
"""Consulta velocidad/duplex de interfaces Cisco vía salto Forti."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.cisco_config import get_cisco_config
from app.config import load_env
from app.cisco_forti_jump import open_cisco_client

load_env()
cfg = get_cisco_config()
if not cfg:
    sys.exit("Cisco no configurado")

COMMANDS = [
    ("show version | include Model|C2960", "modelo"),
    ("show interfaces status", "status"),
    ("show interfaces | include line protocol|BW|Duplex|Speed|Gigabit|FastEthernet", "detalle"),
    ("show interfaces gigabitEthernet 0/1", "gi01"),
    ("show interfaces fastEthernet 0/1", "fa01"),
]


def main() -> int:
    print("=== Cisco WS-LAN5 — capacidad y velocidad de interfaces ===\n")
    with open_cisco_client(cfg) as cli:
        for cmd, label in COMMANDS:
            out = cli.run(cmd, 1.5 if "gigabit" in cmd or "fast" in cmd else 1.0)
            print(f"--- {label}: {cmd} ---")
            print(out.strip() or "(sin salida)")
            print()

    print("=== Resumen hardware (WS-C2960-8TC-L) ===")
    print("Gi0/1, Gi0/2: puertos Gigabit (hasta 1000 Mbps full-duplex)")
    print("Fa0/1–Fa0/6: puertos Fast Ethernet (máximo 100 Mbps, NO 1000 Mbps)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
