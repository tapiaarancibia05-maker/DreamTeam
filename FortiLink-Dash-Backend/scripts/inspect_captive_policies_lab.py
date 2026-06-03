#!/usr/bin/env python3
"""Estado de políticas cautivas y objeto RADIUS en FortiGate lab."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

CAPTIVE_POLICY_IDS = (4, 5, 6, 7, 8)


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        sys.exit("FortiGate no configurado")

    ok, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/user/radius/RDS_RADIUS")
    r = res.get("results") or res
    if isinstance(r, list):
        r = r[0] if r else {}
    print("=== RDS_RADIUS ===")
    for key in ("server", "secret", "authport", "acct-port", "nas-ip"):
        if key in r:
            val = r[key]
            if key == "secret":
                val = "***" if val else val
            print(f"  {key}: {val}")

    print("\n=== Políticas cautivas ===")
    for pid in CAPTIVE_POLICY_IDS:
        ok, st, res, _ = fortigate_json(cfg, "GET", f"/api/v2/cmdb/firewall/policy/{pid}")
        p = res.get("results") or res
        if isinstance(p, list):
            p = p[0] if p else {}
        print(
            f"policy {pid} {p.get('name')!r}: "
            f"status={p.get('status')} "
            f"auth-path={p.get('auth-path')} "
            f"security-mode={p.get('security-mode')} "
            f"groups={[g.get('name') for g in (p.get('groups') or []) if isinstance(g, dict)]} "
            f"srcintf={[x.get('name') for x in (p.get('srcintf') or []) if isinstance(x, dict)]} "
            f"dstintf={[x.get('name') for x in (p.get('dstintf') or []) if isinstance(x, dict)]}"
        )


if __name__ == "__main__":
    main()
