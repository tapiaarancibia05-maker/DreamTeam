#!/usr/bin/env python3
"""Permite LANs → backend :8000 y restaura redirect /conexion-exitosa."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

BACKEND_IP = os.environ.get("FORTILINK_CAPTIVE_REDIRECT_ADDR", "192.168.1.110")
REDIRECT_URL = os.environ.get(
    "FORTILINK_CAPTIVE_REDIRECT_URL",
    f"http://{BACKEND_IP}:8000/conexion-exitosa",
)
ADDR_NAME = "FL_BACKEND_110"
SVC_NAME = "FL_BACKEND_TCP_8000"
POLICY_NAME = "FL-Captive-Success-Page"
POLICY_ID = int(os.environ.get("FORTILINK_SUCCESS_POLICY_ID", "3"))
GROUP = "FL_RADIUS_CP"
LAN_IFACES = ("lan", "lan2", "lan3", "lan4", "lan5")
CAPTIVE_POLICY_IDS = (4, 5, 6, 7, 8)


def _put_addr(cfg) -> None:
    body = {
        "name": ADDR_NAME,
        "subnet": f"{BACKEND_IP}/32",
        "type": "ipmask",
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", f"/api/v2/cmdb/firewall/address/{ADDR_NAME}", body)
    if not ok and st == 404:
        ok, st, _, raw = fortigate_json(cfg, "POST", "/api/v2/cmdb/firewall/address", body)
    print(f"address {ADDR_NAME} -> {st} ok={ok}")
    if not ok:
        print(raw[:400])


def _put_service(cfg) -> None:
    body = {
        "name": SVC_NAME,
        "tcp-portrange": "8000",
        "udp-portrange": "",
    }
    ok, st, _, raw = fortigate_json(
        cfg, "PUT", f"/api/v2/cmdb/firewall.service/custom/{SVC_NAME}", body
    )
    if not ok and st == 404:
        ok, st, _, raw = fortigate_json(cfg, "POST", "/api/v2/cmdb/firewall.service/custom", body)
    print(f"service {SVC_NAME} -> {st} ok={ok}")
    if not ok:
        print(raw[:400])


def _put_success_policy(cfg) -> None:
    body = {
        "policyid": POLICY_ID,
        "name": POLICY_NAME,
        "status": "enable",
        "action": "accept",
        "srcintf": [{"name": n} for n in LAN_IFACES],
        "dstintf": [{"name": "wan1"}],
        "srcaddr": [{"name": "all"}],
        "dstaddr": [{"name": ADDR_NAME}],
        "service": [{"name": SVC_NAME}],
        "schedule": "always",
        "nat": "disable",
        "groups": [{"name": GROUP}],
        "auth-path": "disable",
        "captive-portal-exempt": "enable",
        "logtraffic": "all",
        "comments": "Lab: pantalla conexion-exitosa post-login cautivo",
    }
    ok, st, _, raw = fortigate_json(
        cfg, "PUT", f"/api/v2/cmdb/firewall/policy/{POLICY_ID}", body
    )
    if not ok and st == 404:
        ok, st, _, raw = fortigate_json(cfg, "POST", "/api/v2/cmdb/firewall/policy", body)
    print(f"policy {POLICY_ID} {POLICY_NAME} -> {st} ok={ok}")
    if not ok:
        print(raw[:600])


def _put_redirects(cfg) -> None:
    body_s = {
        "auth-secure-http": "disable",
        "redirect-url": REDIRECT_URL,
        "auth-redirect-addr": BACKEND_IP,
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", "/api/v2/cmdb/user/setting", body_s)
    print(f"user/setting redirect -> {st} ok={ok}")

    for pid in CAPTIVE_POLICY_IDS:
        body = {
            "redirect-url": REDIRECT_URL,
            "auth-redirect-addr": BACKEND_IP,
        }
        ok, st, _, raw = fortigate_json(
            cfg, "PUT", f"/api/v2/cmdb/firewall/policy/{pid}", body
        )
        print(f"policy {pid} redirect -> {st} ok={ok}")


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("FortiGate no configurado")

    print(f"redirect-url={REDIRECT_URL}")
    _put_addr(cfg)
    _put_service(cfg)
    _put_success_policy(cfg)
    _put_redirects(cfg)

    ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/firewall/policy/{POLICY_ID}")
    if ok:
        p = (res.get("results") or res)[0]
        print(
            "VERIFY policy:",
            json.dumps(
                {
                    "name": p.get("name"),
                    "dstaddr": p.get("dstaddr"),
                    "service": p.get("service"),
                    "nat": p.get("nat"),
                    "captive-portal-exempt": p.get("captive-portal-exempt"),
                },
                indent=2,
            ),
        )


if __name__ == "__main__":
    main()
