#!/usr/bin/env python3
"""
Corrige portal cautivo solo en interfaz lan (hard-switch 192.168.10.x).

Problemas típicos:
- HTTP/HTTPS en allowaccess compite con la página cautiva del Forti.
- Política 3 (éxito :8000) con prioridad mayor que política 5 y srcintf=lan.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

GROUP = "FL_RADIUS_CP"
POLICY_CAPTIVE = 5
POLICY_SUCCESS = 3
SUCCESS_SRC = ("lan2", "lan3", "lan4", "lan5")  # sin lan: evita capturar tráfico antes del cautivo


def main() -> int:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        print("FortiGate no configurado")
        return 1

    # 1) Quitar HTTP/HTTPS admin en lan (lan4/lan5 funcionan sin allowaccess HTTP)
    ok, st, _, raw = fortigate_json(
        cfg,
        "PUT",
        "/api/v2/cmdb/system/interface/lan",
        {
            "security-mode": "captive-portal",
            "security-groups": [{"name": GROUP}],
            "allowaccess": "ping ssh",
        },
    )
    print(f"[1] interface lan allowaccess=ping ssh: {st} ok={ok}")
    if not ok:
        print(raw[:400])

    # 2) Política cautiva lan → wan (reforzar igual que lan3)
    ok, st, _, raw = fortigate_json(
        cfg,
        "PUT",
        f"/api/v2/cmdb/firewall/policy/{POLICY_CAPTIVE}",
        {
            "name": "LAN1-TO-ISP",
            "srcintf": [{"name": "lan"}],
            "dstintf": [{"name": "wan1"}],
            "srcaddr": [{"name": "all"}],
            "dstaddr": [{"name": "all"}],
            "service": [{"name": "ALL"}],
            "schedule": "always",
            "action": "accept",
            "nat": "enable",
            "groups": [{"name": GROUP}],
            "auth-path": "enable",
            "auth-redirect-addr": "",
            "redirect-url": "http://www.google.com",
            "captive-portal-exempt": "disable",
            "status": "enable",
        },
    )
    print(f"[2] policy {POLICY_CAPTIVE} LAN cautivo: {st} ok={ok}")
    if not ok:
        print(raw[:500])

    # 3) Política éxito :8000 sin lan (prioridad 3 no bloquea el cautivo en 192.168.10.x)
    ok, st, _, raw = fortigate_json(
        cfg,
        "PUT",
        f"/api/v2/cmdb/firewall/policy/{POLICY_SUCCESS}",
        {
            "srcintf": [{"name": n} for n in SUCCESS_SRC],
            "captive-portal-exempt": "enable",
            "auth-path": "disable",
            "nat": "enable",
        },
    )
    print(f"[3] policy {POLICY_SUCCESS} sin lan + exempt: {st} ok={ok}")
    if not ok:
        print(raw[:400])

    # 4) Política dedicada post-login lan → backend :8000 (prioridad baja, después del 5)
    addr = "FL_BACKEND_AWS"
    svc = "FL_BACKEND_TCP_8000"
    backend_ip = __import__("os").environ.get("FORTILINK_RADIUS_SERVER", "34.231.132.86")
    fortigate_json(
        cfg,
        "PUT",
        f"/api/v2/cmdb/firewall/address/{addr}",
        {"subnet": f"{backend_ip}/32", "type": "ipmask"},
    )
    body_new = {
        "policyid": 9,
        "name": "LAN-Success-Page-AWS",
        "status": "enable",
        "action": "accept",
        "srcintf": [{"name": "lan"}],
        "dstintf": [{"name": "wan1"}],
        "srcaddr": [{"name": "all"}],
        "dstaddr": [{"name": addr}],
        "service": [{"name": svc}],
        "schedule": "always",
        "nat": "enable",
        "groups": [{"name": GROUP}],
        "auth-path": "disable",
        "captive-portal-exempt": "enable",
        "logtraffic": "all",
    }
    ok, st, _, raw = fortigate_json(
        cfg, "PUT", "/api/v2/cmdb/firewall/policy/9", body_new
    )
    if not ok and st == 404:
        ok, st, _, raw = fortigate_json(
            cfg, "POST", "/api/v2/cmdb/firewall/policy", body_new
        )
    print(f"[4] policy 9 LAN success page: {st} ok={ok}")
    if not ok:
        print(raw[:400])

    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/system/interface/lan")
    r = (res.get("results") or res)[0]
    print(
        "\nVERIFY lan:",
        json.dumps(
            {
                "type": r.get("type"),
                "allowaccess": r.get("allowaccess"),
                "security-mode": r.get("security-mode"),
                "security-groups": r.get("security-groups"),
            },
            indent=2,
        ),
    )
    print("\nPrueba en 192.168.10.x: http://neverssl.com (ventana privada)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
