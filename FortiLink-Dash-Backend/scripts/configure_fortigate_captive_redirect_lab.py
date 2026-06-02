#!/usr/bin/env python3
"""Portal cautivo lab: auth-redirect y redirect-url hacia el backend local (.110)."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

CAPTIVE_POLICY_IDS: tuple[int, ...] = (5, 6, 7)
REDIRECT_ADDR = os.environ.get("FORTILINK_CAPTIVE_REDIRECT_ADDR", "192.168.1.110")
REDIRECT_URL = os.environ.get(
    "FORTILINK_CAPTIVE_REDIRECT_URL",
    f"http://{REDIRECT_ADDR}:8000/conexion-exitosa",
)


def _update_user_setting(cfg) -> bool:
    body = {
        "auth-redirect-addr": REDIRECT_ADDR,
        "redirect-url": REDIRECT_URL,
    }
    ok, status, res, raw = fortigate_json(cfg, "PUT", "/api/v2/cmdb/user/setting", body)
    print(f"PUT user/setting redirect -> {status} ok={ok}")
    if not ok:
        print(raw[:600])
        return False
    return True


def _update_captive_policies(cfg) -> int:
    ok, _, res, raw = fortigate_json(cfg, "GET", "/api/v2/cmdb/firewall/policy")
    if not ok or not res:
        print("GET policies failed:", raw[:400])
        return 0
    updated = 0
    for p in res.get("results") or []:
        pid = int(p.get("policyid", -1))
        groups = p.get("groups") or []
        group_names = [
            (g.get("name") if isinstance(g, dict) else str(g)) for g in groups
        ]
        is_captive = pid in CAPTIVE_POLICY_IDS or "RDS_CAPTIVE_GROUP" in group_names
        if not is_captive:
            continue
        body = {
            "auth-redirect-addr": REDIRECT_ADDR,
            "redirect-url": REDIRECT_URL,
        }
        ok_put, st, _, raw_put = fortigate_json(
            cfg, "PUT", f"/api/v2/cmdb/firewall/policy/{pid}", body
        )
        print(f"  policy {pid} ({p.get('name', '')}) PUT {st} ok={ok_put}")
        if not ok_put:
            print("   ", raw_put[:300])
        else:
            updated += 1
    return updated


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        print("FortiGate no configurado en .env.local")
        sys.exit(1)
    print(f"redirect-addr={REDIRECT_ADDR}")
    print(f"redirect-url={REDIRECT_URL}")
    ok1 = _update_user_setting(cfg)
    n = _update_captive_policies(cfg)
    ok2, _, after, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/setting")
    if after:
        r = (after.get("results") or after)
        if isinstance(r, list):
            r = r[0] if r else {}
        print(
            "Verificacion user/setting:",
            json.dumps(
                {
                    k: r.get(k)
                    for k in ("auth-redirect-addr", "redirect-url")
                    if r.get(k) is not None
                },
                indent=2,
            ),
        )
    sys.exit(0 if ok1 and n > 0 else 1)


if __name__ == "__main__":
    main()
