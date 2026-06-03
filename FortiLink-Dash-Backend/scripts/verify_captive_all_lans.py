#!/usr/bin/env python3
"""
Verifica portal cautivo + RADIUS en lan…lan5 (FortiGate AWS/lab).
Salida: OK/FAIL por interfaz y políticas 4-8.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

INTERFACES = ("lan", "lan2", "lan3", "lan4", "lan5")
EXPECTED_GROUP = "FL_RADIUS_CP"
CAPTIVE_POLICY_IDS = (4, 5, 6, 7, 8)


def _iface_ok(cfg, name: str) -> tuple[bool, str]:
    ok, st, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/system/interface/{name}")
    if not ok or not res:
        return False, f"GET interface HTTP {st}"
    row = (res.get("results") or [res])[0]
    mode = row.get("security-mode") or ""
    groups = [g.get("name") for g in (row.get("security-groups") or []) if g.get("name")]
    if mode != "captive-portal":
        return False, f"security-mode={mode!r} (esperado captive-portal)"
    if EXPECTED_GROUP not in groups:
        return False, f"security-groups={groups} (falta {EXPECTED_GROUP})"
    return True, f"captive-portal + {EXPECTED_GROUP}"


def _policy_ok(cfg, pid: int) -> tuple[bool, str]:
    ok, st, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/firewall/policy/{pid}")
    if not ok or not res:
        return False, f"policy {pid} HTTP {st}"
    row = (res.get("results") or [res])[0]
    auth = row.get("auth-path") or row.get("auth_path") or ""
    groups = [g.get("name") for g in (row.get("groups") or []) if g.get("name")]
    if str(auth).lower() not in ("enable", "enabled", "1"):
        return False, f"auth-path={auth!r}"
    if EXPECTED_GROUP not in groups:
        return False, f"groups={groups}"
    return True, "auth-path + FL_RADIUS_CP"


def main() -> int:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        print("FortiGate no configurado (.env.local)")
        return 1

    fails = 0
    print("=== Interfaces cautivas ===")
    for iface in INTERFACES:
        ok, msg = _iface_ok(cfg, iface)
        mark = "OK" if ok else "FAIL"
        print(f"  [{mark}] {iface}: {msg}")
        if not ok:
            fails += 1

    print("\n=== Políticas cautivas (IDs 4-8) ===")
    for pid in CAPTIVE_POLICY_IDS:
        ok, msg = _policy_ok(cfg, pid)
        mark = "OK" if ok else "FAIL"
        print(f"  [{mark}] policy {pid}: {msg}")
        if not ok:
            fails += 1

    ok_r, st, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/setting")
    if ok_r and res:
        raw = res.get("results")
        if isinstance(raw, list) and raw:
            row = raw[0]
        elif isinstance(res, dict) and res.get("auth-http-basic") is not None:
            row = res
        else:
            row = {}
        basic = row.get("auth-http-basic") or row.get("auth_http_basic")
        print(f"\n  user/setting auth-http-basic={basic!r} (esperado disable)")
        if str(basic).lower() not in ("disable", "disabled", "0"):
            print("  [FAIL] HTTP Basic activo → popup navegador")
            fails += 1
        else:
            print("  [OK] Sin popup HTTP Basic")

    print()
    if fails:
        print(f"Resultado: {fails} fallo(s). Ejecute fix_fortigate_captive_aws_full.py")
        return 1
    print("Resultado: todas las LANs y políticas OK en API.")
    print("Prueba física: conectar PC a cada VLAN y abrir http://neverssl.com")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
