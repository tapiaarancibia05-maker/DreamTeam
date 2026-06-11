#!/usr/bin/env python3
"""
Diagnóstico acceso Cisco vía Forti (seguridad: EC2 → SSH Forti → Telnet switch).

Ejecutar en EC2 con .env.local cargado.
"""
from __future__ import annotations

import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.cisco_config import get_cisco_config, get_cisco_transport, get_forti_jump_config
from app.config import get_fortigate_config, load_env
from app.fortigate_client import fortigate_json

AWS_IP = "34.231.132.86"


def _results(res: dict | None) -> list[dict]:
    if not res:
        return []
    r = res.get("results")
    if isinstance(r, list):
        return r
    if isinstance(r, dict):
        return [r]
    return []


def tcp_banner(host: str, port: int, timeout: float = 8.0) -> str:
    try:
        with socket.create_connection((host, port), timeout=timeout) as s:
            s.settimeout(3.0)
            try:
                data = s.recv(128)
                return data.decode(errors="replace").strip() or "(sin banner)"
            except socket.timeout:
                return "(TCP OK, sin banner)"
    except OSError as exc:
        return f"ERROR: {exc}"


def main() -> int:
    load_env()
    cfg = get_fortigate_config()
    cisco = get_cisco_config()
    jump = get_forti_jump_config()
    transport = get_cisco_transport()

    print("=== Cisco vía Forti — diagnóstico ===\n")
    print(f"transport={transport}")
    print(f"switch={cisco.host if cisco else 'NO CONFIG'}")
    print(f"forti_jump={jump.host}:{jump.port if jump else '-'}")
    print(f"forti_api={cfg.host if cfg else 'NO CONFIG'}")

    if cfg:
        ok, st, data, _ = fortigate_json(cfg, "GET", "/api/v2/monitor/system/status")
        print(f"\n[API Forti] reachable={ok} http={st}")
        if ok and data:
            row = _results(data)
            if row:
                print(f"  hostname={row[0].get('hostname')} version={row[0].get('version')}")

        ok2, _, res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/system/interface/wan1")
        if ok2:
            row = _results(res)
            if row:
                print(f"[wan1] allowaccess={row[0].get('allowaccess')}")

        ok3, _, res3, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/firewall/local-in-policy")
        if ok3:
            for p in _results(res3):
                srcs = [s.get("name") for s in (p.get("srcaddr") or []) if isinstance(s, dict)]
                if "FL_AWS" in " ".join(srcs) or (p.get("intf") or "") == "wan1":
                    print(
                        f"[local-in] id={p.get('policyid')} intf={p.get('intf')} "
                        f"src={srcs} action={p.get('action')}"
                    )

        ok4, _, res4, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/firewall/policy")
        if ok4:
            for p in _results(res4):
                if "FL_AWS" in (p.get("name") or ""):
                    print(f"[policy] {p.get('name')} id={p.get('policyid')} service={p.get('service')}")

    if jump:
        host = jump.host.split(":")[0]
        print(f"\n[SSH {host}:{jump.port}] desde esta máquina")
        banner = tcp_banner(host, jump.port)
        print(f"  banner: {banner}")
        if "dropbear" in banner.lower():
            print("  >>> El banner es dropbear (CPE/router), NO FortiGate.")
            print("  >>> Reenviar puerto 22 del CPE hacia wan1 del Forti, o usar puerto alternativo.")
        elif "forti" in banner.lower() or "FGT" in banner:
            print("  >>> Banner parece FortiGate — SSH debería funcionar si credenciales OK.")

    print(f"\n[Prueba salto Cisco]")
    if not cisco:
        print("  FALTA: CISCO_LAN5_HOST / CISCO_SSH_USER / CISCO_SSH_PASSWORD")
        return 1
    if transport == "forti_ssh" and not jump:
        print("  FALTA: FORTIGATE_USERNAME / FORTIGATE_PASSWORD para SSH")
        return 1

    from app.cisco_client import CiscoTelnetError, fetch_switch_snapshot

    try:
        snap = fetch_switch_snapshot(cisco)
        print(f"  OK {snap['device'].get('hostname')} puertos={len(snap['interfaces'])}")
        return 0
    except CiscoTelnetError as exc:
        print(f"  ERROR: {exc}")
        if "SSH" in str(exc) or "banner" in str(exc).lower():
            print("\nAcción requerida (red/CPE):")
            print(f"  1. En router/CPE: DNAT puerto 22 → FortiGate wan1:22")
            print(f"  2. Permitir origen {AWS_IP} en firewall del CPE")
            print("  3. Verificar wan1 allowaccess incluye ssh + local-in-policy FL_AWS_BACKEND_SSH")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
