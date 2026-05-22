#!/usr/bin/env python3
"""Diagnóstico: URL Filter / webfilter en políticas FortiGate."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import get_fortigate_config, load_env
from app.fortigate_client import fortigate_json

CAPTIVE_POLICY_IDS = {4, 5, 6, 7, 8}


def _first_result(res: dict | None) -> list[dict]:
    if not res:
        return []
    r = res.get("results")
    if isinstance(r, list):
        return r
    if isinstance(r, dict):
        return [r]
    return []


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        print("FortiGate no configurado")
        sys.exit(1)

    print(f"Forti: {cfg.host}\n")

    ok, _, res, raw = fortigate_json(cfg, "GET", "/api/v2/cmdb/webfilter/urlfilter")
    print("=== webfilter/urlfilter profiles ===")
    if not ok:
        print("GET failed:", raw[:500])
    else:
        for p in _first_result(res):
            fid = p.get("id")
            print(f"  id={fid} name={p.get('name')}")
            if fid is not None:
                ok2, _, detail, _ = fortigate_json(
                    cfg, "GET", f"/api/v2/cmdb/webfilter/urlfilter/{fid}"
                )
                if ok2 and detail:
                    ent = detail.get("results") or detail
                    if isinstance(ent, list):
                        ent = ent[0] if ent else {}
                    web = ent.get("web") if isinstance(ent, dict) else []
                    print(f"    entries={len(web or [])}")
                    for w in (web or [])[:5]:
                        print(f"      - {w.get('url')} type={w.get('type')} action={w.get('action')}")

    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/webfilter/profile")
    print("\n=== webfilter/profile (perfiles web) ===")
    if ok:
        for p in _first_result(res):
            print(
                f"  id={p.get('id')} name={p.get('name')} "
                f"web-filter-url={p.get('web-filter-url')} "
                f"web-filter-enable={p.get('web-filter-enable')}"
            )

    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/firewall/ssl-ssh-profile")
    print("\n=== firewall/ssl-ssh-profile (SSL inspection) ===")
    if ok:
        for p in _first_result(res)[:12]:
            print(
                f"  name={p.get('name')} "
                f"ssl-inspection={p.get('ssl-inspection')} "
                f"https={p.get('https')}"
            )

    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/firewall/policy")
    print("\n=== firewall/policy (cautivas + salida WAN) ===")
    if not ok:
        print(raw[:500])
        sys.exit(1)

    policies = _first_result(res)
    for p in sorted(policies, key=lambda x: int(x.get("policyid", 999))):
        pid = int(p.get("policyid", -1))
        groups = [
            (g.get("name") if isinstance(g, dict) else str(g))
            for g in (p.get("groups") or [])
        ]
        is_captive = pid in CAPTIVE_POLICY_IDS or "RDS_CAPTIVE" in str(groups)
        if not is_captive and "wan1" not in str(p.get("dstintf")):
            continue
        utm = p.get("utm-status")
        print(f"\n--- policy {pid} {p.get('name')} ---")
        print(f"  srcintf: {[x.get('name') for x in (p.get('srcintf') or []) if isinstance(x, dict)]}")
        print(f"  dstintf: {[x.get('name') for x in (p.get('dstintf') or []) if isinstance(x, dict)]}")
        print(f"  groups: {groups}")
        print(f"  utm-status: {utm}")
        print(f"  webfilter-profile: {p.get('webfilter-profile')}")
        print(f"  ssl-ssh-profile: {p.get('ssl-ssh-profile')}")
        print(f"  application-list: {p.get('application-list')}")
        print(f"  av-profile: {p.get('av-profile')}")
        print(f"  ips-sensor: {p.get('ips-sensor')}")
        print(f"  logtraffic: {p.get('logtraffic')}")

    # UTM bundle if exists
    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/firewall/policy?format=policyid|name|utm-status|webfilter-profile|ssl-ssh-profile")
    print("\n=== Resumen problemas típicos ===")
    issues: list[str] = []
    for p in policies:
        pid = int(p.get("policyid", -1))
        if pid not in CAPTIVE_POLICY_IDS and pid not in (4, 8):
            dst = [x.get("name") for x in (p.get("dstintf") or []) if isinstance(x, dict)]
            if "wan1" not in dst:
                continue
        if p.get("utm-status") != "enable":
            issues.append(f"Política {pid}: utm-status={p.get('utm-status')} (debe enable)")
        if not p.get("webfilter-profile"):
            issues.append(f"Política {pid}: sin webfilter-profile asignado")
        ssl = p.get("ssl-ssh-profile") or ""
        if ssl in ("", "no-inspection", "certificate-inspection") and pid in CAPTIVE_POLICY_IDS:
            issues.append(
                f"Política {pid}: ssl-ssh-profile='{ssl}' — HTTPS (Google/YouTube) "
                "no se filtra sin SSL deep inspection"
            )
    if issues:
        for i in issues:
            print(f"  [!] {i}")
    else:
        print("  No se detectaron flags obvios por API (revisar manualmente perfiles UTM).")

    ok, _, prof, _ = fortigate_json(
        cfg, "GET", "/api/v2/cmdb/webfilter/profile/SOC_WEBFILTER_PROFILE"
    )
    print("\n=== SOC_WEBFILTER_PROFILE (detalle) ===")
    if ok and prof:
        r = prof.get("results")
        if isinstance(r, list) and r:
            r = r[0]
        elif not isinstance(r, dict):
            r = prof
        for k in (
            "name",
            "web-filter-url",
            "web-filter-enable",
            "web-filter-mode",
            "https-replacemsg",
        ):
            print(f"  {k}: {r.get(k) if isinstance(r, dict) else '?'}")

    print("\n=== Orden de políticas (seq = prioridad, menor primero) ===")
    watch = {4, 5, 6, 7, 8, 300}
    for p in sorted(policies, key=lambda x: int(x.get("seq", 9999))):
        pid = int(p.get("policyid", -1))
        if pid in watch or "SOC-Web" in str(p.get("name", "")):
            print(
                f"  seq={p.get('seq')} policyid={pid} name={p.get('name')} "
                f"src={[x.get('name') for x in (p.get('srcintf') or []) if isinstance(x, dict)]}"
            )


if __name__ == "__main__":
    main()
