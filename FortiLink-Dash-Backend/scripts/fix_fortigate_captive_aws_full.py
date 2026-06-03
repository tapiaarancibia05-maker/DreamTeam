#!/usr/bin/env python3
"""Repara portal cautivo con RADIUS en backend AWS (FortiOS 6.2)."""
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
RADIUS_GROUP = "FL_RADIUS_CP"
# source-ip = IP local del Forti hacia el servidor RADIUS (wan1 en lab = 192.168.1.101).
FORTI_SOURCE_IP = os.environ.get("FORTIGATE_RADIUS_SOURCE_IP", "192.168.1.101").strip()
FORTI_NAS_IP = os.environ.get("FORTIGATE_NAS_IP", "192.168.1.101")
# Tras login: Google siempre alcanzable desde VLANs; luego se puede usar :8000/conexion-exitosa
REDIRECT_URL = os.environ.get("FORTILINK_CAPTIVE_REDIRECT", "http://www.google.com")
CAPTIVE_POLICY_IDS = (4, 5, 6, 7, 8)
INTERFACES = ("lan", "lan2", "lan3", "lan4", "lan5")


def _radius_source_ip(cfg) -> str:
    if FORTI_SOURCE_IP:
        return FORTI_SOURCE_IP
    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/system/interface/wan1")
    if not ok or not res:
        return ""
    r = res.get("results") or res
    if isinstance(r, list) and r:
        r = r[0]
    return (r.get("ip") or "").split()[0]


def main() -> int:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        print("FortiGate no configurado")
        return 1

    src = _radius_source_ip(cfg)
    print(f"RADIUS source-ip (local Forti): {src}")

    body_r = {
        "server": RADIUS_SERVER,
        "radius-port": 1812,
        "secret": RADIUS_SECRET,
        "auth-type": "pap",
        "all-usergroup": "enable",
        "nas-ip": FORTI_NAS_IP,
        "source-ip": src,
    }

    ok, st, _, raw = fortigate_json(cfg, "PUT", f"/api/v2/cmdb/user/radius/{RADIUS_NAME}", body_r)
    print(f"PUT {RADIUS_NAME} -> {RADIUS_SERVER}: {st} ok={ok}")
    if not ok:
        print(raw[:500])
        return 1

    body_g = {
        "group-type": "firewall",
        "member": [{"name": RADIUS_NAME}],
        "match": [{"id": 1, "server-name": RADIUS_NAME, "group-name": "*"}],
    }
    ok, st, _, raw = fortigate_json(cfg, "PUT", f"/api/v2/cmdb/user/group/{RADIUS_GROUP}", body_g)
    print(f"PUT group {RADIUS_GROUP}: {st} ok={ok}")

    ok, st, _, _ = fortigate_json(
        cfg,
        "PUT",
        "/api/v2/cmdb/user/setting",
        {
            "auth-secure-http": "disable",
            "auth-http-basic": "disable",
            "redirect-url": REDIRECT_URL,
            "auth-redirect-addr": "",
        },
    )
    print(f"user/setting redirect={REDIRECT_URL}: {st} ok={ok}")

    for iface in INTERFACES:
        ok, st, _, _ = fortigate_json(
            cfg,
            "PUT",
            f"/api/v2/cmdb/system/interface/{iface}",
            {
                "security-mode": "captive-portal",
                "security-groups": [{"name": RADIUS_GROUP}],
            },
        )
        print(f"interface {iface}: {st} ok={ok}")

    for pid in CAPTIVE_POLICY_IDS:
        ok, st, _, raw = fortigate_json(
            cfg,
            "PUT",
            f"/api/v2/cmdb/firewall/policy/{pid}",
            {
                "groups": [{"name": RADIUS_GROUP}],
                "auth-path": "enable",
                "security-mode": "captive-portal",
                "captive-portal-exempt": "disable",
                "redirect-url": REDIRECT_URL,
            },
        )
        print(f"policy {pid} captive-portal: {st} ok={ok}")
        if not ok:
            print(raw[:200])

    ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/user/radius/{RADIUS_NAME}")
    r = (res.get("results") or res) if res else {}
    if isinstance(r, list) and r:
        r = r[0]
    print(
        "VERIFY radius:",
        json.dumps(
            {k: r.get(k) for k in ("server", "source-ip", "nas-ip", "radius-port", "auth-type")},
            indent=2,
        ),
    )
    for pid in CAPTIVE_POLICY_IDS[:2]:
        ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/firewall/policy/{pid}")
        p = (res.get("results") or res) if res else {}
        if isinstance(p, list) and p:
            p = p[0]
        print(
            f"  policy {pid}: security-mode={p.get('security-mode')} "
            f"groups={[g.get('name') for g in (p.get('groups') or []) if isinstance(g, dict)]}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
