"""
Telnet al Cisco pasando por el FortiGate (SSH admin → execute telnet).

El backend AWS no enruta a 192.168.50.0/24 directamente; el Forti sí alcanza lan5
y abre la sesión Telnet hacia el switch desde su CLI.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Callable

from app.cisco_config import CiscoConfig, FortiJumpConfig, get_cisco_transport, get_forti_jump_config
from app.cisco_client import CiscoTelnetError


@dataclass
class _FortiShell:
    channel: object
    read: Callable[[float], str]
    write: Callable[[str], None]


def _import_paramiko():
    try:
        import paramiko
    except ImportError as exc:
        raise CiscoTelnetError("Falta paramiko en el backend (pip install paramiko)") from exc
    return paramiko


def _strip_ansi(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", text)


def _read_channel(channel, wait: float = 0.6) -> str:
    time.sleep(wait)
    chunks: list[str] = []
    while channel.recv_ready():
        data = channel.recv(65535)
        if not data:
            break
        chunks.append(data.decode("utf-8", errors="replace"))
        time.sleep(0.05)
    return _strip_ansi("".join(chunks))


def _write_channel(channel, text: str) -> None:
    channel.send(text.encode("ascii", errors="ignore"))


def _handle_more(buf: str, write: Callable[[str], None]) -> str:
    if "--More--" in buf or "-- more --" in buf.lower():
        write(" ")
        time.sleep(0.3)
        return buf
    return buf


def _open_forti_shell(jump: FortiJumpConfig) -> _FortiShell:
    paramiko = _import_paramiko()
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(
            jump.host,
            port=jump.port,
            username=jump.username,
            password=jump.password,
            timeout=jump.timeout,
            look_for_keys=False,
            allow_agent=False,
            banner_timeout=jump.timeout,
        )
    except Exception as exc:
        hint = (
            "Verifique en el Forti: wan1 con ssh en allowaccess, local-in-policy para "
            "FL_AWS_BACKEND_SSH (34.231.132.86) y política FL_AWS_to_Forti_SSH. "
            "Si la API :8443 funciona pero SSH falla, el router/CPE suele interceptar "
            "el puerto 22 (banner dropbear o connection reset): reenvíe SSH del CPE "
            "hacia wan1 del Forti o use puerto alternativo (admin-ssh-port + DNAT)."
        )
        raise CiscoTelnetError(
            f"No se pudo abrir SSH al FortiGate {jump.host}:{jump.port}. {hint}"
        ) from exc

    channel = client.invoke_shell(width=200, height=50)
    time.sleep(0.8)
    _read_channel(channel, 0.5)

    def read(wait: float = 0.6) -> str:
        return _read_channel(channel, wait)

    def write(text: str) -> None:
        _write_channel(channel, text)

    shell = _FortiShell(channel=channel, read=read, write=write)
    shell._client = client  # type: ignore[attr-defined]
    return shell


def _close_forti_shell(shell: _FortiShell) -> None:
    try:
        shell.write("exit\n")
        time.sleep(0.2)
    except Exception:
        pass
    client = getattr(shell, "_client", None)
    if client:
        client.close()


def _login_switch_via_forti(shell: _FortiShell, cfg: CiscoConfig, jump: FortiJumpConfig) -> None:
    shell.write(f"execute telnet {cfg.host} {cfg.port}\n")
    buf = ""
    deadline = time.time() + jump.timeout
    while time.time() < deadline:
        chunk = shell.read(0.8)
        buf += chunk
        _handle_more(buf, shell.write)
        low = buf.lower()
        if "username" in low or "login" in low:
            break
        if "connection refused" in low or "unable to connect" in low or "timed out" in low:
            raise CiscoTelnetError(f"Forti no pudo abrir Telnet a {cfg.host}:{cfg.port}: {buf[-400:]}")
        if "SW-LAN5" in buf or (buf.rstrip().endswith("#") and "execute" not in low[-80:]):
            return
    shell.write(cfg.username + "\n")
    time.sleep(0.4)
    shell.read(0.5)
    shell.write(cfg.password + "\n")
    time.sleep(0.6)
    buf = shell.read(1.0)
    if any(x in buf.lower() for x in ("failed", "denied", "invalid", "login failed")):
        raise CiscoTelnetError("Credenciales Cisco rechazadas (vía Forti Telnet)")


def _run_on_switch(shell: _FortiShell, command: str, wait: float = 1.0) -> str:
    shell.write(command + "\n")
    out = shell.read(wait)
    _handle_more(out, shell.write)
    if "--More--" in out:
        out += shell.read(0.8)
    return out


def _exit_switch_telnet(shell: _FortiShell) -> None:
    shell.write("exit\n")
    time.sleep(0.4)
    shell.read(0.5)


class CiscoFortiJumpClient:
    """Sesión Telnet al switch iniciada desde CLI FortiGate."""

    def __init__(self, cfg: CiscoConfig, jump: FortiJumpConfig | None = None) -> None:
        self.cfg = cfg
        self.jump = jump or get_forti_jump_config()
        if not self.jump:
            raise CiscoTelnetError("Forti jump no configurado (FORTIGATE_USERNAME/PASSWORD para SSH)")
        self._shell: _FortiShell | None = None

    def __enter__(self) -> CiscoFortiJumpClient:
        self._shell = _open_forti_shell(self.jump)
        _login_switch_via_forti(self._shell, self.cfg, self.jump)
        _run_on_switch(self._shell, "terminal length 0", 0.6)
        return self

    def __exit__(self, *_) -> None:
        if self._shell:
            _exit_switch_telnet(self._shell)
            _close_forti_shell(self._shell)
            self._shell = None

    def run(self, command: str, wait: float = 1.0) -> str:
        if not self._shell:
            raise CiscoTelnetError("Sesión no iniciada")
        return _run_on_switch(self._shell, command, wait)

    def run_config(self, lines: list[str]) -> str:
        out = self.run("configure terminal", 0.8)
        for line in lines:
            out += self.run(line, 0.5)
        out += self.run("end", 0.7)
        return out


def open_cisco_client(cfg: CiscoConfig):
    """Factory: directo, relay campus o salto SSH Forti."""
    from app.cisco_client import CiscoTelnetClient

    transport = get_cisco_transport()
    if transport == "relay":
        return CiscoRelayClient(cfg)
    if transport == "forti_ssh":
        return CiscoFortiJumpClient(cfg)
    return CiscoTelnetClient(cfg)


class CiscoRelayClient:
    """Delega en relay HTTP (PC en campus con Telnet al switch)."""

    def __init__(self, cfg: CiscoConfig) -> None:
        self.cfg = cfg

    def __enter__(self) -> CiscoRelayClient:
        return self

    def __exit__(self, *_) -> None:
        return None

    def run(self, command: str, wait: float = 1.0) -> str:
        raise CiscoTelnetError("Relay no soporta run() suelto; use snapshot")

    def run_config(self, lines: list[str]) -> str:
        raise CiscoTelnetError("Relay no soporta run_config; use API PUT")
