#!/usr/bin/env python3
"""Smoke API SOC (compliance + bloqueo IP de prueba)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import requests

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

BASE = (os.getenv("FORTILINK_API_BASE") or "http://127.0.0.1:8000").rstrip("/")
# Usuario/contraseña del panel FortiLink (tabla dashboard_users), NO el FortiGate Dream
USER = os.getenv("SOC_SMOKE_USER", "admin")
PASS = os.getenv("SOC_SMOKE_PASSWORD", "")
TEST_IP = (os.getenv("SOC_TEST_IP") or "203.0.113.99").strip()


def main() -> int:
    if not PASS:
        print(
            "Defina SOC_SMOKE_PASSWORD con la clave del dashboard FortiLink "
            "(la misma del login en http://localhost:9002), no FORTIGATE_API_KEY.",
            file=sys.stderr,
        )
        print("Ejemplo PowerShell: $env:SOC_SMOKE_PASSWORD='FortiLink_Admin_2026!'", file=sys.stderr)
        return 1

    login = requests.post(
        f"{BASE}/api/auth/login",
        json={"username": USER, "password": PASS},
        timeout=30,
    )
    if login.status_code != 200:
        print("Login falló:", login.status_code, login.text[:400], file=sys.stderr)
        return 1
    token = login.json().get("accessToken") or login.json().get("access_token")
    if not token:
        print("Sin token JWT", file=sys.stderr)
        return 1
    headers = {"Authorization": f"Bearer {token}"}

    steps = [
        ("compliance", "GET", "/api/soc/baseline/compliance", None),
        ("list ips", "GET", "/api/soc/blocks/ips", None),
        ("block", "POST", "/api/soc/blocks/ips", {"ip": TEST_IP, "comment": "smoke"}),
        ("unblock", "DELETE", f"/api/soc/blocks/ips/{TEST_IP}", None),
    ]
    for label, method, path, body in steps:
        r = requests.request(method, f"{BASE}{path}", headers=headers, json=body, timeout=90)
        print(f"\n{label}: {method} {path} -> {r.status_code}")
        try:
            print(json.dumps(r.json(), indent=2, ensure_ascii=False)[:1500])
        except Exception:
            print(r.text[:300])
        if r.status_code >= 400 and label not in ("block",):
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
