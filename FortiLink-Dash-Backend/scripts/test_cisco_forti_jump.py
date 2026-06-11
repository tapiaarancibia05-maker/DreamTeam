#!/usr/bin/env python3
"""Prueba Cisco vía SSH Forti (execute telnet). Ejecutar en EC2 o PC con credenciales .env.local."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.cisco_config import get_cisco_config, get_cisco_transport, get_forti_jump_config
from app.cisco_client import CiscoTelnetError, fetch_switch_snapshot
from app.config import load_env


def main() -> None:
    load_env()
    cfg = get_cisco_config()
    jump = get_forti_jump_config()
    if not cfg:
        sys.exit("Falta CISCO_LAN5_HOST / CISCO_SSH_USER / CISCO_SSH_PASSWORD")
    if get_cisco_transport() == "forti_ssh" and not jump:
        sys.exit("CISCO_TRANSPORT=forti_ssh pero faltan FORTIGATE_USERNAME/PASSWORD (SSH)")

    print(f"transport={get_cisco_transport()} switch={cfg.host} fort={jump.host if jump else '-'}")
    try:
        snap = fetch_switch_snapshot(cfg)
        print("OK", snap["device"].get("hostname"), "puertos", len(snap["interfaces"]))
    except CiscoTelnetError as exc:
        sys.exit(f"ERROR: {exc}")


if __name__ == "__main__":
    main()
