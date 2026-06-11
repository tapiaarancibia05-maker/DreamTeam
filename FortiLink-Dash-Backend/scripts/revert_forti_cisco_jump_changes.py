#!/usr/bin/env python3
"""
Revierte cambios de enable_aws_ssh_for_cisco_jump (ejecutar con API desde LAN si no hay GUI).

- local-in 1: vuelve a AWS_BACKEND_34.192.212.126 (estado previo documentado)
- Elimina local-in 2 (FL_AWS_BACKEND_SSH) si existe
- Elimina política FL_AWS_to_Forti_SSH (opcional)
No borra el objeto FL_AWS_BACKEND_SSH por si lo usas después.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import get_fortigate_config, load_env
from app.fortigate_client import fortigate_json

OLD_ADDR = "AWS_BACKEND_34.192.212.126"
POLICY_NAME = "FL_AWS_to_Forti_SSH"


def _results(res: dict | None) -> list:
    if not res:
        return []
    r = res.get("results")
    return r if isinstance(r, list) else ([r] if isinstance(r, dict) else [])


def main() -> int:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        print("Sin config Forti en .env.local")
        return 1

    body1 = {
        "policyid": 1,
        "intf": "wan1",
        "srcaddr": [{"name": OLD_ADDR}],
        "dstaddr": [{"name": "all"}],
        "action": "accept",
        "service": [{"name": "ALL"}],
        "schedule": "always",
        "status": "enable",
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", "/api/v2/cmdb/firewall/local-in-policy/1", body1)
    print(f"[1] local-in policy 1 -> {OLD_ADDR}: {st} ok={ok}")
    if not ok:
        print(raw[:400])

    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/firewall/local-in-policy/2")
    if ok and _results(res):
        ok2, st2, _, _ = fortigate_json(cfg, "DELETE", "/api/v2/cmdb/firewall/local-in-policy/2")
        print(f"[2] delete local-in 2: {st2} ok={ok2}")
    else:
        print("[2] local-in 2 no presente")

    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/firewall/policy")
    if ok:
        for p in _results(res):
            if (p.get("name") or "") == POLICY_NAME:
                pid = p.get("policyid")
                ok3, st3, _, _ = fortigate_json(cfg, "DELETE", f"/api/v2/cmdb/firewall/policy/{pid}")
                print(f"[3] delete firewall policy {POLICY_NAME} id={pid}: {st3} ok={ok3}")
                break
        else:
            print(f"[3] politica {POLICY_NAME} no encontrada")

    print("\nSi aun no entras: use GUI/SSH desde 192.168.1.101 (LAN) o consola fisica.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
