#!/usr/bin/env python3
"""Ejecuta shows de evidencia en SW-LAN5 por Telnet."""
from __future__ import annotations

import os
import socket
import sys
import time

HOST = os.environ.get("CISCO_LAN5_HOST", "192.168.50.10")
USER = os.environ.get("CISCO_SSH_USER", "fortilink")
PASSWORD = os.environ.get("CISCO_SSH_PASSWORD", "")

SHOWS = (
    "show version",
    "show vlan brief",
    "show ip interface brief",
    "show interfaces status",
    "show running-config | include hostname|username|line vty|description",
)


def _recv(sock: socket.socket, wait: float = 0.8) -> str:
    sock.settimeout(wait)
    chunks: list[str] = []
    try:
        while True:
            data = sock.recv(8192)
            if not data:
                break
            chunks.append(data.decode("utf-8", errors="replace"))
    except socket.timeout:
        pass
    return "".join(chunks)


def main() -> int:
    if not PASSWORD:
        print("Defina CISCO_SSH_PASSWORD.")
        return 1
    sock = socket.create_connection((HOST, 23), timeout=20)
    try:
        buf = _recv(sock, 2.0)
        if "username" in buf.lower():
            sock.sendall((USER + "\n").encode())
        buf += _recv(sock, 1.0)
        if "password" in buf.lower():
            sock.sendall((PASSWORD + "\n").encode())
        _recv(sock, 1.0)
        sock.sendall(b"terminal length 0\n")
        _recv(sock, 0.5)
        for cmd in SHOWS:
            print("\n" + "=" * 60)
            print(cmd)
            print("=" * 60)
            sock.sendall((cmd + "\n").encode())
            print(_recv(sock, 1.2))
        return 0
    finally:
        sock.close()


if __name__ == "__main__":
    raise SystemExit(main())
