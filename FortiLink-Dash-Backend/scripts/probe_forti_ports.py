#!/usr/bin/env python3
import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.config import load_env

load_env()
import os

host = (os.getenv("FORTIGATE_SSH_HOST") or "fortidream.fortiddns.com").split(":")[0]
for port in [22, 2222, 8022, 443, 8443]:
    try:
        s = socket.create_connection((host, port), 5)
        s.settimeout(2)
        try:
            b = s.recv(64)
            print(port, repr(b[:50]))
        except socket.timeout:
            print(port, "TCP_OK no_banner")
        s.close()
    except OSError as exc:
        print(port, "FAIL", exc)
