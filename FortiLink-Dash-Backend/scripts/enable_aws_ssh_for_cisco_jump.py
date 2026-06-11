#!/usr/bin/env python3
"""
Habilita SSH admin en wan1 y política para que el backend AWS abra SSH al Forti
(salto Cisco: execute telnet desde CLI Forti).

Uso (desde PC con .env.local y API Forti):
  python scripts/enable_aws_ssh_for_cisco_jump.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import get_fortigate_config, load_env
from app.fortigate_client import fortigate_json

ADDR_NAME = "FL_AWS_BACKEND_SSH"
POLICY_NAME = "FL_AWS_to_Forti_SSH"
WAN_IFACE = os.environ.get("FORTIGATE_WAN_INTERFACE", "wan1").strip() or "wan1"


def _results(res: dict | None) -> list[dict]:
    if not res:
        return []
    r = res.get("results")
    if isinstance(r, list):
        return r
    if isinstance(r, dict):
        return [r]
    return []


def _merge_allowaccess(current: str, add: str) -> str:
    parts = [p.strip() for p in (current or "").split() if p.strip()]
    for token in add.split():
        if token and token not in parts:
            parts.append(token)
    return " ".join(parts)


def ensure_wan_ssh(cfg) -> bool:
    ok, st, res, raw = fortigate_json(cfg, "GET", f"/api/v2/cmdb/system/interface/{WAN_IFACE}")
    if not ok:
        print(f"GET {WAN_IFACE}: {st} {raw[:300]}")
        return False
    row = _results(res)
    iface = row[0] if row else {}
    before = (iface.get("allowaccess") or "").strip()
    after = _merge_allowaccess(before, "ping https ssh")
    if after == before:
        print(f"[wan] {WAN_IFACE} allowaccess ya incluye ssh: {before}")
        return True
    ok2, st2, _, raw2 = fortigate_json(
        cfg,
        "PUT",
        f"/api/v2/cmdb/system/interface/{WAN_IFACE}",
        {"allowaccess": after},
    )
    print(f"[wan] {WAN_IFACE} allowaccess {before!r} -> {after!r}: {st2} ok={ok2}")
    if not ok2:
        print(raw2[:400])
    return ok2


def ensure_address(cfg, ip: str) -> bool:
    ok, st, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/firewall/address/{ADDR_NAME}")
    if ok and _results(res):
        print(f"[addr] {ADDR_NAME} existe ({ip})")
        return True
    body = {"name": ADDR_NAME, "subnet": f"{ip}/32", "type": "ipmask", "comment": "FortiLink Dash EC2 SSH jump Cisco"}
    ok2, st2, _, raw = fortigate_json(cfg, "POST", "/api/v2/cmdb/firewall/address", body)
    if ok2:
        print(f"[addr] creado {ADDR_NAME} {ip}/32")
        return True
    ok3, st3, _, raw3 = fortigate_json(cfg, "PUT", f"/api/v2/cmdb/firewall/address/{ADDR_NAME}", body)
    print(f"[addr] POST {st2} PUT {st3} ok={ok3}")
    if not ok3:
        print(raw3[:400])
    return ok3


def find_policy_by_name(cfg, name: str) -> int | None:
    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/firewall/policy")
    if not ok:
        return None
    for p in _results(res):
        if (p.get("name") or "").strip() == name:
            return int(p.get("policyid") or p.get("mkey") or 0) or None
    return None


def ensure_ssh_policy(cfg, backend_ip: str) -> bool:
    pid = find_policy_by_name(cfg, POLICY_NAME)
    body = {
        "name": POLICY_NAME,
        "srcintf": [{"name": WAN_IFACE}],
        "dstintf": [{"name": WAN_IFACE}],
        "srcaddr": [{"name": ADDR_NAME}],
        "dstaddr": [{"name": "all"}],
        "action": "accept",
        "schedule": "always",
        "service": [{"name": "SSH"}],
        "nat": "disable",
        "comments": "FortiLink AWS backend SSH (salto Cisco Telnet)",
    }
    if pid:
        ok, st, _, raw = fortigate_json(cfg, "PUT", f"/api/v2/cmdb/firewall/policy/{pid}", body)
        print(f"[policy] actualizada id={pid}: {st} ok={ok}")
    else:
        ok, st, res, raw = fortigate_json(cfg, "POST", "/api/v2/cmdb/firewall/policy", body)
        print(f"[policy] creada: {st} ok={ok}")
        if ok and res:
            r = _results(res)
            if r:
                print(f"  policyid={r[0].get('policyid')}")
    if not ok:
        print(raw[:500])
        return False
    return True


def ensure_local_in_ssh(cfg, backend_ip: str) -> bool:
    """Permite SSH admin en wan1 desde la IP del backend (tráfico hacia el Forti)."""
    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/firewall/local-in-policy")
    if not ok:
        print("[local-in] no se pudo listar")
        return False
    policies = _results(res)
    for p in policies:
        srcs = [s.get("name") for s in (p.get("srcaddr") or []) if isinstance(s, dict)]
        if ADDR_NAME in srcs and (p.get("intf") or "") == WAN_IFACE:
            print(f"[local-in] ya existe policyid={p.get('policyid')} src={ADDR_NAME}")
            return True
    used_ids = {int(p.get("policyid") or 0) for p in policies}
    next_id = max(used_ids, default=0) + 1
    body = {
        "policyid": next_id,
        "intf": WAN_IFACE,
        "srcaddr": [{"name": ADDR_NAME}],
        "dstaddr": [{"name": "all"}],
        "action": "accept",
        "service": [{"name": "ALL"}],
        "schedule": "always",
        "status": "enable",
        "comments": f"FortiLink AWS SSH {backend_ip}",
    }
    ok2, st, _, raw = fortigate_json(cfg, "POST", "/api/v2/cmdb/firewall/local-in-policy", body)
    if ok2:
        print(f"[local-in] creada policyid={next_id} wan1 SSH desde {ADDR_NAME}")
        return True
    ok3, st3, _, raw3 = fortigate_json(
        cfg, "PUT", f"/api/v2/cmdb/firewall/local-in-policy/{next_id}", body
    )
    print(f"[local-in] POST {st} PUT {st3} ok={ok3}")
    if not ok3:
        print(raw3[:500])
    return ok3


def ensure_admin_trusthost(cfg, backend_ip: str) -> None:
    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/system/admin")
    if not ok:
        print("[trusthost] no se pudo listar admins")
        return
    want = f"{backend_ip} 255.255.255.255"
    targets = {"admin", "Dream", os.environ.get("FORTIGATE_API_USER", "Dream")}
    for admin in _results(res):
        name = (admin.get("name") or admin.get("q_origin_key") or "").strip()
        if name not in targets:
            continue
        hosts = [
            (admin.get(f"trusthost{i}") or "").strip()
            for i in range(1, 11)
        ]
        if any(backend_ip in h for h in hosts if h):
            print(f"[trusthost] {name} ya permite {backend_ip}")
            continue
        slot = 1
        for i in range(1, 11):
            if not (admin.get(f"trusthost{i}") or "").strip():
                slot = i
                break
        body = {f"trusthost{slot}": want}
        ok2, st, _, raw = fortigate_json(
            cfg,
            "PUT",
            f"/api/v2/cmdb/system/admin/{name}",
            body,
        )
        print(f"[trusthost] {name} trusthost{slot}={want}: {st} ok={ok2}")
        if not ok2:
            print(raw[:300])


def main() -> int:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        print("FortiGate no configurado (.env.local)")
        return 1
    backend_ip = (os.environ.get("FORTILINK_BACKEND_PUBLIC_IP") or "34.231.132.86").strip()
    print(f"Backend AWS: {backend_ip}  Forti: {cfg.host}")

    ok = ensure_wan_ssh(cfg)
    ok = ensure_address(cfg, backend_ip) and ok
    ok = ensure_ssh_policy(cfg, backend_ip) and ok
    ok = ensure_local_in_ssh(cfg, backend_ip) and ok
    ensure_admin_trusthost(cfg, backend_ip)

    if ok:
        print("\nOK. En EC2: CISCO_TRANSPORT=forti_ssh + FORTIGATE_USERNAME/PASSWORD + CISCO_*")
        print("Prueba: python scripts/test_cisco_forti_jump.py")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
