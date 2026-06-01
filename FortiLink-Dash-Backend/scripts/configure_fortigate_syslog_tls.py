#!/usr/bin/env python3
"""Configura FortiGate para enviar syslog confiable+TLS al servidor EC2 (puerto 6514)."""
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
SYSLOG_PORT = 6514


def main() -> None:
    load_env()
    cfg = get_fortigate_config()
    if not cfg:
        print("FortiGate no configurado en .env.local")
        sys.exit(1)

    # FortiOS: log.syslogd/setting es objeto único con server, port, mode, enc-algorithm
    ok, status, current, raw = fortigate_json(cfg, "GET", "/api/v2/cmdb/log.syslogd/setting")
    print("GET status", status, "ok", ok)
    if current:
        print("Actual:", json.dumps(current, indent=2)[:1500])

    body = {
        "status": "enable",
        "server": SYSLOG_SERVER,
        "port": str(SYSLOG_PORT),
        "mode": "reliable",
        "enc-algorithm": "high",
        "ssl-min-proto-version": "TLSv1-2",
        "certificate": "Fortinet_Factory",
    }

    ok2, status2, res2, raw2 = fortigate_json(
        cfg, "PUT", "/api/v2/cmdb/log.syslogd/setting", body
    )
    print("PUT status", status2, "ok", ok2)
    if res2:
        print(json.dumps(res2, indent=2)[:1500])
    else:
        print(raw2[:1500])

    if not ok2:
        # Intento alternativo: crear fila en syslogd2 si el firmware usa tabla múltiple
        body2 = {
            "name": "FortiLink_Syslog_TLS",
            "status": "enable",
            "server": SYSLOG_SERVER,
            "port": SYSLOG_PORT,
            "mode": "reliable",
            "enc-algorithm": "high",
        }
        ok3, status3, res3, raw3 = fortigate_json(
            cfg, "POST", "/api/v2/cmdb/log.syslogd2/setting", body2
        )
        print("POST syslogd2 status", status3, "ok", ok3, raw3[:1000])

    ok4, _, after, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/log.syslogd/setting")
    if after:
        print("Después:", json.dumps(after, indent=2)[:1500])
    sys.exit(0 if ok2 or ok3 else 1)


if __name__ == "__main__":
    main()
