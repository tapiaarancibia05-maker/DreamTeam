#!/usr/bin/env python3
"""Local-in-policy wan1: permite SSH admin desde IP backend AWS (CLI por SSH)."""
from __future__ import annotations

import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import paramiko

HOST = os.environ.get("FORTIGATE_SSH_HOST", "fortidream.fortiddns.com")
USER = os.environ.get("FORTIGATE_USERNAME", "admin")
PASSWORD = os.environ.get("FORTIGATE_PASSWORD", "Duoc.2026")
AWS_IP = os.environ.get("FORTILINK_BACKEND_PUBLIC_IP", "34.231.132.86")
ADDR = "FL_AWS_BACKEND_SSH"
INTF = os.environ.get("FORTIGATE_WAN_INTERFACE", "wan1")


def read(chan, wait: float = 1.0) -> str:
    time.sleep(wait)
    out = []
    while chan.recv_ready():
        out.append(chan.recv(65535).decode(errors="replace"))
        time.sleep(0.05)
    return "".join(out)


def send(chan, cmd: str) -> None:
    chan.send(cmd + "\n")


def main() -> int:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(HOST, username=USER, password=PASSWORD, timeout=20, look_for_keys=False, allow_agent=False)
    chan = client.invoke_shell()
    time.sleep(1)
    read(chan, 0.5)

    send(chan, "config firewall address")
    read(chan, 0.4)
    send(chan, f'edit "{ADDR}"')
    read(chan, 0.3)
    send(chan, f"set subnet {AWS_IP}/32")
    read(chan, 0.3)
    send(chan, "next")
    send(chan, "end")
    read(chan, 0.8)

    send(chan, "show firewall local-in-policy")
    buf = read(chan, 1.2)
    if ADDR in buf and AWS_IP.split(".")[0] in buf:
        print(f"local-in ya referencia {ADDR}")
    else:
        send(chan, "config firewall local-in-policy")
        read(chan, 0.4)
        m = re.search(r"edit\s+(\d+)", buf)
        next_id = int(m.group(1)) + 1 if m else 1
        send(chan, f"edit {next_id}")
        read(chan, 0.3)
        send(chan, f'set intf "{INTF}"')
        send(chan, f'set srcaddr "{ADDR}"')
        send(chan, 'set dstaddr "all"')
        send(chan, "set action accept")
        send(chan, 'set service "SSH"')
        send(chan, 'set schedule "always"')
        send(chan, "next")
        send(chan, "end")
        read(chan, 1.0)
        print(f"local-in-policy {next_id} creada para SSH desde {AWS_IP}")

    client.close()
    print("OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
