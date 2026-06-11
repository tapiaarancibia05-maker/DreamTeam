"""Configuración switch Cisco (Telnet)."""
from __future__ import annotations

import os
from dataclasses import dataclass

from app.config import load_env


@dataclass
class CiscoConfig:
    host: str
    port: int
    username: str
    password: str
    protected_ports: list[str]


@dataclass
class FortiJumpConfig:
    host: str
    port: int
    username: str
    password: str
    timeout: float


def get_cisco_transport() -> str:
    load_env()
    raw = (os.getenv("CISCO_TRANSPORT") or "forti_ssh").strip().lower()
    if raw in ("direct", "forti_ssh", "forti", "relay"):
        if raw == "direct":
            return "direct"
        if raw == "relay":
            return "relay"
        return "forti_ssh"
    return "forti_ssh"


def get_forti_jump_config() -> FortiJumpConfig | None:
    load_env()
    from app.config import get_fortigate_config

    fg = get_fortigate_config()
    host = (os.getenv("FORTIGATE_SSH_HOST") or "").strip()
    if not host and fg:
        host = fg.host.split(":")[0].strip()
    user = (os.getenv("FORTIGATE_SSH_USER") or os.getenv("FORTIGATE_USERNAME") or "").strip()
    password = (os.getenv("FORTIGATE_SSH_PASSWORD") or os.getenv("FORTIGATE_PASSWORD") or "").strip()
    if not host or not user or not password:
        return None
    port = int((os.getenv("FORTIGATE_SSH_PORT") or "22").strip() or "22")
    timeout = float((os.getenv("CISCO_FORTI_JUMP_TIMEOUT") or "45").strip() or "45")
    return FortiJumpConfig(host=host, port=port, username=user, password=password, timeout=timeout)


def get_cisco_config() -> CiscoConfig | None:
    load_env()
    host = (os.getenv("CISCO_LAN5_HOST") or "").strip()
    user = (os.getenv("CISCO_SSH_USER") or "").strip()
    password = (os.getenv("CISCO_SSH_PASSWORD") or "").strip()
    if not host or not user or not password:
        return None
    port = int((os.getenv("CISCO_TELNET_PORT") or "23").strip() or "23")
    raw = (os.getenv("CISCO_PROTECTED_PORTS") or "Gi0/1").strip()
    protected = [p.strip() for p in raw.split(",") if p.strip()]
    return CiscoConfig(
        host=host,
        port=port,
        username=user,
        password=password,
        protected_ports=protected,
    )
