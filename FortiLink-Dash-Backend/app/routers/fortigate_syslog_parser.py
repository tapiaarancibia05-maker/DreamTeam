from __future__ import annotations

import re
from datetime import datetime
from typing import Any

_KV_RE = re.compile(r'(\w+)=("([^"]*)"|(\S+))')


def _parse_kv(line: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for match in _KV_RE.finditer(line):
        key = match.group(1)
        value = match.group(3) if match.group(3) is not None else match.group(4)
        out[key] = value
    return out


def _to_int(value: str | None) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _to_bigint(value: str | None) -> int:
    if value is None or value == "":
        return 0
    try:
        return int(value)
    except ValueError:
        return 0


def _extract_domain(fields: dict[str, str]) -> str | None:
    """Nombre de sitio/destino desde campos FortiGate (forward traffic)."""
    for key in ("hostname", "dsthostname", "dstname", "url", "host"):
        raw = fields.get(key)
        if not raw:
            continue
        value = raw.strip()
        if not value or value in ("-", "N/A"):
            continue
        if value.startswith("http://") or value.startswith("https://"):
            value = value.split("://", 1)[-1].split("/")[0]
        elif "/" in value and "." not in value.split("/")[0]:
            value = value.split("/")[0]
        elif "/" in value:
            value = value.split("/")[0]
        if value.startswith("www."):
            value = value[4:]
        return value.lower()
    return None


def _build_event_ts(fields: dict[str, str]) -> datetime | None:
    date_part = fields.get("date")
    time_part = fields.get("time")
    if not date_part or not time_part:
        return None
    try:
        return datetime.strptime(f"{date_part} {time_part}", "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None


def parse_traffic_line(line: str) -> dict[str, Any] | None:
    """Parse a FortiGate traffic log line into a traffic_sessions row dict."""
    if 'type="traffic"' not in line and "type=traffic" not in line:
        return None

    fields = _parse_kv(line)
    event_ts = _build_event_ts(fields)
    if event_ts is None:
        return None

    domain = _extract_domain(fields)

    return {
        "session_id": _to_int(fields.get("sessionid")),
        "event_ts": event_ts,
        "src_ip": fields.get("srcip"),
        "src_name": fields.get("srcname"),
        "src_mac": fields.get("srcmac") or fields.get("mastersrcmac"),
        "dst_ip": fields.get("dstip"),
        "dst_port": _to_int(fields.get("dstport")),
        "src_intf": fields.get("srcintf"),
        "dst_intf": fields.get("dstintf"),
        "service": fields.get("service"),
        "domain": domain,
        "protocol": fields.get("proto"),
        "action": fields.get("action"),
        "user_name": _normalize_username(fields.get("user")),
        "sent_bytes": _to_bigint(fields.get("sentbyte")),
        "rcvd_bytes": _to_bigint(fields.get("rcvdbyte")),
        "sent_pkt": _to_bigint(fields.get("sentpkt")),
        "rcvd_pkt": _to_bigint(fields.get("rcvdpkt")),
        "duration": _to_bigint(fields.get("duration")),
        "policy_id": _to_int(fields.get("policyid")),
        "raw_log": line.strip()[:4000],
    }


def _normalize_username(user: str | None) -> str | None:
    if not user:
        return None
    u = user.strip()
    if u.endswith("@duocuc.cl"):
        return u[: -3]  # cri.tapiaa@duocuc
    return u


def parse_user_auth_line(line: str) -> dict[str, Any] | None:
    """Eventos de autenticación FortiGate (portal cautivo / RADIUS) → fila analytics."""
    if 'type="event"' not in line and "type=event" not in line:
        return None
    if 'subtype="user"' not in line and "subtype=user" not in line:
        return None

    fields = _parse_kv(line)
    user = _normalize_username(fields.get("user"))
    if not user:
        return None

    action = (fields.get("action") or "").lower()
    status = (fields.get("status") or "").lower()
    logdesc = (fields.get("logdesc") or "").lower()

    if any(x in action for x in ("timeout", "fail", "reject", "denied")):
        return None
    if any(x in status for x in ("fail", "reject", "denied")):
        return None
    if "timed_out" in status or "auth-timeout" in action:
        return None

    event_ts = _build_event_ts(fields)
    if event_ts is None:
        return None

    return {
        "session_id": None,
        "event_ts": event_ts,
        "src_ip": fields.get("srcip"),
        "src_name": None,
        "src_mac": None,
        "dst_ip": None,
        "dst_port": None,
        "src_intf": fields.get("srcintf") or "auth",
        "dst_intf": None,
        "service": "AUTH",
        "domain": fields.get("authserver") or "radius",
        "protocol": None,
        "action": fields.get("action") or "auth",
        "user_name": user,
        "sent_bytes": 0,
        "rcvd_bytes": 0,
        "sent_pkt": 0,
        "rcvd_pkt": 0,
        "duration": 0,
        "policy_id": None,
        "raw_log": line.strip()[:4000],
    }


def parse_log_line(line: str) -> dict[str, Any] | None:
    """Intenta traffic y luego eventos de usuario."""
    return parse_traffic_line(line) or parse_user_auth_line(line)
