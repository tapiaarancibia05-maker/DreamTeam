#!/usr/bin/env python3
"""Mapeo completo portal cautivo + RADIUS (Forti + referencia AWS)."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

LAN_IFACES = ("lan", "lan2", "lan3", "lan4", "lan5")
CAPTIVE_POLICIES = (3, 4, 5, 6, 7, 8)
GROUPS = ("FL_RADIUS_CP", "RDS_CAPTIVE_GROUP", "FL_LOCAL_CP")
RADIUS_SERVER = os.environ.get("FORTILINK_RADIUS_SERVER", "34.231.132.86")


def _one(res: dict | None) -> dict:
    if not res:
        return {}
    r = res.get("results") if isinstance(res, dict) else res
    if isinstance(r, list):
        return r[0] if r else {}
    return r if isinstance(r, dict) else {}


def _pick(d: dict, keys: tuple[str, ...]) -> dict:
    return {k: d.get(k) for k in keys if k in d or d.get(k) is not None}


def map_radius(cfg) -> dict:
    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/radius/RDS_RADIUS")
    r = _one(res) if ok else {}
    return _pick(
        r,
        (
            "server",
            "radius-port",
            "source-ip",
            "nas-ip",
            "auth-type",
            "all-usergroup",
            "secret",
        ),
    )


def map_group(cfg, name: str) -> dict | None:
    ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/user/group/{name}")
    if not ok:
        return None
    g = _one(res)
    return _pick(
        g,
        (
            "name",
            "group-type",
            "member",
            "match",
            "user-id",
            "password",
            "user-name",
            "email",
            "guest",
            "expire-type",
        ),
    )


def map_user_setting(cfg) -> dict:
    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/setting")
    s = _one(res) if ok else {}
    return _pick(
        s,
        (
            "auth-http-basic",
            "auth-secure-http",
            "auth-on-demand",
            "auth-timeout",
            "auth-timeout-type",
            "redirect-url",
            "auth-redirect-addr",
            "auth-type",
            "auth-portal-timeout",
        ),
    )


def map_interfaces(cfg) -> list[dict]:
    out = []
    for iface in LAN_IFACES:
        ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/system/interface/{iface}")
        if not ok:
            out.append({"name": iface, "error": "not found"})
            continue
        r = _one(res)
        sg = r.get("security-groups") or []
        out.append(
            {
                "name": iface,
                "ip": r.get("ip"),
                "security-mode": r.get("security-mode"),
                "security-groups": [
                    x.get("name") if isinstance(x, dict) else x for x in sg
                ],
            }
        )
    return out


def map_policies(cfg) -> list[dict]:
    out = []
    for pid in CAPTIVE_POLICIES:
        ok, _, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/firewall/policy/{pid}")
        if not ok:
            out.append({"policyid": pid, "error": "not found"})
            continue
        p = _one(res)
        out.append(
            {
                "policyid": pid,
                "name": p.get("name"),
                "status": p.get("status"),
                "srcintf": [i.get("name") for i in (p.get("srcintf") or [])],
                "dstintf": [i.get("name") for i in (p.get("dstintf") or [])],
                "groups": [g.get("name") for g in (p.get("groups") or []) if isinstance(g, dict)],
                "auth-path": p.get("auth-path"),
                "security-mode": p.get("security-mode"),
                "redirect-url": p.get("redirect-url"),
                "auth-redirect-addr": p.get("auth-redirect-addr"),
                "captive-portal-exempt": p.get("captive-portal-exempt"),
                "nat": p.get("nat"),
            }
        )
    return out


def diagnose(cfg) -> list[str]:
    issues = []
    us = map_user_setting(cfg)
    if us.get("auth-http-basic") == "enable":
        issues.append(
            "CRITICO: auth-http-basic=enable provoca popup HTTP del navegador "
            "(no portal cautivo Forti). Debe ser disable."
        )
    for gname in GROUPS[:2]:
        g = map_group(cfg, gname)
        if not g:
            continue
        if g.get("user-id") == "email" and g.get("password") == "auto-generate":
            issues.append(
                f"AVISO: grupo {gname} en modo registro guest "
                "(email/auto-password), no formulario RADIUS clasico."
            )
    rad = map_radius(cfg)
    if rad.get("server") != RADIUS_SERVER:
        issues.append(
            f"AVISO: RDS_RADIUS.server={rad.get('server')} "
            f"(esperado {RADIUS_SERVER} para AWS)."
        )
    for iface in map_interfaces(cfg):
        if iface.get("security-mode") != "captive-portal":
            issues.append(f"AVISO: {iface.get('name')} sin security-mode=captive-portal")
        grps = iface.get("security-groups") or []
        if grps and "FL_RADIUS_CP" not in grps and "RDS_CAPTIVE_GROUP" not in grps:
            issues.append(f"AVISO: {iface.get('name')} grupo cautivo inesperado: {grps}")
    for p in map_policies(cfg):
        if p.get("policyid") == 3:
            continue
        if p.get("auth-path") != "enable":
            issues.append(f"AVISO: policy {p.get('policyid')} auth-path no enable")
        if not p.get("groups"):
            issues.append(f"AVISO: policy {p.get('policyid')} sin grupo de usuarios")
    return issues


def build_report(cfg) -> dict:
    return {
        "radius_aws_target": RADIUS_SERVER,
        "radius": map_radius(cfg),
        "user_setting": map_user_setting(cfg),
        "groups": {n: map_group(cfg, n) for n in GROUPS},
        "interfaces": map_interfaces(cfg),
        "policies": map_policies(cfg),
        "issues": diagnose(cfg),
    }


def main() -> int:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        print("FortiGate no configurado")
        return 1

    report = build_report(cfg)
    out_path = Path(os.environ.get("CAPTIVE_MAP_OUT", ""))
    text = json.dumps(report, indent=2, ensure_ascii=False)
    print(text)
    if out_path:
        Path(out_path).write_text(text, encoding="utf-8")
        print(f"\nGuardado: {out_path}", file=sys.stderr)
    if report["issues"]:
        print("\n=== HALLAZGOS ===", file=sys.stderr)
        for i in report["issues"]:
            print(f" - {i}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
