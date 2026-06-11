#!/usr/bin/env python3
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.cisco_client import fetch_switch_snapshot
from app.cisco_config import get_cisco_config
from app.config import load_env

load_env()
cfg = get_cisco_config()
snap = fetch_switch_snapshot(cfg)
print("=== Interfaces ===")
for iface in snap["interfaces"]:
    print(
        iface["name"],
        iface.get("statusLabel"),
        iface.get("description"),
        f"VLAN {iface['vlan']}",
        iface.get("speedLabel"),
        iface.get("connectedIp") or "",
    )
print("\n=== LAN Clients ===")
for c in snap.get("lanClients") or []:
    print(c["port"], c["device"], c["mac"], c["capacity"], c["ip"], c["osVersion"], c["status"])
