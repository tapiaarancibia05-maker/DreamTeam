"""Identifica tipo de dispositivo conectado por puerto Cisco (MAC + Forti monitor)."""
from __future__ import annotations

import re
from typing import Any

FORTINET_OUI_PREFIXES = ("04d5.90", "0009.0f", "906c.ac", "e8ed.d6")

MAC_ROW_RE = re.compile(
    r"^\s*\d+\s+(?P<mac>[0-9a-f]{4}\.[0-9a-f]{4}\.[0-9a-f]{4})\s+DYNAMIC\s+(?P<port>\S+)",
    re.I,
)

IFACE_DESC_RE = re.compile(
    r"^(?P<port>\S+)\s+(?:up|down|admin)\s+(?:up|down|admin)\s+(?P<desc>.*)$",
    re.I,
)


def normalize_mac(mac: str) -> str:
    return re.sub(r"[^0-9a-f]", "", (mac or "").lower())


def parse_mac_address_table(text: str) -> dict[str, list[str]]:
    by_port: dict[str, list[str]] = {}
    for line in text.splitlines():
        m = MAC_ROW_RE.match(line.strip())
        if not m:
            continue
        port = m.group("port")
        mac = m.group("mac").lower()
        by_port.setdefault(port, []).append(mac)
    return by_port


def parse_interface_descriptions(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("Interface") or line.startswith("Vl"):
            continue
        m = IFACE_DESC_RE.match(line)
        if not m:
            continue
        desc = (m.group("desc") or "").strip()
        if desc:
            out[m.group("port")] = desc
    return out


def format_speed_label(raw_speed: str, oper_status: str) -> str:
    if oper_status == "down":
        return "—"
    mapping = {
        "a-1000": "1000 Mbps",
        "a-100": "100 Mbps",
        "a-10": "10 Mbps",
        "1000": "1000 Mbps",
        "100": "100 Mbps",
        "10": "10 Mbps",
    }
    key = (raw_speed or "").strip().lower()
    if key in mapping:
        return mapping[key]
    if key == "auto":
        return "Auto"
    return raw_speed or "—"


def format_status_label(oper_status: str, link_status: str) -> str:
    if oper_status == "up":
        return "Conectado"
    if link_status == "disabled":
        return "Deshabilitado"
    return "Desconectado"


def _is_fortinet_mac(mac: str) -> bool:
    dotted = (mac or "").lower()
    return any(dotted.startswith(prefix) for prefix in FORTINET_OUI_PREFIXES)


def _label_from_forti_device(dev: dict[str, Any]) -> str:
    host = (dev.get("host") or dev.get("hostname") or "").strip()
    os_name = (dev.get("os") or "").strip()
    sw = (dev.get("software_version") or "").strip()
    os_full = " ".join(x for x in [os_name, sw] if x).strip()

    low_os = os_full.lower()
    low_host = host.lower()

    if "switch" in low_host or "c2960" in low_os or "ios" in low_os:
        return "Switch Cisco"
    if "forti" in low_host or "fgt" in low_host:
        return "Firewall FortiGate"
    if "windows" in low_os:
        return f"PC Windows{f' ({host})' if host else ''}"
    if "linux" in low_os or "ubuntu" in low_os:
        return f"PC Linux{f' ({host})' if host else ''}"
    if "android" in low_os:
        return f"Teléfono Android{f' ({host})' if host else ''}"
    if "iphone" in low_os or "ios" in low_os and "c2960" not in low_os:
        return f"Teléfono iOS{f' ({host})' if host else ''}"
    if host:
        return host
    if os_full:
        return os_full
    return "Dispositivo de usuario"


def resolve_connected_device_type(
    port: str,
    oper_status: str,
    config_desc: str,
    macs: list[str],
    forti_by_mac: dict[str, dict[str, Any]],
) -> str:
    if oper_status != "up":
        return "Sin conexión"

    low_cfg = config_desc.lower()
    if "fortigate" in low_cfg or "forti" in low_cfg or port.startswith("Gi0/"):
        if any(_is_fortinet_mac(m) for m in macs) or "fortigate" in low_cfg:
            return "Firewall FortiGate (uplink lan5)"

    for mac in macs:
        dev = forti_by_mac.get(normalize_mac(mac))
        if dev:
            return _label_from_forti_device(dev)

    if any(_is_fortinet_mac(m) for m in macs):
        return "Firewall FortiGate"

    if "pc" in low_cfg or "gestion" in low_cfg:
        return "PC de gestión / laboratorio"

    if macs:
        short = macs[0].replace(".", ":")
        pairs = short.split(":")
        if len(pairs) >= 3:
            pretty = ":".join(pairs[:3])
        else:
            pretty = macs[0]
        return f"Equipo conectado (MAC {pretty})"

    if config_desc:
        return config_desc

    return "Dispositivo desconocido"


_DEVICE_MONITOR_MAX_STALE_SECONDS = 90


def _forti_device_row(row: dict[str, Any]) -> dict[str, Any]:
    from app.fortigate_mappers import scalar_text

    host = scalar_text(row.get("host")) or scalar_text(row.get("hostname"))
    os_name = scalar_text(row.get("os"))
    sw = scalar_text(row.get("software_version"))
    os_version = " ".join(x for x in [os_name, sw] if x).strip()
    last_seen_raw = row.get("last_seen")
    last_seen = int(last_seen_raw) if isinstance(last_seen_raw, (int, float)) else None
    return {
        "host": host,
        "hostname": scalar_text(row.get("hostname")),
        "os": os_name,
        "software_version": sw,
        "osVersion": os_version,
        "ip": scalar_text(row.get("addr")) or scalar_text(row.get("ip")),
        "mac": scalar_text(row.get("mac")),
        "lastSeenSeconds": last_seen,
        "source": "device-monitor",
    }


def fetch_forti_lan5_devices(lan_interface: str = "lan5") -> list[dict[str, Any]]:
    """Dispositivos vistos por Forti en la interfaz LAN del switch."""
    try:
        from app.config import get_fortigate_config
        from app.fortigate_client import fortigate_json
        from app.fortigate_mappers import as_results_list, scalar_text
    except ImportError:
        return []

    cfg = get_fortigate_config()
    if not cfg:
        return []

    ok, _, data, _ = fortigate_json(cfg, "GET", "/api/v2/monitor/user/device/select")
    if not ok or not data:
        return []

    devices: list[dict[str, Any]] = []
    for row in as_results_list(data):
        if scalar_text(row.get("interface")) != lan_interface:
            continue
        mac = scalar_text(row.get("mac"))
        if not mac:
            continue
        devices.append(_forti_device_row(row))
    return devices


def fetch_forti_lan5_devices_by_mac(lan_interface: str = "lan5") -> dict[str, dict[str, Any]]:
    index: dict[str, dict[str, Any]] = {}
    for dev in fetch_forti_lan5_devices(lan_interface):
        mac = dev.get("mac") or ""
        if mac:
            index[normalize_mac(mac)] = dev
    return index


def format_mac_pretty(mac: str) -> str:
    compact = normalize_mac(mac)
    if len(compact) == 12:
        return ":".join(compact[i : i + 2] for i in range(0, 12, 2))
    return mac


def port_max_capacity(port: str, media_type: str) -> str:
    if port.startswith("Gi") or "1000" in (media_type or ""):
        return "1000 Mbps"
    return "100 Mbps"


def _client_status(port_oper_status: str, last_seen_seconds: int | None) -> str:
    if port_oper_status != "up":
        return "Desconectado"
    if isinstance(last_seen_seconds, int) and last_seen_seconds <= _DEVICE_MONITOR_MAX_STALE_SECONDS:
        return "Online"
    if port_oper_status == "up":
        return "Conectado"
    return "Desconocido"


def _client_device_name(forti: dict[str, Any] | None, fallback: str) -> str:
    if forti:
        host = (forti.get("host") or forti.get("hostname") or "").strip()
        if host:
            return host
        return _label_from_forti_device(forti)
    return fallback


def build_lan_clients(
    interfaces: list[dict[str, Any]],
    mac_table_text: str,
    lan_interface: str = "lan5",
) -> list[dict[str, Any]]:
    """Solo dispositivos con enlace físico activo en un puerto del switch."""
    macs_by_port = parse_mac_address_table(mac_table_text)
    iface_by_port = {str(i.get("name") or ""): i for i in interfaces}
    forti_by_mac = fetch_forti_lan5_devices_by_mac(lan_interface)
    clients: list[dict[str, Any]] = []

    connected_ports = [
        str(i.get("name") or "")
        for i in interfaces
        if str(i.get("status") or "down") == "up"
    ]

    for port in sorted(connected_ports, key=_port_sort_key):
        macs = macs_by_port.get(port, [])
        if not macs:
            continue

        iface = iface_by_port.get(port, {})
        oper = "up"
        speed_label = str(iface.get("speedLabel") or "—")
        media = str(iface.get("mediaType") or "")
        max_cap = port_max_capacity(port, media)
        capacity = speed_label if speed_label != "—" else max_cap
        cfg_desc = str(iface.get("configDescription") or "")

        # Un registro por puerto: MAC principal aprendida en ese enlace.
        mac = macs[0]
        forti = forti_by_mac.get(normalize_mac(mac))
        fallback_type = resolve_connected_device_type(
            port, oper, cfg_desc, [mac], forti_by_mac
        )
        last_seen = forti.get("lastSeenSeconds") if forti else None
        clients.append(
            {
                "port": port,
                "device": _client_device_name(forti, fallback_type),
                "mac": format_mac_pretty(mac),
                "capacity": capacity,
                "portMaxCapacity": max_cap,
                "ip": (forti.get("ip") if forti else None) or "—",
                "osVersion": (forti.get("osVersion") if forti else None) or "No disponible",
                "status": _client_status(oper, last_seen),
                "source": (forti.get("source") if forti else "switch-mac"),
            }
        )

    return clients


def _port_sort_key(port: str) -> tuple[int, int, int]:
    m = re.match(r"^(Gi|Fa)(\d+)/(\d+)$", port, re.I)
    if not m:
        return (9, 9, 0)
    fam = 0 if m.group(1).lower() == "gi" else 1
    return (fam, int(m.group(2)), int(m.group(3)))


def enrich_interfaces(
    interfaces: list[dict[str, Any]],
    mac_table_text: str,
    iface_desc_text: str,
    lan_interface: str = "lan5",
) -> list[dict[str, Any]]:
    macs_by_port = parse_mac_address_table(mac_table_text)
    config_desc_by_port = parse_interface_descriptions(iface_desc_text)
    forti_by_mac = fetch_forti_lan5_devices_by_mac(lan_interface)

    enriched: list[dict[str, Any]] = []
    for iface in interfaces:
        port = str(iface.get("name") or "")
        oper = str(iface.get("status") or "down")
        link = str(iface.get("linkStatus") or "")
        raw_speed = str(iface.get("speed") or "")
        cfg_desc = config_desc_by_port.get(port, "")
        macs = macs_by_port.get(port, [])

        device_type = resolve_connected_device_type(port, oper, cfg_desc, macs, forti_by_mac)
        row = dict(iface)
        row["configDescription"] = cfg_desc or None
        row["description"] = device_type
        row["connectedDeviceType"] = device_type
        row["speedLabel"] = format_speed_label(raw_speed, oper)
        row["statusLabel"] = format_status_label(oper, link)
        row["connectedMacs"] = macs
        if macs and forti_by_mac.get(normalize_mac(macs[0]), {}).get("ip"):
            row["connectedIp"] = forti_by_mac[normalize_mac(macs[0])]["ip"]
        enriched.append(row)
    return enriched
