#!/usr/bin/env python3
import socket
import sys

host = (sys.argv[1] if len(sys.argv) > 1 else "fortidream.fortiddns.com").split(":")[0]
ip = socket.gethostbyname(host)
print("ip", ip)
for port in (22, 2222, 2200, 8022, 443, 8443, 541):
    s = socket.socket()
    s.settimeout(6)
    try:
        s.connect((ip, port))
        try:
            s.settimeout(2)
            banner = s.recv(256)
        except Exception:
            banner = b""
        print(port, "open", banner[:60])
    except OSError as exc:
        print(port, "closed", exc)
    finally:
        s.close()
