#!/usr/bin/env python3
"""Prueba SSH al 2960 vía pyATS/Genie (Evaluación 3)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> int:
    host = (os.environ.get("CISCO_LAN5_HOST") or "192.168.50.1").strip()
    user = (os.environ.get("CISCO_SSH_USER") or "admin").strip()
    password = os.environ.get("CISCO_SSH_PASSWORD") or ""
    if not password:
        print("Defina CISCO_SSH_PASSWORD (o exporte credenciales en testbed).")
        return 1

    try:
        from pyats.topology import loader
        from genie.libs.parser.utils.common import ParserNotFound
    except ImportError:
        print("Instale: pip install 'pyats[full]' genie")
        return 1

    testbed = loader.load(str(ROOT / "testbed.yaml"))
    dev = testbed.devices["sw-lan5"]
    dev.connections.cli.ip = host
    dev.credentials.default.username = user
    dev.credentials.default.password = password
    print(f"Conectando a {host} como {user}…")
    dev.connect(
        via="cli",
        alias="cli",
        connection_timeout=60,
        learn_hostname=True,
    )
    print("OK: sesión SSH establecida.")

    try:
        out = dev.parse("show version")
        ver = out.get("version", out)
        hostname = ver.get("hostname") if isinstance(ver, dict) else None
        ios = ver.get("version") if isinstance(ver, dict) else None
        print(f"hostname={hostname} ios={ios}")
    except (ParserNotFound, Exception) as exc:
        print(f"parse show version: {exc} — probando comando raw")
        raw = dev.execute("show version | include IOS|hostname")
        print(raw[:500])

    try:
        vlan = dev.parse("show vlan")
        if isinstance(vlan, dict):
            names = list(vlan.get("vlans", vlan).keys())[:8]
            print(f"VLANs (muestra): {names}")
    except Exception as exc:
        print(f"show vlan: {exc}")

    dev.disconnect()
    print("Listo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
