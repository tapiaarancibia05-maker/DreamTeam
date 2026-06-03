#!/usr/bin/env python3
"""
Pruebas de humo contra el stack AWS v3 (desde tu PC, sin VMs lab).

Requisitos:
  pip install requests

Variables (PowerShell):
  $env:FORTILINK_API_BASE = "http://34.231.132.86:8000"
  $env:SOC_SMOKE_USER = "admin"
  $env:SOC_SMOKE_PASSWORD = "FortiLink_Admin_2026!"

Uso:
  python scripts/run_aws_smoke.py
  python scripts/run_aws_smoke.py --try-block   # intenta bloqueo IP de prueba
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DEFAULT_BASE = "http://34.231.132.86:8000"
DEFAULT_FRONTEND = "http://32.192.129.186:3000"
TEST_IP = os.getenv("SOC_TEST_IP", "203.0.113.99")


def _step(name: str, ok: bool, detail: str = "") -> bool:
    tag = "PASS" if ok else "FAIL"
    print(f"[{tag}] {name}")
    if detail:
        for line in detail.splitlines()[:6]:
            print(f"      {line}")
    return ok


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke tests AWS v3")
    parser.add_argument("--try-block", action="store_true", help="POST bloqueo IP de prueba")
    parser.add_argument("--base", default=os.getenv("FORTILINK_API_BASE", DEFAULT_BASE))
    args = parser.parse_args()

    base = args.base.rstrip("/")
    user = os.getenv("SOC_SMOKE_USER", "admin")
    password = os.getenv("SOC_SMOKE_PASSWORD", "")

    print("=== FortiLink Dash — smoke AWS v3 ===\n")
    print(f"API base:    {base}")
    print(f"Frontend:    {DEFAULT_FRONTEND}")
    print(f"Dashboard:   {user} / {'(password set)' if password else '(SOC_SMOKE_PASSWORD vacío)'}\n")

    ok_all = True

    try:
        r = requests.get(f"{base}/", timeout=15)
        ok_all &= _step("Backend raíz", r.status_code == 200, r.text[:120])
    except Exception as e:
        ok_all &= _step("Backend raíz", False, str(e))

    try:
        r = requests.get(f"{base}/api/fortigate/health", timeout=45)
        if r.status_code == 200:
            h = r.json()
            reachable = h.get("reachable")
            detail = (
                f"configured={h.get('configured')} reachable={reachable} "
                f"httpStatus={h.get('httpStatus')} rateLimited={h.get('rateLimited')}"
            )
            if h.get("message"):
                detail += f"\n{h.get('message')}"
            ok_all &= _step("FortiGate health (vía AWS)", reachable or h.get("rateLimited"), detail)
        else:
            ok_all &= _step("FortiGate health", False, f"HTTP {r.status_code}")
    except Exception as e:
        ok_all &= _step("FortiGate health", False, str(e))

    try:
        r = requests.get(f"{DEFAULT_FRONTEND}/", timeout=15)
        ok_all &= _step("Frontend HTTP", r.status_code in (200, 301, 302, 307, 308), f"HTTP {r.status_code}")
    except Exception as e:
        ok_all &= _step("Frontend HTTP", False, str(e))

    token = None
    if not password:
        _step("Login JWT", False, "Defina SOC_SMOKE_PASSWORD (clave dashboard admin)")
        ok_all = False
    else:
        try:
            r = requests.post(
                f"{base}/api/auth/login",
                json={"username": user, "password": password},
                timeout=20,
            )
            if r.status_code != 200:
                ok_all &= _step("Login JWT", False, f"HTTP {r.status_code} {r.text[:200]}")
            else:
                data = r.json()
                token = data.get("accessToken")
                role = (data.get("user") or {}).get("role", "?")
                ok_all &= _step("Login JWT", bool(token), f"role={role}")
        except Exception as e:
            ok_all &= _step("Login JWT", False, str(e))

    if token:
        headers = {"Authorization": f"Bearer {token}"}
        for label, method, path, body in [
            ("SOC compliance", "GET", "/api/soc/baseline/compliance", None),
            ("SOC list IPs", "GET", "/api/soc/blocks/ips", None),
        ]:
            try:
                r = requests.request(method, f"{base}{path}", headers=headers, timeout=120)
                if r.status_code == 200:
                    snippet = json.dumps(r.json(), ensure_ascii=False)[:200]
                    ok_all &= _step(label, True, f"HTTP 200 {snippet}...")
                elif r.status_code == 404:
                    ok_all &= _step(
                        label,
                        False,
                        "HTTP 404 — falta desplegar código con app/routers/soc.py (git pull + restart en EC2)",
                    )
                elif r.status_code in (502, 503):
                    ok_all &= _step(label, False, f"HTTP {r.status_code} Forti no alcanzable desde AWS")
                else:
                    ok_all &= _step(label, False, f"HTTP {r.status_code} {r.text[:150]}")
            except Exception as e:
                ok_all &= _step(label, False, str(e))

        if args.try_block:
            try:
                r = requests.post(
                    f"{base}/api/soc/blocks/ips",
                    headers=headers,
                    json={"ip": TEST_IP, "comment": "aws-smoke-test"},
                    timeout=60,
                )
                ok_all &= _step(
                    f"SOC block IP {TEST_IP}",
                    r.status_code in (200, 409),
                    f"HTTP {r.status_code} {r.text[:200]}",
                )
                if r.status_code == 200:
                    requests.delete(
                        f"{base}/api/soc/blocks/ips/{TEST_IP}",
                        headers=headers,
                        timeout=60,
                    )
            except Exception as e:
                ok_all &= _step("SOC block IP", False, str(e))

    print("\n=== Fin smoke AWS ===")
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
