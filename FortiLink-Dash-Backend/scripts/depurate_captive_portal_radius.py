#!/usr/bin/env python3
"""
Depura portal cautivo: quita HTTP Basic (popup navegador) y modo guest/registro;
deja login RADIUS en pagina cautiva Forti.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

RADIUS_NAME = "RDS_RADIUS"
RADIUS_SERVER = os.environ.get("FORTILINK_RADIUS_SERVER", "34.231.132.86")
RADIUS_SECRET = os.environ.get("FORTILINK_RADIUS_SECRET", "FortiLink_Radius_Lab_2025!")
FORTI_SOURCE = os.environ.get("FORTIGATE_RADIUS_SOURCE_IP", "192.168.1.101")
FORTI_NAS = os.environ.get("FORTIGATE_NAS_IP", "192.168.1.101")
GROUP = "FL_RADIUS_CP"
LEGACY_GROUP = "RDS_CAPTIVE_GROUP"
INTERFACES = ("lan", "lan2", "lan3", "lan4", "lan5")
CAPTIVE_POLICY_IDS = (4, 5, 6, 7, 8)
REDIRECT = os.environ.get("FORTILINK_CAPTIVE_REDIRECT", "http://www.google.com")


def _one(res: dict | None) -> dict:
    if not res:
        return {}
    r = res.get("results") if isinstance(res, dict) else res
    if isinstance(r, list):
        return r[0] if r else {}
    return r if isinstance(r, dict) else {}


def step_radius(cfg) -> None:
    body = {
        "server": RADIUS_SERVER,
        "radius-port": 1812,
        "secret": RADIUS_SECRET,
        "auth-type": "pap",
        "all-usergroup": "enable",
        "source-ip": FORTI_SOURCE,
        "nas-ip": FORTI_NAS,
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", f"/api/v2/cmdb/user/radius/{RADIUS_NAME}", body)
    print(f"[1] RADIUS -> {RADIUS_SERVER}: {st} ok={ok}")
    if not ok:
        print(raw[:500])


def step_user_setting(cfg) -> None:
    body = {
        "auth-http-basic": "disable",
        "auth-secure-http": "disable",
        "auth-on-demand": "implicitly",
        "auth-redirect-addr": "",
        "redirect-url": REDIRECT,
        "auth-timeout": 30,
        "auth-timeout-type": "hard-timeout",
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", "/api/v2/cmdb/user/setting", body)
    print(f"[2] user/setting (sin HTTP Basic): {st} ok={ok}")
    if not ok:
        print(raw[:400])


def step_recreate_group(cfg) -> None:
    ok, st, _, _ = fortigate_json(cfg, "DELETE", f"/api/v2/cmdb/user/group/{GROUP}")
    print(f"[3a] DELETE {GROUP}: {st} ok={ok}")

    body = {
        "name": GROUP,
        "group-type": "firewall",
        "member": [{"name": RADIUS_NAME}],
        "match": [{"id": 1, "server-name": RADIUS_NAME, "group-name": "*"}],
    }
    ok, st, _, raw = fortigate_json(cfg, "POST", "/api/v2/cmdb/user/group", body)
    print(f"[3b] POST {GROUP} RADIUS-only: {st} ok={ok}")
    if not ok:
        print(raw[:600])
        ok, st, _, raw = fortigate_json(cfg, "PUT", f"/api/v2/cmdb/user/group/{GROUP}", body)
        print(f"[3c] PUT fallback: {st} ok={ok}")

    # Intentar quitar modo registro guest (si el firmware lo permite)
    scrub = {
        "group-type": "firewall",
        "member": [{"name": RADIUS_NAME}],
        "match": [{"id": 1, "server-name": RADIUS_NAME, "group-name": "*"}],
        "user-id": "disable",
        "password": "disable",
        "user-name": "enable",
        "email": "disable",
        "mobile-phone": "disable",
        "sponsor": "disable",
        "company": "disable",
        "multiple-guest-add": "disable",
    }
    ok, st, _, _ = fortigate_json(cfg, "PUT", f"/api/v2/cmdb/user/group/{GROUP}", scrub)
    print(f"[3d] scrub guest fields: {st} ok={ok}")

    ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/user/group/{GROUP}")
    g = _one(res)
    print(
        "     verify:",
        json.dumps(
            {k: g.get(k) for k in ("group-type", "member", "match", "user-id", "password", "user-name")},
            ensure_ascii=False,
        ),
    )


def step_detach_legacy_group(cfg) -> None:
    for iface in INTERFACES:
        ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/system/interface/{iface}")
        r = _one(res)
        sgs = [
            x.get("name") if isinstance(x, dict) else x
            for x in (r.get("security-groups") or [])
        ]
        if LEGACY_GROUP in sgs:
            print(f"[4] interface {iface} aun usa {LEGACY_GROUP} -> migrar a {GROUP}")


def step_interfaces(cfg) -> None:
    for iface in INTERFACES:
        ok, st, _, raw = fortigate_json(
            cfg,
            "PUT",
            f"/api/v2/cmdb/system/interface/{iface}",
            {
                "security-mode": "captive-portal",
                "security-groups": [{"name": GROUP}],
            },
        )
        print(f"[5] interface {iface}: {st} ok={ok}")
        if not ok:
            print(raw[:200])


def step_policies(cfg) -> None:
    for pid in CAPTIVE_POLICY_IDS:
        ok, st, _, raw = fortigate_json(
            cfg,
            "PUT",
            f"/api/v2/cmdb/firewall/policy/{pid}",
            {
                "groups": [{"name": GROUP}],
                "auth-path": "enable",
                "auth-redirect-addr": "",
                "redirect-url": REDIRECT,
            },
        )
        print(f"[6] policy {pid}: {st} ok={ok}")
        if not ok:
            print(raw[:200])


def main() -> int:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        print("FortiGate no configurado")
        return 1

    print("=== DEPURACION PORTAL CAUTIVO + RADIUS ===\n")
    step_radius(cfg)
    step_user_setting(cfg)
    step_recreate_group(cfg)
    step_detach_legacy_group(cfg)
    step_interfaces(cfg)
    step_policies(cfg)

    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/setting")
    s = _one(res)
    print(
        "\n=== RESULTADO user/setting ===",
        json.dumps(
            {k: s.get(k) for k in ("auth-http-basic", "auth-secure-http", "redirect-url")},
            indent=2,
        ),
    )
    print(
        "\nPrueba: conectate a lan3/lan4, abre http://neverssl.com "
        "y debe aparecer la PAGINA del Forti (no popup del navegador)."
    )
    print("Login: cri.tapiaa@duocuc / Duoc.2026")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
