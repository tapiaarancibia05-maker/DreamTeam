"""Cisco vía relay HTTP en campus (cuando AWS no alcanza SSH :22 al Forti)."""
from __future__ import annotations

import os
from typing import Any

import httpx

from app.cisco_config import CiscoConfig
from app.cisco_client import CiscoTelnetError


def _relay_base() -> str:
    base = (os.getenv("CISCO_RELAY_URL") or "").strip().rstrip("/")
    if not base:
        raise CiscoTelnetError("CISCO_RELAY_URL no configurado")
    return base


def _relay_key() -> str:
    key = (os.getenv("CISCO_RELAY_API_KEY") or "").strip()
    if not key:
        raise CiscoTelnetError("CISCO_RELAY_API_KEY no configurado")
    return key


def _headers() -> dict[str, str]:
    return {"X-Relay-Key": _relay_key()}


def fetch_switch_snapshot_relay(cfg: CiscoConfig) -> dict[str, Any]:
    with httpx.Client(timeout=60.0, verify=False) as client:
        r = client.get(f"{_relay_base()}/snapshot", headers=_headers())
        if r.status_code >= 400:
            raise CiscoTelnetError(f"Relay snapshot fallo: {r.status_code} {r.text[:200]}")
        return r.json()


def set_interface_status_relay(cfg: CiscoConfig, port: str, up: bool) -> None:
    with httpx.Client(timeout=60.0, verify=False) as client:
        r = client.put(
            f"{_relay_base()}/interfaces/{port}",
            headers=_headers(),
            json={"up": up},
        )
        if r.status_code >= 400:
            raise CiscoTelnetError(f"Relay PUT fallo: {r.status_code} {r.text[:200]}")


def set_interface_description_relay(cfg: CiscoConfig, port: str, description: str) -> None:
    with httpx.Client(timeout=60.0, verify=False) as client:
        r = client.put(
            f"{_relay_base()}/interfaces/{port}",
            headers=_headers(),
            json={"description": description},
        )
        if r.status_code >= 400:
            raise CiscoTelnetError(f"Relay PUT fallo: {r.status_code} {r.text[:200]}")
