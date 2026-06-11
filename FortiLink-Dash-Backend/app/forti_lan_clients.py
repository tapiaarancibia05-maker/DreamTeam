"""Clientes LAN FortiGate: solo enlace físico directo a cada interfaz (sin duplicar endpoints del switch)."""
from __future__ import annotations

from typing import Any

from app.cisco_identity import format_mac_pretty, normalize_mac

_DEVICE_MONITOR_MAX_STALE_SECONDS = 90


def _format_status(raw: str, last_seen: int | None) -> str:
    low = (raw or "").strip().lower()
    if isinstance(last_seen, int) and last_seen <= _DEVICE_MONITOR_MAX_STALE_SECONDS:
        return "Online"
    if low in ("leased", "active", "online", "connected"):
        return "Conectado"
    if low in ("down", "offline", "expired"):
        return "Desconectado"
    return raw or "Conectado"


def _fetch_cisco_snapshot() -> dict[str, Any] | None:
    try:
        from app.cisco_client import fetch_switch_snapshot
        from app.cisco_config import get_cisco_config

        cfg = get_cisco_config()
        if not cfg:
            return None
        return fetch_switch_snapshot(cfg)
    except Exception:
        return None


def _cisco_downstream_macs(snap: dict[str, Any]) -> set[str]:
    """MACs en puertos Fa del switch (detrás del Cisco, no cableados al Forti)."""
    macs: set[str] = set()
    for c in snap.get("lanClients") or []:
        port = str(c.get("port") or "")
        if port.lower().startswith("fa"):
            key = normalize_mac(str(c.get("mac") or ""))
            if key:
                macs.add(key)
    return macs


def _is_switch_device(detail: dict[str, Any]) -> bool:
    os_v = str(detail.get("osVersion") or "").lower()
    host = str(detail.get("hostname") or "").lower()
    return "c2960" in os_v or "switch" in host or "sw-lan5" in host


def _lan5_forti_direct_client(
    snap: dict[str, Any],
    details_by_interface: dict[str, list[dict[str, Any]]],
    iface_speed: str,
) -> dict[str, Any] | None:
    """
    En lan5 el único equipo cableado al Forti es el switch Cisco (uplink Gi0/1).
    Los PCs en Fa0/x se listan solo en el panel Cisco.
    """
    gi_up = any(
        str(i.get("name") or "") == "Gi0/1" and str(i.get("status") or "") == "up"
        for i in snap.get("interfaces") or []
    )
    if not gi_up:
        return None

    cisco_device = snap.get("device") or {}
    hostname = str(cisco_device.get("hostname") or "SW-LAN5")
    mgmt_ip = str(cisco_device.get("managementIp") or "—")
    ios = str(cisco_device.get("iosVersion") or "").strip()
    os_label = f"IOS {ios}" if ios else "No disponible"

    switch_mac = "—"
    status = "Conectado"
    for d in details_by_interface.get("lan5", []):
        if not _is_switch_device(d):
            continue
        mac = str(d.get("mac") or "").strip()
        if mac:
            switch_mac = format_mac_pretty(mac)
        if d.get("ip"):
            mgmt_ip = str(d.get("ip"))
        last_seen = d.get("lastSeenSeconds")
        status = _format_status(str(d.get("status") or ""), last_seen if isinstance(last_seen, int) else None)
        break

    capacity = iface_speed.strip() if iface_speed else "1000 Mbps"
    if capacity and "mbps" not in capacity.lower():
        capacity = f"{capacity} Mbps"

    return {
        "port": "lan5",
        "iface": "lan5",
        "device": f"Switch Cisco Catalyst ({hostname})",
        "mac": switch_mac,
        "capacity": capacity,
        "ip": mgmt_ip,
        "osVersion": os_label,
        "status": status,
    }


def _clients_from_forti_monitor(
    iface_name: str,
    details: list[dict[str, Any]],
    iface_speed: str,
    excluded_macs: set[str] | None = None,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen_macs: set[str] = set()
    skip = excluded_macs or set()

    for d in details:
        source = str(d.get("source") or "")
        if source != "device-monitor":
            continue
        last_seen = d.get("lastSeenSeconds")
        if isinstance(last_seen, int) and last_seen > _DEVICE_MONITOR_MAX_STALE_SECONDS:
            continue
        mac = str(d.get("mac") or "").strip()
        mac_key = normalize_mac(mac)
        if mac_key and mac_key in skip:
            continue
        if mac_key and mac_key in seen_macs:
            continue
        if mac_key:
            seen_macs.add(mac_key)
        host = str(d.get("hostname") or "").strip()
        ip = str(d.get("ip") or "").strip()
        rows.append(
            {
                "port": iface_name,
                "iface": iface_name,
                "device": host or ip or "Dispositivo",
                "mac": format_mac_pretty(mac) if mac else "—",
                "capacity": iface_speed or "—",
                "ip": ip or "—",
                "osVersion": str(d.get("osVersion") or "").strip() or "No disponible",
                "status": _format_status(str(d.get("status") or ""), last_seen if isinstance(last_seen, int) else None),
            }
        )
    return rows


def build_forti_direct_lan_clients(
    interfaces: list[dict[str, Any]],
    details_by_interface: dict[str, list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    """
    Sin duplicar endpoints del switch:
    - lan5 + Cisco: solo el switch cableado (NOTDELL y similares van al panel Cisco).
    - Otras LAN up: device-monitor directo, excluyendo MACs ya vistas en puertos Fa del switch.
    """
    clients: list[dict[str, Any]] = []
    cisco_snap = _fetch_cisco_snapshot()
    downstream_macs = _cisco_downstream_macs(cisco_snap) if cisco_snap else set()

    lan5_iface = next((i for i in interfaces if str(i.get("name") or "") == "lan5"), None)
    if cisco_snap and lan5_iface and lan5_iface.get("status") == "up":
        row = _lan5_forti_direct_client(
            cisco_snap,
            details_by_interface,
            str(lan5_iface.get("speed") or ""),
        )
        if row:
            clients.append(row)

    for iface in interfaces:
        name = str(iface.get("name") or "")
        if iface.get("status") != "up":
            continue
        if not name.lower().startswith("lan"):
            continue
        if name == "lan5" and cisco_snap:
            continue
        speed = str(iface.get("speed") or "")
        details = details_by_interface.get(name, [])
        clients.extend(_clients_from_forti_monitor(name, details, speed, downstream_macs))

    return clients
