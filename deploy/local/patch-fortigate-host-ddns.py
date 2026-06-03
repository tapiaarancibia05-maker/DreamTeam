#!/usr/bin/env python3
"""Actualiza FORTIGATE_HOST en .env.local (lab DDNS :8443)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

HOST = os.environ.get("FORTIGATE_HOST", "fortidream.fortiddns.com:8443")
PROTECTED = os.environ.get("FORTIGATE_PROTECTED_INTERFACES", "wan1")
ENV_PATH = Path(os.environ.get("ENV_FILE", Path.home() / "FortiLink-Dash-Backend" / ".env.local"))


def upsert(lines: list[str], key: str, value: str) -> list[str]:
    prefix = f"{key}="
    out = [ln for ln in lines if not ln.startswith(prefix)]
    out.append(f"{prefix}{value}")
    return out


def main() -> None:
    lines = ENV_PATH.read_text().splitlines() if ENV_PATH.exists() else []
    lines = upsert(lines, "FORTIGATE_HOST", HOST)
    lines = upsert(lines, "FORTIGATE_PROTECTED_INTERFACES", PROTECTED)
    if not any(ln.startswith("FORTIGATE_VERIFY_SSL=") for ln in lines):
        lines.append("FORTIGATE_VERIFY_SSL=false")
    if not any(ln.startswith("FORTIGATE_TOKEN_IN_QUERY=") for ln in lines):
        lines.append("FORTIGATE_TOKEN_IN_QUERY=true")
    ENV_PATH.write_text("\n".join(lines) + "\n")
    ENV_PATH.chmod(0o600)
    print(f"OK {ENV_PATH}")
    print(f"  FORTIGATE_HOST={HOST}")
    print(f"  FORTIGATE_PROTECTED_INTERFACES={PROTECTED}")


if __name__ == "__main__":
    main()
