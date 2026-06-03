#!/usr/bin/env python3
"""Pruebas completas AWS v3: backend, frontend, auth, Forti, SOC y APIs dashboard."""

from __future__ import annotations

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
TEST_URL = os.getenv("SOC_TEST_URL", "smoke-test-fortilink.example")


def step(name: str, ok: bool, detail: str = "") -> bool:
    tag = "PASS" if ok else "FAIL"
    print(f"[{tag}] {name}")
    if detail:
        for line in detail.splitlines()[:10]:
            print(f"      {line}")
    return ok


def main() -> int:
    base = (os.getenv("FORTILINK_API_BASE") or DEFAULT_BASE).rstrip("/")
    front = os.getenv("FORTILINK_FRONTEND", DEFAULT_FRONTEND).rstrip("/")
    user = os.getenv("SOC_SMOKE_USER", "admin")
    password = os.getenv("SOC_SMOKE_PASSWORD", "")

    print("=== FortiLink Dash — prueba completa AWS v3 ===\n")
    print(f"API:      {base}")
    print(f"Frontend: {front}")
    print(f"Usuario:  {user}\n")

    ok_all = True

    # --- Infra HTTP ---
    try:
        r = requests.get(f"{base}/", timeout=15)
        ok_all &= step("Backend GET /", r.status_code == 200, r.text[:100])
    except Exception as e:
        ok_all &= step("Backend GET /", False, str(e))

    try:
        r = requests.get(f"{base}/openapi.json", timeout=20)
        has_soc = "soc/baseline" in r.text if r.status_code == 200 else False
        ok_all &= step("OpenAPI + rutas SOC", r.status_code == 200 and has_soc, f"HTTP {r.status_code}")
    except Exception as e:
        ok_all &= step("OpenAPI + rutas SOC", False, str(e))

    try:
        r = requests.get(f"{front}/", timeout=15, allow_redirects=True)
        ok_all &= step("Frontend GET /", r.status_code in (200, 301, 302, 307, 308), f"HTTP {r.status_code}")
    except Exception as e:
        ok_all &= step("Frontend GET /", False, str(e))

    try:
        r = requests.get(f"{front}/login", timeout=15, allow_redirects=True)
        ok_all &= step("Frontend /login", r.status_code in (200, 301, 302, 307, 308), f"HTTP {r.status_code}")
    except Exception as e:
        ok_all &= step("Frontend /login", False, str(e))

    # --- Forti vía backend ---
    try:
        r = requests.get(f"{base}/api/fortigate/health", timeout=60)
        if r.status_code == 200:
            h = r.json()
            ok = bool(h.get("reachable")) or bool(h.get("rateLimited"))
            detail = json.dumps(
                {k: h.get(k) for k in ("configured", "reachable", "httpStatus", "rateLimited", "message")},
                ensure_ascii=False,
            )
            ok_all &= step("FortiGate health", ok, detail)
        else:
            ok_all &= step("FortiGate health", False, f"HTTP {r.status_code}")
    except Exception as e:
        ok_all &= step("FortiGate health", False, str(e))

    if not password:
        ok_all &= step("Auth JWT", False, "Defina SOC_SMOKE_PASSWORD")
        print(f"\n=== Resumen: {'OK' if ok_all else 'FALLÓ'} ===")
        return 1

    token = None
    try:
        r = requests.post(
            f"{base}/api/auth/login",
            json={"username": user, "password": password},
            timeout=25,
        )
        if r.status_code != 200:
            ok_all &= step("Auth JWT login", False, f"HTTP {r.status_code} {r.text[:200]}")
        else:
            data = r.json()
            token = data.get("accessToken")
            u = data.get("user") or {}
            ok_all &= step(
                "Auth JWT login",
                bool(token),
                f"role={u.get('role')} permissions={len(u.get('permissions') or [])}",
            )
    except Exception as e:
        ok_all &= step("Auth JWT login", False, str(e))

    if not token:
        print(f"\n=== Resumen: {'OK' if ok_all else 'FALLÓ'} ===")
        return 1

    headers = {"Authorization": f"Bearer {token}"}

    # --- Dashboard APIs ---
    for label, path in [
        ("Dashboard users list", "/api/dashboard-users"),
        ("Analytics summary", "/api/analytics/summary"),
    ]:
        try:
            r = requests.get(f"{base}{path}", headers=headers, timeout=45)
            ok_all &= step(label, r.status_code == 200, f"HTTP {r.status_code} len={len(r.text)}")
        except Exception as e:
            ok_all &= step(label, False, str(e))

    # --- SOC compliance ---
    try:
        r = requests.get(f"{base}/api/soc/baseline/compliance", headers=headers, timeout=120)
        if r.status_code != 200:
            ok_all &= step("SOC compliance", False, f"HTTP {r.status_code} {r.text[:200]}")
        else:
            rep = r.json()
            overall = rep.get("overall_pct", 0)
            logging = (rep.get("compliance") or {}).get("logging", {})
            log_pct = logging.get("pct", 0)
            alerts = rep.get("alerts") or []
            missing_l1 = "L1" in (logging.get("missing") or [])
            ok = overall >= 97 and log_pct == 100 and not missing_l1
            detail = (
                f"overall={overall}% logging={log_pct}% ({logging.get('applied')}/{logging.get('total')})\n"
                f"alerts={alerts or 'none'}"
            )
            ok_all &= step("SOC compliance (overall>=97, logging 100%)", ok, detail)
    except Exception as e:
        ok_all &= step("SOC compliance", False, str(e))

    # --- SOC bloqueos ---
    for label, method, path, body, expect in [
        ("SOC list IPs", "GET", "/api/soc/blocks/ips", None, (200,)),
        ("SOC list URLs", "GET", "/api/soc/blocks/urls", None, (200,)),
        (
            "SOC block IP",
            "POST",
            "/api/soc/blocks/ips",
            {"ip": TEST_IP, "comment": "aws-full-test"},
            (200, 409),
        ),
        ("SOC unblock IP", "DELETE", f"/api/soc/blocks/ips/{TEST_IP}", None, (200, 404)),
        (
            "SOC block URL",
            "POST",
            "/api/soc/blocks/urls",
            {"url": TEST_URL, "url_type": "simple", "action": "block"},
            (200, 409),
        ),
        ("SOC unblock URL", "DELETE", f"/api/soc/blocks/urls?url={TEST_URL}", None, (200, 404)),
    ]:
        try:
            r = requests.request(
                method, f"{base}{path}", headers=headers, json=body, timeout=90
            )
            ok = r.status_code in expect
            snippet = r.text[:180] if not ok else ""
            if ok and r.status_code == 200 and r.headers.get("content-type", "").startswith("application/json"):
                try:
                    snippet = json.dumps(r.json(), ensure_ascii=False)[:180]
                except Exception:
                    pass
            ok_all &= step(label, ok, f"HTTP {r.status_code} {snippet}")
        except Exception as e:
            ok_all &= step(label, False, str(e))

    print(f"\n=== Resumen: {'TODAS OK' if ok_all else 'HAY FALLOS'} ===")
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
