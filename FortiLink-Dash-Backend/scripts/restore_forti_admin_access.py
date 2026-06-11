#!/usr/bin/env python3
"""
Restaura acceso admin HTTPS/SSH desde cualquier origen en wan1 (emergencia).

Crea local-in permisiva + asegura allowaccess https ssh en wan1.
Ejecutar desde EC2 si el usuario perdió GUI por local-in restrictiva.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import get_fortigate_config, load_env
from app.fortigate_client import fortigate_json


def _results(res: dict | None) -> list:
    if not res:
        return []
    r = res.get("results")
    return r if isinstance(r, list) else ([r] if isinstance(r, dict) else [])


def main() -> int:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        return 1

    ok, st, res, raw = fortigate_json(cfg, "GET", "/api/v2/cmdb/system/interface/wan1")
    if ok and _results(res):
        row = _results(res)[0]
        acc = (row.get("allowaccess") or "").split()
        for need in ("ping", "https", "ssh", "http"):
            if need not in acc:
                acc.append(need)
        allow = " ".join(acc)
        ok2, st2, _, _ = fortigate_json(
            cfg,
            "PUT",
            "/api/v2/cmdb/system/interface/wan1",
            {"allowaccess": allow},
        )
        print(f"wan1 allowaccess -> {allow}: {st2} ok={ok2}")
    else:
        print(f"wan1 GET fail {st} {raw[:200]}")

    body1 = {
        "policyid": 1,
        "intf": "wan1",
        "srcaddr": [{"name": "all"}],
        "dstaddr": [{"name": "all"}],
        "action": "accept",
        "service": [{"name": "ALL"}],
        "schedule": "always",
        "status": "enable",
        "comments": "FortiLink emergency restore admin",
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", "/api/v2/cmdb/firewall/local-in-policy/1", body1)
    print(f"local-in 1 srcaddr=all: {st} ok={ok}")
    if not ok:
        print(raw[:400])

    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/firewall/local-in-policy/2")
    if ok and _results(res):
        fortigate_json(cfg, "DELETE", "/api/v2/cmdb/firewall/local-in-policy/2")
        print("local-in 2 eliminada")

    print("Prueba: https://fortidream.fortiddns.com:8443 desde tu PC")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
