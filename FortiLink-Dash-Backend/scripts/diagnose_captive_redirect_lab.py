#!/usr/bin/env python3
"""Diagnóstico redirect cautivo + políticas lan3/lan4."""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json


def main() -> None:
    load_env()
    try:
        with urllib.request.urlopen("http://127.0.0.1:8000/conexion-exitosa", timeout=5) as r:
            body = r.read()
            print(f"backend /conexion-exitosa -> {r.status} bytes={len(body)}")
    except Exception as e:
        print(f"backend ERROR: {e}")

    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("FortiGate no configurado")

    for pid in (4, 5, 6, 7, 8):
        ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/firewall/policy/{pid}")
        p = (res.get("results") or res)[0]
        print(
            f"policy {pid} {p.get('name')!r}: "
            f"src={[x.get('name') for x in p.get('srcintf', []) if isinstance(x, dict)]} "
            f"dst={[x.get('name') for x in p.get('dstintf', []) if isinstance(x, dict)]} "
            f"redirect={p.get('redirect-url')!r} "
            f"auth-path={p.get('auth-path')}"
        )

    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/setting")
    s = res.get("results") or res
    print("auth-secure-http:", s.get("auth-secure-http"))
    print("auth-http-basic:", s.get("auth-http-basic"))


if __name__ == "__main__":
    main()
