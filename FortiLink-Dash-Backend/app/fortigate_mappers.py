from __future__ import annotations

import re
from datetime import datetime
from typing import Any


def parse_ip_and_mask(ip_field: str | None) -> tuple[str, str]:
    if not ip_field or ip_field == "0.0.0.0":
        return "0.0.0.0", "—"
    trimmed = ip_field.strip()
    if "/" in trimmed:
        ip, _, cidr = trimmed.partition("/")
        return (ip or "—", f"/{cidr}" if cidr else "—")
    parts = trimmed.split()
    if len(parts) >= 2:
        return parts[0], parts[1]
    return (parts[0] if parts else "—", "—")


def _monitor_name(row: dict[str, Any]) -> str:
    return str(row.get("name") or row.get("id") or "").strip()


def _is_link_up(row: dict[str, Any] | None) -> bool | None:
    if not row:
        return None
    link = row.get("link")
    if isinstance(link, bool):
        return link
    if isinstance(link, str):
        return link in ("up", "true")
    return None


def _format_speed(row: dict[str, Any] | None) -> str:
    if not row:
        return "—"
    if "speed" not in row or row.get("speed") is None:
        return "—"
    try:
        n = float(row["speed"])
        if n > 0:
            return f"{int(n)}Mbps"
    except (TypeError, ValueError):
        pass
    return str(row.get("speed"))


def fortigate_host_ip(host: str) -> str:
    """Extrae host/IP de FORTIGATE_HOST (sin puerto ni esquema)."""
    h = host.strip()
    if not h:
        return ""
    if "://" in h:
        h = h.split("://", 1)[1]
    if "@" in h:
        h = h.rsplit("@", 1)[-1]
    if h.startswith("[") and "]" in h:
        return h[1 : h.index("]")]
    if h.count(":") == 1:
        host_part, port = h.rsplit(":", 1)
        if port.isdigit():
            return host_part
    return h


def resolve_protected_interfaces(
    fortigate_host: str,
    cmdb_rows: list[dict[str, Any]],
    extra_names: list[str] | None = None,
) -> dict[str, str]:
    """
    Interfaces que no deben apagarse desde el dashboard (p. ej. WAN con internet/API).
    Devuelve {nombre: motivo}.
    """
    protected: dict[str, str] = {}
    for raw in extra_names or []:
        name = raw.strip()
        if name:
            protected[name] = "Lista protegida (FORTIGATE_PROTECTED_INTERFACES)"

    host_ip = fortigate_host_ip(fortigate_host)
    active_wans: list[tuple[str, str]] = []

    for row in cmdb_rows:
        name = str(row.get("name") or "").strip()
        if not name:
            continue
        ip, _ = parse_ip_and_mask(row.get("ip"))
        role = str(row.get("role") or "").lower()
        admin_up = str(row.get("status") or "up").lower() == "up"

        if host_ip and ip not in ("0.0.0.0", "—") and ip == host_ip:
            protected[name] = (
                "Interfaz de gestion/API del FortiGate (IP coincide con FORTIGATE_HOST)"
            )

        if role == "wan" and admin_up and ip not in ("0.0.0.0", "—"):
            active_wans.append((name, ip))

    if len(active_wans) == 1:
        wan_name, _ = active_wans[0]
        protected.setdefault(
            wan_name,
            "Unica interfaz WAN activa con conectividad a internet",
        )

    return protected


def merge_interfaces(
    cmdb_rows: list[dict[str, Any]],
    monitor_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    mon_map = {_monitor_name(m): m for m in monitor_rows if _monitor_name(m)}
    seen: set[str] = set()
    out: list[dict[str, Any]] = []

    for c in cmdb_rows:
        name = (c.get("name") or "").strip()
        if not name:
            continue
        seen.add(name)
        mon = mon_map.get(name)
        admin_up = str(c.get("status") or "up").lower() == "up"
        # Mostrar estado administrativo para que los cambios UP/DOWN se reflejen
        # inmediatamente tras aplicar la accion desde la app.
        status = "up" if admin_up else "down"
        ip, mask = parse_ip_and_mask(c.get("ip"))
        out.append(
            {
                "name": name,
                "status": status,
                "ip": ip,
                "mask": mask,
                "type": str(c.get("type") or "physical").lower(),
                "speed": _format_speed(mon),
            }
        )

    for m in monitor_rows:
        name = _monitor_name(m)
        if not name or name in seen:
            continue
        link_up = _is_link_up(m)
        out.append(
            {
                "name": name,
                "status": "up" if link_up else "down",
                "ip": "—",
                "mask": "—",
                "type": "physical",
                "speed": _format_speed(m),
            }
        )

    out.sort(key=lambda x: x["name"])
    return out


def map_status_to_device_info(
    status_row: dict[str, Any] | None,
    global_row: dict[str, Any] | None,
    host: str,
    status_data: dict[str, Any] | None = None,
    firmware_data: dict[str, Any] | None = None,
) -> dict[str, str]:
    def clean_text(value: Any) -> str:
        if value is None:
            return ""
        text = str(value).strip()
        if not text:
            return ""
        lowered = text.lower()
        if lowered in {"-", "—", "na", "n/a", "none", "null", "unknown", "?"}:
            return ""
        if "�" in text:
            return ""
        return text

    def pick(*values: Any) -> str:
        for v in values:
            cleaned = clean_text(v)
            if cleaned:
                return cleaned
        return ""

    def infer_model_from_platform_id(platform_id: str) -> str:
        pid = platform_id.strip().upper()
        if not pid:
            return ""
        if pid.startswith("FGT"):
            model = pid[3:] or pid
            return f"FortiGate {model}"
        return pid

    status_row = status_row or {}
    status_data = status_data or {}
    firmware_data = firmware_data or {}
    firmware_results = firmware_data.get("results")
    firmware_current = (
        firmware_results.get("current")
        if isinstance(firmware_results, dict)
        else None
    )

    hostname = "FortiGate"
    hostname_candidate = pick(
        global_row.get("hostname") if global_row else None,
        status_row.get("hostname"),
        status_row.get("host-name"),
    )
    if hostname_candidate:
        hostname = hostname_candidate

    model = pick(
        status_row.get("platform_type"),
        status_row.get("model"),
        status_row.get("platform"),
        status_row.get("platform_fullname"),
    )
    if not model and isinstance(firmware_current, dict):
        platform_id = pick(firmware_current.get("platform-id"))
        model = infer_model_from_platform_id(platform_id)
    if not model:
        serial_hint = pick(status_data.get("serial"))
        model = infer_model_from_platform_id(serial_hint[:6]) if serial_hint.startswith("FGT") else ""
    if not model:
        model = "FortiGate"

    serial = pick(
        status_row.get("serial"),
        status_row.get("serial_number"),
        status_row.get("serial-number"),
        status_data.get("serial"),
    ) or "No disponible"

    version = pick(
        status_row.get("version"),
        status_row.get("firmware_version"),
        firmware_current.get("version") if isinstance(firmware_current, dict) else None,
        status_data.get("version"),
    )
    build = pick(
        status_row.get("build"),
        firmware_current.get("build") if isinstance(firmware_current, dict) else None,
        status_data.get("build"),
    )
    if version and build:
        version_text = f"{version} build {build}"
    elif version:
        version_text = version
    else:
        version_text = "No disponible"

    uptime = pick(
        status_row.get("uptime"),
        status_row.get("uptime_str"),
        status_row.get("uptime-string"),
        status_row.get("up_time"),
    ) or "No disponible por API en este firmware"

    return {
        "hostname": hostname,
        "mgmtIp": host,
        "model": model,
        "serial": serial,
        "version": version_text,
        "uptime": uptime,
    }


def build_config_summary_text(
    hostname: str,
    global_obj: dict[str, Any] | None,
    interfaces: list[dict[str, Any]],
    policies: list[dict[str, Any]],
) -> str:
    skip_global = {"q_path", "q_name", "q_type", "q_origin_key"}
    skip_policy = {"q_path", "q_name", "q_type", "q_origin_key", "uuid", "children"}
    lines: list[str] = [
        "# Vista generada por FortiLink Dash (API REST)",
        f"# Hostname: {hostname}",
        "",
        "config system global",
    ]
    if global_obj:
        for k, v in global_obj.items():
            if k in skip_global or v is None or isinstance(v, (dict, list)):
                continue
            lines.append(f'    set {k} "{v}"')
    lines.extend(["end", "", "config system interface"])
    for iface in interfaces:
        name = iface.get("name")
        if not name:
            continue
        lines.append(f'    edit "{name}"')
        if iface.get("ip"):
            lines.append(f"        set ip {iface['ip']}")
        if iface.get("type"):
            lines.append(f"        set type {iface['type']}")
        if iface.get("status"):
            lines.append(f"        set status {iface['status']}")
        lines.append("    next")
    lines.extend(["end", "", "config firewall policy"])
    for p in policies[:25]:
        pid = p.get("policyid") or p.get("policy_id")
        if isinstance(pid, (int, float)) or (isinstance(pid, str) and re.fullmatch(r"\d+", pid)):
            edit_key = pid
        else:
            edit_key = f'"{p.get("name") or "rule"}"'
        lines.append(f"    edit {edit_key}")
        for k, v in p.items():
            if k in skip_policy or v is None or isinstance(v, (dict, list)):
                continue
            lines.append(f'        set {k} "{v}"')
        lines.append("    next")
    lines.append("end")
    return "\n".join(lines)


def scalar_text(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (int, float)):
        return str(value).strip()
    if isinstance(value, dict):
        for key in ("name", "hostname", "value", "ip", "addr", "mac"):
            nested = value.get(key)
            if isinstance(nested, str) and nested.strip():
                return nested.strip()
    return ""


def format_expire_time(value: Any) -> str:
    if value in (None, ""):
        return ""
    try:
        ts = int(value)
        if ts <= 0:
            return ""
        return datetime.fromtimestamp(ts).strftime("%Y/%m/%d %H:%M:%S")
    except (TypeError, ValueError, OSError):
        return ""


def parse_expire_time(value: Any) -> int:
    try:
        ts = int(value)
        return ts if ts > 0 else 0
    except (TypeError, ValueError):
        return 0


def is_ipv4_non_link_local(ip: str) -> bool:
    parts = ip.split(".")
    if len(parts) != 4:
        return False
    try:
        nums = [int(p) for p in parts]
    except ValueError:
        return False
    if any(n < 0 or n > 255 for n in nums):
        return False
    return not (nums[0] == 169 and nums[1] == 254)


def upsert_client(
    db: dict[str, list[dict[str, Any]]],
    iface: str,
    host: str,
    ip: str,
    mac: str,
    source: str,
    *,
    vci: str = "",
    lease_status: str = "",
    reserved: bool | None = None,
    expires_at: str = "",
    os_version: str = "",
    last_seen_seconds: int | None = None,
) -> None:
    iface = iface.strip()
    if not iface:
        return
    host = host.strip()
    ip = ip.strip()
    mac = mac.strip()
    if not (host or ip or mac):
        return
    client_db = db.setdefault(iface, [])
    ip_norm = ip.lower()
    mac_norm = mac.lower()
    existing = next(
        (
            d
            for d in client_db
            if (str(d.get("ip") or "").lower() == ip_norm and ip_norm)
            or (str(d.get("mac") or "").lower() == mac_norm and mac_norm)
        ),
        None,
    )
    if existing is not None:
        if host and not existing.get("hostname"):
            existing["hostname"] = host
        if ip and not existing.get("ip"):
            existing["ip"] = ip
        if mac and not existing.get("mac"):
            existing["mac"] = mac
        if vci and not existing.get("vci"):
            existing["vci"] = vci
        if lease_status and not existing.get("status"):
            existing["status"] = lease_status.strip().lower()
        if expires_at and not existing.get("expiresAt"):
            existing["expiresAt"] = expires_at
        if reserved is not None:
            existing["reserved"] = bool(reserved)
        if os_version and not existing.get("osVersion"):
            existing["osVersion"] = os_version.strip()
        if last_seen_seconds is not None:
            prev = existing.get("lastSeenSeconds")
            # Keep the freshest monitor sample (lower seconds since last seen).
            if not isinstance(prev, int) or last_seen_seconds < prev:
                existing["lastSeenSeconds"] = last_seen_seconds
        # Prioriza DHCP como fuente principal cuando exista.
        if source.strip() == "dhcp":
            existing["source"] = "dhcp"
        return
    client_db.append(
        {
            "hostname": host,
            "ip": ip,
            "mac": mac,
            "source": source.strip() or "unknown",
            "vci": vci.strip(),
            "status": lease_status.strip().lower(),
            "reserved": bool(reserved) if reserved is not None else False,
            "expiresAt": expires_at.strip(),
            "osVersion": os_version.strip(),
            "lastSeenSeconds": int(last_seen_seconds) if isinstance(last_seen_seconds, int) else None,
        }
    )


def as_results_list(data: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not data:
        return []
    r = data.get("results")
    if isinstance(r, list):
        return [x for x in r if isinstance(x, dict)]
    if isinstance(r, dict):
        return [v for v in r.values() if isinstance(v, dict)]
    return []


def first_result_object(data: dict[str, Any] | None) -> dict[str, Any] | None:
    if not data:
        return None
    r = data.get("results")
    if isinstance(r, list) and r and isinstance(r[0], dict):
        return r[0]
    if isinstance(r, dict):
        return r
    return None


def parse_api_error(data: dict[str, Any] | None) -> str:
    if not data:
        return "Respuesta inválida del FortiGate"
    if isinstance(data.get("message"), str):
        return data["message"]
    st = data.get("status")
    if isinstance(st, str) and st != "success":
        return st
    return "Error desconocido del FortiGate"
