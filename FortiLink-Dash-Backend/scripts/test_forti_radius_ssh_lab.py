#!/usr/bin/env python3
"""Ejecuta diagnose test authserver radius en FortiGate lab."""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env


def main() -> None:
    load_env()
    host = (os.getenv("FORTIGATE_HOST") or "192.168.1.101").split(":")[0]
    user = (os.getenv("FORTIGATE_USERNAME") or "").strip()
    password = (os.getenv("FORTIGATE_PASSWORD") or "").strip()
    if not user or not password:
        sys.exit("FORTIGATE_USERNAME/PASSWORD no configurados en .env.local")

    try:
        import paramiko
    except ImportError:
        sys.exit("pip install paramiko")

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(host, username=user, password=password, timeout=15, look_for_keys=False, allow_agent=False)

    cmd = (
        "diagnose test authserver radius RDS_RADIUS pap "
        "'cri.tapiaa@duocuc' 'Duoc.2026'\n"
    )
    shell = client.invoke_shell()
    time.sleep(1)
    shell.recv(65535)
    shell.send(cmd)
    time.sleep(4)
    out = shell.recv(65535).decode(errors="replace")
    print(out)
    client.close()


if __name__ == "__main__":
    main()
