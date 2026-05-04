"""
Prueba rápida de conectividad al FortiGate (sin credenciales en el código).

Usa el mismo .env.local que el resto del proyecto (carpeta studio/):
  FORTIGATE_HOST=192.168.1.99
  FORTIGATE_API_KEY=<token del usuario API, p. ej. Dream_Team>
  FORTIGATE_VERIFY_SSL=false

Ejecutar desde studio/backend:
  python scripts/smoke_fortigate.py
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import requests
import urllib3
from dotenv import load_dotenv

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

_STUDIO = Path(__file__).resolve().parents[2]
load_dotenv(_STUDIO / ".env.local")
load_dotenv(_STUDIO / ".env")

HOST = (os.getenv("FORTIGATE_HOST") or "").strip()
TOKEN = (os.getenv("FORTIGATE_API_KEY") or "").strip()
VDOM = (os.getenv("FORTIGATE_VDOM") or "root").strip()
VERIFY_SSL = os.getenv("FORTIGATE_VERIFY_SSL", "true").lower() not in ("false", "0", "no")
# Si tu Forti solo acepta token en query (menos habitual en 7.x), pon true:
USE_QUERY_TOKEN = os.getenv("FORTIGATE_TOKEN_IN_QUERY", "false").lower() in ("true", "1", "yes")

ENDPOINT = "/api/v2/monitor/system/status"


def pick_results_row(data: dict) -> dict:
    """FortiOS a veces devuelve results como dict, a veces como lista de un elemento."""
    r = data.get("results")
    if isinstance(r, list) and r:
        return r[0] if isinstance(r[0], dict) else {}
    if isinstance(r, dict):
        return r
    return {}


def main() -> int:
    if not HOST or not TOKEN:
        print("Defina FORTIGATE_HOST y FORTIGATE_API_KEY en studio/.env.local", file=sys.stderr)
        return 1

    if USE_QUERY_TOKEN:
        url = f"https://{HOST}{ENDPOINT}?vdom={VDOM}&access_token={TOKEN}"
        headers = {}
    else:
        url = f"https://{HOST}{ENDPOINT}?vdom={VDOM}"
        headers = {"Authorization": f"Bearer {TOKEN}", "Accept": "application/json"}

    try:
        r = requests.get(url, headers=headers, verify=VERIFY_SSL, timeout=30)
    except requests.RequestException as e:
        print(f"Error de red: {e}", file=sys.stderr)
        return 1

    if r.status_code != 200:
        print(f"HTTP {r.status_code}")
        print(r.text[:2000])
        return 1

    try:
        data = r.json()
    except json.JSONDecodeError:
        print("Respuesta no es JSON:", r.text[:500])
        return 1

    row = pick_results_row(data)
    hostname = row.get("hostname", "—")
    version = row.get("version", "—")
    print("Conexión correcta.")
    print(f"  Hostname: {hostname}")
    print(f"  Versión:  {version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
