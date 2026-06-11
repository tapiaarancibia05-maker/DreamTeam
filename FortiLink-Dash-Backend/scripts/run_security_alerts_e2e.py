#!/usr/bin/env python3
"""
Prueba E2E API — alertas §9 en AWS v3 (desde PC con red a Internet).

Pasos: login → evaluar reglas → listar alertas abiertas → (opcional) reconocer primera.

Variables:
  FORTILINK_API_BASE=http://34.231.132.86:8000
  SOC_SMOKE_USER=admin
  SOC_SMOKE_PASSWORD=<password>

Uso:
  python scripts/run_security_alerts_e2e.py
  python scripts/run_security_alerts_e2e.py --ack-first
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import requests

DEFAULT_BASE = "http://34.231.132.86:8000"


def _step(name: str, ok: bool, detail: str = "") -> bool:
    tag = "PASS" if ok else "FAIL"
    print(f"[{tag}] {name}")
    if detail:
        for line in detail.splitlines()[:8]:
            print(f"      {line}")
    return ok


def main() -> int:
    parser = argparse.ArgumentParser(description="E2E alertas §9 AWS")
    parser.add_argument("--base", default=os.getenv("FORTILINK_API_BASE", DEFAULT_BASE))
    parser.add_argument("--ack-first", action="store_true", help="PATCH ack en primera alerta open")
    args = parser.parse_args()

    base = args.base.rstrip("/")
    user = os.getenv("SOC_SMOKE_USER", "admin")
    password = os.getenv("SOC_SMOKE_PASSWORD", "")
    if not password:
        print("ERROR: defina SOC_SMOKE_PASSWORD")
        return 1

    print("=== FortiLink — E2E alertas §9 ===\n")
    ok_all = True

    r = requests.post(
        f"{base}/api/auth/login",
        json={"username": user, "password": password},
        timeout=30,
    )
    ok_all &= _step("POST /api/auth/login", r.status_code == 200, r.text[:200])
    if r.status_code != 200:
        return 1
    token = r.json().get("access_token") or r.json().get("token")
    headers = {"Authorization": f"Bearer {token}"}

    r = requests.post(f"{base}/api/soc/alerts/evaluate", headers=headers, timeout=120)
    ok_all &= _step("POST /api/soc/alerts/evaluate", r.status_code == 200, r.text[:400])

    r = requests.get(f"{base}/api/soc/alerts/summary", headers=headers, timeout=30)
    ok_all &= _step("GET /api/soc/alerts/summary", r.status_code == 200, json.dumps(r.json(), indent=2)[:400])

    r = requests.get(f"{base}/api/soc/alerts?status=open", headers=headers, timeout=30)
    ok_all &= _step("GET /api/soc/alerts?status=open", r.status_code == 200)
    alerts = r.json() if r.status_code == 200 else []
    if isinstance(alerts, dict):
        alerts = alerts.get("items") or alerts.get("alerts") or []
    print(f"      Alertas abiertas: {len(alerts)}")
    if alerts:
        first = alerts[0]
        print(f"      Primera: id={first.get('id')} rule={first.get('rule_id')} user={first.get('user_label')}")
        if args.ack_first and first.get("id"):
            aid = first["id"]
            r2 = requests.patch(
                f"{base}/api/soc/alerts/{aid}",
                headers=headers,
                json={"status": "acked", "note": "e2e run_security_alerts_e2e.py"},
                timeout=30,
            )
            ok_all &= _step(f"PATCH /api/soc/alerts/{aid} ack", r2.status_code == 200, r2.text[:200])

    print("\n=== UI manual (captura para informe) ===")
    print("1. Abrir http://32.192.129.186:3000/dashboard/soc/alerts")
    print("2. Con sesión admin: si hay alerta nueva tras login → popup rojo + sirena")
    print("3. Probar Silenciar o Atender y bloquear (usuario V2)")
    print("\nResultado:", "OK" if ok_all else "FALLÓ")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
