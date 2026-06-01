#!/usr/bin/env python3
"""Restaura syslog UDP 514 hacia EC2 (laboratorio) cuando TLS 6514 no recibe tráfico."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import load_env, get_fortigate_config
from app.fortigate_client import fortigate_json

SYSLOG_SERVER = os.environ.get("FORTILINK_SYSLOG_SERVER", "52.4.87.6")
SYSLOG_PORT = 514


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        print("FortiGate no configurado")
        sys.exit(1)

    body = {
        "status": "enable",
        "server": SYSLOG_SERVER,
        "port": str(SYSLOG_PORT),
        "mode": "udp",
        "enc-algorithm": "disable",
    }
    ok, status, res, raw = fortigate_json(cfg, "PUT", "/api/v2/cmdb/log.syslogd/setting", body)
    print("PUT", status, ok, json.dumps(res or {}, indent=2)[:800] if res else raw[:800])
    ok2, _, after, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/log.syslogd/setting")
    if after:
        print("Config:", json.dumps(after.get("results", after), indent=2)[:600])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
