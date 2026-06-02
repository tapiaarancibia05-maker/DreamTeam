#!/usr/bin/env python3
"""Diagnóstico portal cautivo + RADIUS + RDS (lab)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.db import db_connection, get_db_config
from app.fortigate_client import fortigate_json


def main() -> None:
    load_env()
    print("=== RDS / users ===")
    cfg = get_db_config()
    if not cfg:
        print("DB no configurada en backend")
    else:
        try:
            with db_connection(cfg) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT ID, Username FROM users ORDER BY ID")
                    for row in cur.fetchall():
                        print(" user:", row)
                    cur.execute("SELECT username, value FROM radcheck LIMIT 10")
                    for row in cur.fetchall():
                        print(" radcheck:", row)
        except Exception as exc:
            print(" ERROR DB:", exc)

    print("\n=== FreeRADIUS log (FortiGate 192.168.1.101) ===")
    try:
        out = subprocess.run(
            [
                "sudo",
                "grep",
                "-E",
                "192.168.1.101|Access-Accept|Access-Reject",
                "/var/log/freeradius/radius.log",
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        lines = (out.stdout or "").strip().splitlines()
        print(f" lineas: {len(lines)}")
        for line in lines[-15:]:
            print(" ", line[:120])
    except Exception as exc:
        print(" log:", exc)

    print("\n=== FortiGate RADIUS ===")
    fg = get_fortigate_config()
    if not fg:
        print(" FortiGate no configurado")
        return
    ok, st, res, _ = fortigate_json(fg, "GET", "/api/v2/cmdb/user/radius/RDS_RADIUS")
    print(f" GET RDS_RADIUS: {st} ok={ok}")
    if res:
        r = res.get("results") or res
        if isinstance(r, list) and r:
            r = r[0]
        if isinstance(r, dict):
            print(f"  server={r.get('server')} authport={r.get('authport')}")

    for gname in ("RDS_CAPTIVE_GROUP",):
        ok, st, res, _ = fortigate_json(fg, "GET", f"/api/v2/cmdb/user/group/{gname}")
        print(f"\n GET user/group/{gname}: {st} ok={ok}")
        if res:
            r = res.get("results") or res
            if isinstance(r, list) and r:
                r = r[0]
            if isinstance(r, dict):
                for key in (
                    "name",
                    "group-type",
                    "password",
                    "auth-concurrent-override",
                    "auth-concurrent-value",
                    "member",
                ):
                    if key in r:
                        print(f"  {key}: {r.get(key)}")

    ok, _, res, _ = fortigate_json(fg, "GET", "/api/v2/cmdb/firewall/policy")
    if res:
        for p in res.get("results") or []:
            name = str(p.get("name") or "")
            groups = p.get("groups") or []
            gnames = [g.get("name") if isinstance(g, dict) else g for g in groups]
            if "captive" in name.lower() or "RDS" in str(gnames):
                print(
                    f" policy {p.get('policyid')} {name!r} "
                    f"mode={p.get('security-mode')} groups={gnames} "
                    f"redirect={p.get('redirect-url', '')[:60]}"
                )


if __name__ == "__main__":
    main()
