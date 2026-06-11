#!/usr/bin/env python3
"""Prueba TCP hacia Forti (22/8443) desde el host donde se ejecuta."""
from __future__ import annotations

import socket
import sys

HOST = (sys.argv[1] if len(sys.argv) > 1 else "fortidream.fortiddns.com").split(":")[0]


def probe(port: int) -> None:
    ip = socket.gethostbyname(HOST)
    s = socket.socket()
    s.settimeout(10)
    try:
        s.connect((ip, port))
        print(f"OK {ip}:{port}")
    except OSError as exc:
        print(f"FAIL {ip}:{port} {exc}")
    finally:
        s.close()


def main() -> None:
    ip = socket.gethostbyname(HOST)
    print(f"resolve {HOST} -> {ip}")
    for port in (22, 8443):
        probe(port)


if __name__ == "__main__":
    main()
