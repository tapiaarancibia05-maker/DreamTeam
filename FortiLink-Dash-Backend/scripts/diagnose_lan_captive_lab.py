#!/usr/bin/env python3
"""Compara interfaz lan (hard-switch) vs lan3 que funciona."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json


def _one(res: dict | None) -> dict:
    if not res:
        return {}
    r = res.get("results") if isinstance(res, dict) else res
    if isinstance(r, list):
        return r[0] if r else {}
    return r if isinstance(r, dict) else {}


def dump_iface(cfg, name: str) -> None:
    ok, st, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/system/interface/{name}")
    r = _one(res) if ok else {}
    keys = (
        "name",
        "type",
        "vdom",
        "ip",
        "security-mode",
        "security-groups",
        "security-external-web",
        "security-redirect-url",
        "device-identification",
        "member",
        "vlanid",
        "interface",
        "role",
        "status",
        "dhcp-server",
    )
    print(f"\n=== interface {name} (HTTP {st}) ===")
    print(json.dumps({k: r.get(k) for k in keys if r.get(k) is not None}, indent=2))


def dump_policy(cfg, pid: int) -> None:
    ok, st, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/firewall/policy/{pid}")
    p = _one(res) if ok else {}
    print(f"\n=== policy {pid} {p.get('name')} ===")
    print(
        json.dumps(
            {
                "policyid": p.get("policyid"),
                "srcintf": p.get("srcintf"),
                "dstintf": p.get("dstintf"),
                "srcaddr": p.get("srcaddr"),
                "dstaddr": p.get("dstaddr"),
                "groups": p.get("groups"),
                "auth-path": p.get("auth-path"),
                "security-mode": p.get("security-mode"),
                "redirect-url": p.get("redirect-url"),
                "auth-redirect-addr": p.get("auth-redirect-addr"),
                "captive-portal-exempt": p.get("captive-portal-exempt"),
                "nat": p.get("nat"),
                "action": p.get("action"),
                "status": p.get("status"),
                "schedule": p.get("schedule"),
                "service": p.get("service"),
                "policyid-order": p.get("policyid"),
            },
            indent=2,
        )[:2000],
    )


def list_policies_for_src(cfg, src: str) -> None:
    ok, st, res, _ = fortigate_json(
        cfg, "GET", "/api/v2/cmdb/firewall/policy", params={"start": 0, "count": 50}
    )
    if not ok:
        print("No se pudo listar políticas", st)
        return
    rows = res.get("results") or []
    print(f"\n=== Políticas que mencionan srcintf {src} ===")
    for p in rows:
        srcs = [i.get("name") for i in (p.get("srcintf") or []) if isinstance(i, dict)]
        if src in srcs:
            print(
                f"  id={p.get('policyid')} name={p.get('name')} "
                f"action={p.get('action')} auth-path={p.get('auth-path')} "
                f"groups={[g.get('name') for g in (p.get('groups') or [])]}"
            )


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("no cfg")

    for iface in ("lan", "lan1", "lan3"):
        dump_iface(cfg, iface)

    dump_policy(cfg, 5)
    dump_policy(cfg, 7)
    dump_policy(cfg, 3)
    list_policies_for_src(cfg, "lan")
    list_policies_for_src(cfg, "lan3")


if __name__ == "__main__":
    main()
