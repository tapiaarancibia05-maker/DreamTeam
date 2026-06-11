"""Cliente Telnet IOS para Catalyst 2960."""
from __future__ import annotations

import re
import socket
import time
from typing import Any

from app.cisco_config import CiscoConfig

IFACE_ROW_RE = re.compile(
    r"^(?P<port>\S+)\s+"
    r"(?P<name>.*?)\s+"
    r"(?P<status>connected|notconnect|disabled)\s+"
    r"(?P<vlan>\d+)\s+"
    r"(?P<duplex>\S+)\s+"
    r"(?P<speed>\S+)\s+"
    r"(?P<type>.+)$"
)


class CiscoTelnetError(RuntimeError):
    pass


class CiscoTelnetClient:
    def __init__(self, cfg: CiscoConfig, timeout: float = 25.0) -> None:
        self.cfg = cfg
        self.timeout = timeout
        self._sock: socket.socket | None = None

    def __enter__(self) -> CiscoTelnetClient:
        try:
            self._sock = socket.create_connection(
                (self.cfg.host, self.cfg.port),
                timeout=self.timeout,
            )
        except OSError as exc:
            raise CiscoTelnetError(
                f"No se alcanza {self.cfg.host}:{self.cfg.port}. "
                "El backend debe tener ruta a 192.168.50.0/24 (VPN/agente)."
            ) from exc
        buf = self._read(2.5)
        if "username" in buf.lower():
            self._write(self.cfg.username)
        buf += self._read(1.2)
        if "password" in buf.lower():
            self._write(self.cfg.password)
        buf += self._read(1.2)
        if any(x in buf.lower() for x in ("failed", "denied", "invalid")):
            raise CiscoTelnetError("Credenciales Telnet rechazadas")
        self._write("terminal length 0")
        self._read(0.6)
        return self

    def __exit__(self, *_) -> None:
        if self._sock:
            try:
                self._write("exit")
            except OSError:
                pass
            self._sock.close()
            self._sock = None

    def _read(self, wait: float) -> str:
        if not self._sock:
            return ""
        self._sock.settimeout(wait)
        chunks: list[str] = []
        try:
            while True:
                data = self._sock.recv(8192)
                if not data:
                    break
                chunks.append(data.decode("utf-8", errors="replace"))
        except socket.timeout:
            pass
        return "".join(chunks)

    def _write(self, text: str) -> None:
        if not self._sock:
            raise CiscoTelnetError("Sin conexion Telnet")
        self._sock.sendall((text + "\n").encode("ascii", errors="ignore"))

    def run(self, command: str, wait: float = 1.0) -> str:
        self._write(command)
        time.sleep(0.05)
        return self._read(wait)

    def run_config(self, lines: list[str]) -> str:
        out = self.run("configure terminal", 0.8)
        for line in lines:
            out += self.run(line, 0.5)
        out += self.run("end", 0.6)
        return out


def parse_interfaces_status(text: str) -> list[dict[str, Any]]:
    ports: list[dict[str, Any]] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("Port") or "----" in line:
            continue
        m = IFACE_ROW_RE.match(line)
        if not m:
            continue
        status_raw = m.group("status")
        oper = "up" if status_raw == "connected" else "down"
        ports.append(
            {
                "name": m.group("port"),
                "description": (m.group("name") or "").strip() or "—",
                "status": oper,
                "linkStatus": status_raw,
                "vlan": int(m.group("vlan")),
                "duplex": m.group("duplex"),
                "speed": m.group("speed"),
                "mediaType": m.group("type").strip(),
                "ip": "—",
                "mask": "—",
                "type": "physical",
            }
        )
    return ports


def parse_device_info(version_text: str, hostname: str = "SW-LAN5") -> dict[str, Any]:
    model = "Catalyst 2960"
    ios = ""
    serial = ""
    for line in version_text.splitlines():
        if "C2960" in line or "Catalyst" in line:
            m = re.search(r"cisco\s+(\S+)", line, re.I)
            if m:
                model = m.group(1)
        if "Version" in line and "IOS" not in line:
            m = re.search(r"Version\s+([^,]+)", line)
            if m:
                ios = m.group(1).strip()
        if "IOS Software" in line:
            m = re.search(r"Version\s+([^,]+)", line)
            if m:
                ios = m.group(1).strip()
        if "serial number" in line.lower():
            m = re.search(r"serial number\s+(\S+)", line, re.I)
            if m:
                serial = m.group(1)
    return {
        "hostname": hostname,
        "model": model,
        "iosVersion": ios or "12.2(35)SE5",
        "serial": serial,
        "managementIp": None,
    }


def fetch_switch_snapshot(cfg: CiscoConfig) -> dict[str, Any]:
    from app.cisco_config import get_cisco_transport

    if get_cisco_transport() == "relay":
        from app.cisco_relay_client import fetch_switch_snapshot_relay

        return fetch_switch_snapshot_relay(cfg)

    from app.cisco_forti_jump import open_cisco_client

    with open_cisco_client(cfg) as cli:
        version_out = cli.run("show version", 1.5)
        if_status = cli.run("show interfaces status", 1.2)
        ip_brief = cli.run("show ip interface brief", 1.0)
        mac_table = cli.run("show mac address-table", 1.2)
        iface_desc = cli.run("show interfaces description", 1.0)
        hostname = "SW-LAN5"
        for line in version_out.splitlines():
            if line.strip().endswith("#") or " uptime" in line:
                hn = line.split()[0].replace("#", "").strip()
                if hn and not hn.startswith("%"):
                    hostname = hn
                    break
        device = parse_device_info(version_out, hostname=hostname)
        for line in ip_brief.splitlines():
            if "Vlan1" in line:
                parts = line.split()
                if len(parts) >= 2:
                    device["managementIp"] = parts[1]
        interfaces = parse_interfaces_status(if_status)
        from app.cisco_identity import build_lan_clients, enrich_interfaces

        interfaces = enrich_interfaces(interfaces, mac_table, iface_desc)
        lan_clients = build_lan_clients(interfaces, mac_table)
        return {
            "online": True,
            "device": device,
            "interfaces": interfaces,
            "lanClients": lan_clients,
        }


def set_interface_status(cfg: CiscoConfig, port: str, up: bool) -> None:
    from app.cisco_config import get_cisco_transport

    if get_cisco_transport() == "relay":
        from app.cisco_relay_client import set_interface_status_relay

        set_interface_status_relay(cfg, port, up)
        return

    from app.cisco_forti_jump import open_cisco_client

    cmd = "no shutdown" if up else "shutdown"
    with open_cisco_client(cfg) as cli:
        cli.run_config([f"interface {port}", cmd])
        cli.run("write memory", 1.5)


def set_interface_description(cfg: CiscoConfig, port: str, description: str) -> None:
    from app.cisco_config import get_cisco_transport

    if get_cisco_transport() == "relay":
        from app.cisco_relay_client import set_interface_description_relay

        set_interface_description_relay(cfg, port, description)
        return

    from app.cisco_forti_jump import open_cisco_client

    desc = (description or "").strip()[:80]
    lines = [f"interface {port}", f"description {desc}" if desc else "no description"]
    with open_cisco_client(cfg) as cli:
        cli.run_config(lines)
        cli.run("write memory", 1.5)
