#!/usr/bin/env python3
"""Ajusta duración de sesión del portal cautivo (auth-timeout en minutos)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import get_fortigate_config, load_env
from app.fortigate_client import fortigate_json

CAPTIVE_POLICY_IDS: tuple[int, ...] = (5, 6, 7)


def _read_user_setting(cfg) -> dict | None:
    ok, status, res, raw = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/setting")
    if not ok:
        print(f"GET user/setting failed ({status}):", raw[:400])
        return None
    results = (res or {}).get("results")
    if isinstance(results, list) and results:
        return results[0]
    if isinstance(results, dict):
        return results
    return res


def _update_user_setting(cfg, minutes: int) -> bool:
    body = {
        "auth-timeout": minutes,
        "auth-timeout-type": "hard-timeout",
        "auth-keepalive": "disable",
        "auth-src-mac": "disable",
    }
    ok, status, res, raw = fortigate_json(cfg, "PUT", "/api/v2/cmdb/user/setting", body)
    print(f"PUT user/setting -> {status} ok={ok}")
    if not ok:
        print(raw[:500])
        return False
    print("response:", (res or {}).get("status", res))
    return True


def _update_captive_policies(cfg, minutes: int) -> int:
    ok, _, res, raw = fortigate_json(cfg, "GET", "/api/v2/cmdb/firewall/policy")
    if not ok or not res:
        print("GET policies failed:", raw[:400])
        return 0
    policies = res.get("results") or []
    updated = 0
    for p in policies:
        pid = int(p.get("policyid", -1))
        groups = p.get("groups") or []
        group_names = [
            (g.get("name") if isinstance(g, dict) else str(g)) for g in groups
        ]
        is_captive = pid in CAPTIVE_POLICY_IDS or "RDS_CAPTIVE_GROUP" in group_names
        if not is_captive:
            continue
        body = {"auth-timeout": minutes, "auth-timeout-type": "hard-timeout"}
        ok_put, st, _, raw_put = fortigate_json(
            cfg, "PUT", f"/api/v2/cmdb/firewall/policy/{pid}", body
        )
        print(
            f"  policy {pid} ({p.get('name', '')}) PUT {st} ok={ok_put}"
        )
        if not ok_put:
            print("   ", raw_put[:300])
        else:
            updated += 1
    return updated


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--minutes",
        type=int,
        default=5,
        help="Duración de sesión cautiva en minutos (default: 5)",
    )
    args = parser.parse_args()
    if args.minutes < 1 or args.minutes > 1440:
        print("minutes debe estar entre 1 y 1440")
        sys.exit(1)

    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        print("FortiGate no configurado (FORTIGATE_HOST + API key)")
        sys.exit(1)

    print(f"Forti: {cfg.host}  vdom={cfg.vdom}  auth-timeout={args.minutes} min")
    before = _read_user_setting(cfg)
    if before:
        print(
            "Antes:",
            "auth-timeout=",
            before.get("auth-timeout"),
            "type=",
            before.get("auth-timeout-type"),
            "keepalive=",
            before.get("auth-keepalive"),
        )

    if not _update_user_setting(cfg, args.minutes):
        sys.exit(1)

    n = _update_captive_policies(cfg, args.minutes)
    print(f"Políticas cautivas actualizadas: {n}")

    after = _read_user_setting(cfg)
    if after:
        print(
            "Después:",
            "auth-timeout=",
            after.get("auth-timeout"),
            "type=",
            after.get("auth-timeout-type"),
        )


if __name__ == "__main__":
    main()
