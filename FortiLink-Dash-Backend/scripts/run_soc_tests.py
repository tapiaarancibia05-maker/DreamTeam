#!/usr/bin/env python3
"""Suite de pruebas SOC / baseline (sin secretos en salida)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

if sys.platform == "win32":
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

RESULTS: list[dict] = []


def record(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append({"test": name, "ok": ok, "detail": detail})
    icon = "PASS" if ok else "FAIL"
    print(f"[{icon}] {name}")
    if detail:
        for line in detail.splitlines()[:8]:
            print(f"       {line}")


def test_bootstrap() -> None:
    try:
        from app.soc.bootstrap import ensure_installed

        core = ensure_installed()
        ok = (
            core.VERSION == "3.0.0-fortilink"
            and core.FortiGateClient.__name__ == "FortiLinkBaselineClient"
            and core.FORTILINK_SETTINGS.get("api_user") == "Dream"
            and core.FORTILINK_SETTINGS.get("syslog_host") == "32.192.27.94"
            and core.BASELINE_POLICIES.get("web_blocking") == []
        )
        record("bootstrap + parches FortiLink", ok, f"version={core.VERSION}")
    except Exception as e:
        record("bootstrap + parches FortiLink", False, str(e))


def test_env_config() -> None:
    from app.config import get_fortigate_config, load_env

    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        record("config .env.local", False, "Falta FORTIGATE_HOST o FORTIGATE_API_KEY")
        return
    has_key = bool(cfg.api_key)
    record(
        "config .env.local",
        has_key,
        f"host={cfg.host} vdom={cfg.vdom} token_in_query={cfg.token_in_query} verify_ssl={cfg.verify_ssl} key_set={has_key}",
    )


def test_fortigate_connect() -> None:
    from app.config import get_fortigate_config, load_env
    from app.fortigate_client import fortigate_json

    load_env()
    cfg = get_fortigate_config()
    if not cfg or not cfg.api_key:
        record("conexion FortiGate (dashboard client)", False, "Sin credenciales")
        return
    ok, status, res, raw = fortigate_json(cfg, "GET", "/api/v2/monitor/system/status")
    if ok and res:
        row = res.get("results")
        if isinstance(row, list) and row:
            row = row[0]
        hostname = row.get("hostname", "?") if isinstance(row, dict) else "?"
        record("conexion FortiGate (dashboard client)", True, f"HTTP {status} hostname={hostname}")
    else:
        hint = "403=Trusted Host | 401=token | 429=esperar 60s | timeout=red"
        record("conexion FortiGate (dashboard client)", False, f"HTTP {status} {hint}\n{raw[:200]}")


def test_baseline_client() -> None:
    from app.config import get_fortigate_config, load_env
    from app.soc.service import get_soc_client

    load_env()
    cfg = get_fortigate_config()
    if not cfg or not cfg.api_key:
        record("cliente SOC baseline", False, "Sin credenciales")
        return
    try:
        client = get_soc_client(require_connection=True)
        diag = client.diagnose_connection()
        record(
            "cliente SOC baseline",
            bool(diag.get("connected")),
            diag.get("message", str(diag)),
        )
    except Exception as e:
        record("cliente SOC baseline", False, str(e)[:300])


def test_baseline_status_cli() -> None:
    from app.soc.bootstrap import ensure_installed

    core = ensure_installed()
    from app.config import get_fortigate_config, load_env
    from app.soc.fortilink_baseline_env import normalize_fortigate_host

    load_env()
    cfg = get_fortigate_config()
    if not cfg or not cfg.api_key:
        record("CLI --status (compliance JSON)", False, "Sin credenciales")
        return
    client = core.FortiGateClient(cfg)
    if not client.test_connection():
        record("CLI --status (compliance JSON)", False, "Sin conexion Forti")
        return
    report = core.generate_status_report(client, normalize_fortigate_host(cfg.host))
    ok = (
        "compliance" in report
        and "fortilink" in report
        and isinstance(report.get("overall_pct"), (int, float))
    )
    record(
        "CLI --status (compliance JSON)",
        ok,
        f"overall_pct={report.get('overall_pct')} fortilink.api_user={report.get('fortilink', {}).get('api_user')}",
    )


def test_soc_blocklist_read() -> None:
    from app.config import get_fortigate_config, load_env
    from app.soc.service import get_soc_client

    load_env()
    if not get_fortigate_config():
        record("lectura SOC_BLOCKLIST", False, "Sin config")
        return
    try:
        client = get_soc_client()
        result = client.list_blocked_ips()
        if result.get("success"):
            record("lectura SOC_BLOCKLIST", True, f"count={result.get('count', 0)}")
        elif result.get("baseline_required") or "404" in str(result.get("message", "")):
            record(
                "lectura SOC_BLOCKLIST",
                True,
                "Grupo no existe aun (aplicar baseline FP0-FP4) — API OK",
            )
        else:
            record("lectura SOC_BLOCKLIST", False, str(result.get("message", "")))
    except Exception as e:
        record("lectura SOC_BLOCKLIST", False, str(e)[:200])


def test_api_routes() -> None:
    import requests

    base = os.getenv("FORTILINK_API_BASE", "http://127.0.0.1:8000").rstrip("/")
    try:
        checks = [
            ("GET /", requests.get(f"{base}/", timeout=5), 200),
            ("SOC compliance sin JWT", requests.get(f"{base}/api/soc/baseline/compliance", timeout=5), 401),
            ("SOC blocks/ips sin JWT", requests.get(f"{base}/api/soc/blocks/ips", timeout=5), 401),
            (
                "SOC POST block sin JWT",
                requests.post(f"{base}/api/soc/blocks/ips", json={"ip": "203.0.113.1"}, timeout=5),
                401,
            ),
            ("Forti health publico", requests.get(f"{base}/api/fortigate/health", timeout=30), None),
        ]
    except Exception as e:
        record("API rutas SOC + health", False, str(e))
        return

    failed = []
    health_detail = ""
    for label, resp, expected in checks:
        if expected is not None and resp.status_code != expected:
            failed.append(f"{label}: HTTP {resp.status_code}")
        if label == "Forti health publico":
            try:
                h = resp.json()
                health_detail = (
                    f"configured={h.get('configured')} reachable={h.get('reachable')} "
                    f"httpStatus={h.get('httpStatus')} rateLimited={h.get('rateLimited')}"
                )
            except Exception:
                health_detail = resp.text[:80]

    record(
        "API rutas SOC + health",
        not failed,
        (health_detail + ("\n" + "; ".join(failed) if failed else "")).strip(),
    )


def test_api_http() -> None:
    import requests

    base = os.getenv("FORTILINK_API_BASE", "http://127.0.0.1:8000").rstrip("/")
    try:
        r = requests.get(f"{base}/", timeout=3)
        if r.status_code != 200:
            record("API FastAPI /", False, f"HTTP {r.status_code}")
            return
        record("API FastAPI /", True, r.json().get("service", ""))
    except Exception as e:
        record("API FastAPI /", False, f"No en {base}: {e}")
        return

    password = os.getenv("SOC_SMOKE_PASSWORD", "").strip()
    if not password:
        record(
            "API SOC /compliance (JWT)",
            False,
            "Defina SOC_SMOKE_PASSWORD (clave login dashboard, ej. admin / FortiLink_Admin_2026!)",
        )
        return

    user = os.getenv("SOC_SMOKE_USER", "admin")
    login = requests.post(
        f"{base}/api/auth/login",
        json={"username": user, "password": password},
        timeout=15,
    )
    if login.status_code != 200:
        record("API SOC /compliance (JWT)", False, f"login HTTP {login.status_code} user={user}")
        return
    token = login.json().get("accessToken") or login.json().get("access_token")
    if not token:
        record("API SOC /compliance (JWT)", False, "sin access_token")
        return
    r2 = requests.get(
        f"{base}/api/soc/baseline/compliance",
        headers={"Authorization": f"Bearer {token}"},
        timeout=90,
    )
    if r2.status_code == 200:
        data = r2.json()
        record(
            "API SOC /compliance (JWT)",
            True,
            f"overall_pct={data.get('overall_pct')}",
        )
    elif r2.status_code in (502, 503):
        record("API SOC /compliance (JWT)", False, f"HTTP {r2.status_code} Forti no alcanzable desde backend")
    else:
        record("API SOC /compliance (JWT)", False, f"HTTP {r2.status_code} {r2.text[:150]}")


def main() -> int:
    print("=== Pruebas SOC FortiLink Dash ===\n")
    test_bootstrap()
    test_env_config()
    test_fortigate_connect()
    test_baseline_client()
    test_baseline_status_cli()
    test_soc_blocklist_read()
    test_api_routes()
    test_api_http()

    passed = sum(1 for r in RESULTS if r["ok"])
    total = len(RESULTS)
    forti_tests = {
        "conexion FortiGate (dashboard client)",
        "cliente SOC baseline",
        "CLI --status (compliance JSON)",
        "lectura SOC_BLOCKLIST",
        "API SOC /compliance (JWT)",
    }
    code_ok = [r for r in RESULTS if r["test"] not in forti_tests]
    forti_ok = [r for r in RESULTS if r["test"] in forti_tests and r["ok"]]
    print(f"\n=== Resumen: {passed}/{total} PASS ===")
    print(f"    Codigo/backend: {sum(1 for r in code_ok if r['ok'])}/{len(code_ok)}")
    print(f"    Forti en vivo:  {len(forti_ok)}/{len([r for r in RESULTS if r['test'] in forti_tests])}")
    out = ROOT / "baseline_reports" / "soc_test_results.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(RESULTS, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Detalle: {out}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
