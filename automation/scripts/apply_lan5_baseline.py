#!/usr/bin/env python3
"""Aplica baseline SW-LAN5 por Telnet (sin telnetlib; Python 3.13+)."""
from __future__ import annotations

import os
import socket
import sys
import time

HOST = os.environ.get("CISCO_LAN5_HOST", "192.168.50.10")
USER = os.environ.get("CISCO_SSH_USER", "fortilink")
PASSWORD = os.environ.get("CISCO_SSH_PASSWORD", "")
TIMEOUT = 20

COMMANDS = [
    "configure terminal",
    "hostname SW-LAN5",
    "interface GigabitEthernet0/1",
    " description Uplink-FortiGate-lan5",
    "interface FastEthernet0/1",
    " description PC-lab-gestion",
    "line vty 0 4",
    " login local",
    " transport input telnet",
    " privilege level 15",
    " exec-timeout 0 0",
    "line vty 5 15",
    " login local",
    " transport input telnet",
    " privilege level 15",
    " exec-timeout 0 0",
    "end",
    "write memory",
    "show interfaces status",
]


def _recv(sock: socket.socket, wait: float = 0.5) -> str:
    sock.settimeout(wait)
    chunks: list[str] = []
    try:
        while True:
            data = sock.recv(4096)
            if not data:
                break
            chunks.append(data.decode("utf-8", errors="replace"))
    except socket.timeout:
        pass
    return "".join(chunks)


def _send(sock: socket.socket, text: str) -> None:
    sock.sendall(text.encode("ascii", errors="ignore"))


def _expect_any(buf: str, tokens: tuple[str, ...]) -> bool:
    low = buf.lower()
    return any(t.lower() in low for t in tokens)


def main() -> int:
    if not PASSWORD:
        print("Defina CISCO_SSH_PASSWORD.")
        return 1
    print(f"Conectando Telnet {USER}@{HOST}:23 ...")
    try:
        sock = socket.create_connection((HOST, 23), timeout=TIMEOUT)
    except OSError as exc:
        print(f"No se alcanza {HOST}:23 — {exc}")
        print("Conecte el PC a 192.168.50.0/24 (Fa0/1 del switch o lan5).")
        return 1

    try:
        buf = _recv(sock, 2.0)
        if _expect_any(buf, ("Username:", "username:", "login:")):
            _send(sock, USER + "\n")
        buf += _recv(sock, 1.0)
        if _expect_any(buf, ("Password:", "password:")):
            _send(sock, PASSWORD + "\n")
        buf += _recv(sock, 1.0)
        if _expect_any(buf, ("failed", "denied", "invalid")):
            print("Login rechazado.")
            print(buf[-500:])
            return 1
        print("Login OK.")
        _send(sock, "terminal length 0\n")
        _recv(sock, 0.5)

        for cmd in COMMANDS:
            _send(sock, cmd + "\n")
            out = _recv(sock, 0.9)
            print(f">>> {cmd}")
            if out.strip():
                print(out.strip()[-400:])
            if "% Invalid" in out or "% Error" in out:
                print(f"  ADVERTENCIA en comando anterior")

        print("\nOK: baseline enviado.")
        return 0
    finally:
        sock.close()


if __name__ == "__main__":
    raise SystemExit(main())
