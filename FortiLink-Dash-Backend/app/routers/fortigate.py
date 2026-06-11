from __future__ import annotations

import secrets
import time
from typing import Annotated, Any, Literal
from urllib.parse import quote as urlquote
from urllib.parse import unquote

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.auth import require_permission
from app.config import get_fortigate_config, get_protected_interface_names
from app.fortigate_client import fortigate_json
from app.fortigate_mappers import (
    as_results_list,
    build_config_summary_text,
    first_result_object,
    format_expire_time,
    is_ipv4_non_link_local,
    map_status_to_device_info,
    merge_interfaces,
    parse_api_error,
    resolve_protected_interfaces,
    parse_expire_time,
    scalar_text,
    upsert_client,
)

router = APIRouter(tags=["fortigate"])
_view = require_permission("dashboard:view")
_action = require_permission("dashboard:action")
_config = require_permission("fortigate:config")
_admin_actions = require_permission("fortigate:admin_actions")
_CONFIG_SESSION_TTL_SECONDS = 30
_DEVICE_MONITOR_MAX_STALE_SECONDS = 90
_CONFIG_SESSIONS: dict[str, float] = {}
_NO_STORE_HEADERS = {
    "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
    "Pragma": "no-cache",
    "Expires": "0",
}


def _cleanup_config_sessions(now: float) -> None:
    expired = [token for token, exp in _CONFIG_SESSIONS.items() if exp <= now]
    for token in expired:
        _CONFIG_SESSIONS.pop(token, None)


def _issue_config_session() -> tuple[str, int]:
    now = time.time()
    _cleanup_config_sessions(now)
    token = secrets.token_urlsafe(24)
    exp = now + _CONFIG_SESSION_TTL_SECONDS
    _CONFIG_SESSIONS[token] = exp
    return token, int(exp)


def _require_valid_config_session(token: str) -> None:
    now = time.time()
    _cleanup_config_sessions(now)
    exp = _CONFIG_SESSIONS.get(token)
    if exp is None:
        raise HTTPException(403, "Sesion de configuracion invalida o inexistente")
    if exp <= now:
        _CONFIG_SESSIONS.pop(token, None)
        raise HTTPException(410, "Sesion de configuracion expirada")


def _dhcp_identity(row: dict[str, Any]) -> str:
    """Un equipo = una fila: prioriza MAC (misma MAC en varias VLANs = leases viejas)."""
    mac = str(row.get("mac") or "").strip().lower()
    if mac:
        return f"m:{mac}"
    host_key = str(row.get("hostname") or "").strip().lower()
    if host_key:
        return f"h:{host_key}"
    ip = str(row.get("ip") or "").strip().lower()
    return f"i:{ip}"


def _register_dhcp_candidate(
    bucket: dict[str, dict[str, Any]],
    iface: str,
    row: dict[str, Any],
) -> None:
    identity = _dhcp_identity(row)
    current = dict(row)
    current["interface"] = iface
    prev = bucket.get(identity)
    if prev is None:
        bucket[identity] = current
        return
    if int(current.get("expireTs") or 0) >= int(prev.get("expireTs") or 0):
        bucket[identity] = current


def _default_iface(name: str, type_name: str = "physical") -> dict[str, Any]:
    return {
        "name": name,
        "status": "down",
        "ip": "0.0.0.0",
        "mask": "0.0.0.0",
        "type": type_name,
        "speed": "—",
        "connectedClients": 0,
        "connectedHostnames": [],
        "connectedClientDetails": [],
    }


@router.get("/health")
def health() -> dict[str, Any]:
    cfg = get_fortigate_config()
    if not cfg:
        return {"configured": False, "reachable": False}
    candidates = [
        "/api/v2/monitor/system/status",
        "/api/v2/monitor/dashboard/system",
        "/api/v2/monitor/system/health",
    ]
    ok = False
    status = 0
    selected = candidates[-1]
    for endpoint in candidates:
        ok, status, _, _ = fortigate_json(cfg, "GET", endpoint)
        selected = endpoint
        # 200-299: endpoint usable
        if ok:
            break
        # Si FortiGate devuelve rate-limit, no seguir golpeando otros endpoints.
        if status == 429:
            break
        # Algunos endpoints no existen/no autorizan en ciertos firmwares.
        # Se sigue probando el siguiente candidato antes de declarar "offline".
    auth_mode = "apiKey" if cfg.api_key else "basic"
    rate_limited = status == 429
    return {
        "configured": True,
        "reachable": ok,
        "httpStatus": status,
        "rateLimited": rate_limited,
        "message": (
            "FortiGate bloqueó la IP del backend por demasiadas peticiones API (HTTP 429). "
            "Espere el lockout, reinicie httpsd o verifique que FORTIGATE_API_KEY coincida con el usuario Dream."
            if rate_limited
            else None
        ),
        "authMode": auth_mode,
        "tokenInQuery": bool(cfg.token_in_query),
        "endpointUsed": selected,
    }


@router.get("/status")
def status(_user: Annotated[dict[str, Any], Depends(_view)]) -> dict[str, Any]:
    cfg = get_fortigate_config()
    if not cfg:
        raise HTTPException(503, "FortiGate no configurado")
    ok_s, _, status_data, _ = fortigate_json(cfg, "GET", "/api/v2/monitor/system/status")
    ok_g, _, global_data, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/system/global")
    ok_f, _, firmware_data, _ = fortigate_json(cfg, "GET", "/api/v2/monitor/system/firmware")
    if not ok_s or not status_data:
        raise HTTPException(502, parse_api_error(status_data) or "Error monitor/status")
    status_row = first_result_object(status_data)
    global_row = first_result_object(global_data) if ok_g else None
    device = map_status_to_device_info(
        status_row,
        global_row,
        cfg.host,
        status_data=status_data,
        firmware_data=firmware_data if ok_f else None,
    )
    return {"device": device}


@router.get("/interfaces")
def list_interfaces(_user: Annotated[dict[str, Any], Depends(_view)]) -> dict[str, Any]:
    cfg = get_fortigate_config()
    if not cfg:
        raise HTTPException(503, "FortiGate no configurado")
    ok_c, _, cmdb_data, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/system/interface")
    ok_m, _, mon_data, _ = fortigate_json(cfg, "GET", "/api/v2/monitor/system/interface")
    ok_d, _, dhcp_data, _ = fortigate_json(cfg, "GET", "/api/v2/monitor/system/dhcp")
    ok_u, _, users_data, _ = fortigate_json(cfg, "GET", "/api/v2/monitor/user/device/select")
    if not ok_c or not cmdb_data:
        raise HTTPException(502, parse_api_error(cmdb_data) or "CMDB interfaces")
    cmdb_rows = as_results_list(cmdb_data)
    mon_rows = as_results_list(mon_data) if ok_m and mon_data else []
    interfaces = merge_interfaces(cmdb_rows, mon_rows)
    protected_map = resolve_protected_interfaces(
        cfg.host,
        cmdb_rows,
        get_protected_interface_names(),
    )

    lease_rows = as_results_list(dhcp_data) if ok_d and dhcp_data else []
    user_rows = as_results_list(users_data) if ok_u and users_data else []
    details_by_interface: dict[str, list[dict[str, Any]]] = {}

    dhcp_index_by_iface: dict[str, list[dict[str, Any]]] = {}
    for lease in lease_rows:
        iface = scalar_text(lease.get("interface"))
        if not iface:
            continue
        lease_status = str(lease.get("status") or "").lower()
        if lease_status and lease_status not in ("leased", "reserve", "reserved", "active"):
            continue
        host = scalar_text(lease.get("hostname")) or scalar_text(lease.get("ip")) or scalar_text(lease.get("mac"))
        ip = scalar_text(lease.get("ip"))
        mac = scalar_text(lease.get("mac"))
        vci = scalar_text(lease.get("vci"))
        reserved = lease.get("reserved")
        expire_ts = parse_expire_time(lease.get("expire_time"))
        expires_at = format_expire_time(expire_ts)
        dhcp_index_by_iface.setdefault(iface, []).append(
            {
                "hostname": host,
                "ip": ip,
                "mac": mac,
                "vci": vci,
                "status": lease_status,
                "reserved": bool(reserved) if isinstance(reserved, bool) else False,
                "expiresAt": expires_at,
                "expireTs": expire_ts,
            }
        )

    # Fuente primaria para "conectados ahora": device-monitor.
    online_from_monitor = 0
    for user in user_rows:
        iface = scalar_text(user.get("interface"))
        host = scalar_text(user.get("host")) or scalar_text(user.get("hostname"))
        ip = scalar_text(user.get("addr")) or scalar_text(user.get("ip"))
        mac = scalar_text(user.get("mac"))
        last_seen_raw = user.get("last_seen")
        last_seen_seconds = int(last_seen_raw) if isinstance(last_seen_raw, (int, float)) else None
        os_name = scalar_text(user.get("os"))
        sw_ver = scalar_text(user.get("software_version"))
        os_version = " ".join(x for x in [os_name, sw_ver] if x).strip()
        if not iface:
            continue
        if ip and not is_ipv4_non_link_local(ip):
            continue
        if isinstance(last_seen_seconds, int) and last_seen_seconds > _DEVICE_MONITOR_MAX_STALE_SECONDS:
            # Ignore stale monitor records to avoid pinning a client to an old interface.
            continue
        upsert_client(
            details_by_interface,
            iface,
            host,
            ip,
            mac,
            "device-monitor",
            os_version=os_version,
            last_seen_seconds=last_seen_seconds,
        )
        online_from_monitor += 1

    # Una sola lease DHCP por MAC/host (la de mayor expireTs) en toda la red.
    best_dhcp_global: dict[str, dict[str, Any]] = {}
    for iface, rows in dhcp_index_by_iface.items():
        for row in rows:
            _register_dhcp_candidate(best_dhcp_global, iface, row)

    # Si no hay monitor online utilizable, cae a DHCP (leases).
    if online_from_monitor == 0:
        for row in best_dhcp_global.values():
            upsert_client(
                details_by_interface,
                str(row.get("interface") or ""),
                str(row.get("hostname") or ""),
                str(row.get("ip") or ""),
                str(row.get("mac") or ""),
                "dhcp",
                vci=str(row.get("vci") or ""),
                lease_status=str(row.get("status") or ""),
                reserved=bool(row.get("reserved", False)),
                expires_at=str(row.get("expiresAt") or ""),
            )
    else:
        # Enriquecer los clientes online con metadata DHCP (VCI, expiracion, lease status).
        for iface, details in details_by_interface.items():
            candidates = dhcp_index_by_iface.get(iface, [])
            for detail in details:
                ip_norm = str(detail.get("ip") or "").lower()
                mac_norm = str(detail.get("mac") or "").lower()
                match = next(
                    (
                        d
                        for d in candidates
                        if (ip_norm and str(d.get("ip") or "").lower() == ip_norm)
                        or (mac_norm and str(d.get("mac") or "").lower() == mac_norm)
                    ),
                    None,
                )
                if not match:
                    continue
                if not detail.get("hostname"):
                    detail["hostname"] = match.get("hostname", "")
                if not detail.get("vci"):
                    detail["vci"] = match.get("vci", "")
                if not detail.get("expiresAt"):
                    detail["expiresAt"] = match.get("expiresAt", "")
                if not detail.get("status"):
                    detail["status"] = match.get("status", "")
                detail["reserved"] = bool(match.get("reserved", False))
                detail["source"] = "dhcp" if match.get("vci") else detail.get("source", "device-monitor")

        # Leases DHCP que no estén en device-monitor (ya deduplicadas por MAC en best_dhcp_global).
        all_existing = [d for rows in details_by_interface.values() for d in rows]
        for row in best_dhcp_global.values():
            iface = str(row.get("interface") or "").strip()
            if not iface:
                continue
            ip_norm = str(row.get("ip") or "").strip().lower()
            mac_norm = str(row.get("mac") or "").strip().lower()
            host_norm = str(row.get("hostname") or "").strip().lower()
            already_present = any(
                (ip_norm and str(d.get("ip") or "").strip().lower() == ip_norm)
                or (mac_norm and str(d.get("mac") or "").strip().lower() == mac_norm)
                or (host_norm and str(d.get("hostname") or "").strip().lower() == host_norm)
                for d in all_existing
            )
            if already_present:
                continue
            upsert_client(
                details_by_interface,
                iface,
                str(row.get("hostname") or ""),
                str(row.get("ip") or ""),
                str(row.get("mac") or ""),
                "dhcp",
                vci=str(row.get("vci") or ""),
                lease_status=str(row.get("status") or ""),
                reserved=bool(row.get("reserved", False)),
                expires_at=str(row.get("expiresAt") or ""),
            )

    for iface in interfaces:
        name = iface.get("name")
        if not isinstance(name, str):
            continue
        reason = protected_map.get(name)
        iface["protected"] = bool(reason)
        if reason:
            iface["protectedReason"] = reason
        details = details_by_interface.get(name, [])
        labels: list[str] = []
        for d in details:
            label = (
                str(d.get("hostname") or "").strip()
                or str(d.get("ip") or "").strip()
                or str(d.get("mac") or "").strip()
            )
            if label and label not in labels:
                labels.append(label)
        iface["connectedClients"] = len(details)
        iface["connectedHostnames"] = labels
        iface["connectedClientDetails"] = details

    allowed_types = {"physical", "hard-switch", "switch"}
    visible = [i for i in interfaces if str(i.get("type") or "").lower() in allowed_types]

    from app.forti_lan_clients import build_forti_direct_lan_clients

    direct_lan_clients = build_forti_direct_lan_clients(visible, details_by_interface)
    return {"interfaces": visible, "directLanClients": direct_lan_clients}


class InterfacePutBody(BaseModel):
    status: Literal["up", "down"]


def _assert_interface_may_change_status(cfg, name: str, status: str) -> None:
    if status != "down":
        return
    ok_c, _, cmdb_data, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/system/interface")
    if not ok_c or not cmdb_data:
        raise HTTPException(502, parse_api_error(cmdb_data) or "CMDB interfaces")
    cmdb_rows = as_results_list(cmdb_data)
    protected_map = resolve_protected_interfaces(
        cfg.host,
        cmdb_rows,
        get_protected_interface_names(),
    )
    reason = protected_map.get(name)
    if reason:
        raise HTTPException(
            403,
            f"No se puede apagar la interfaz '{name}': {reason}",
        )


@router.put("/interfaces/{name:path}")
def put_interface(
    name: str,
    body: InterfacePutBody,
    _user: Annotated[dict[str, Any], Depends(_action)],
) -> dict[str, Any]:
    cfg = get_fortigate_config()
    if not cfg:
        raise HTTPException(503, "FortiGate no configurado")
    decoded = unquote(name)
    target_name = decoded
    _assert_interface_may_change_status(cfg, target_name, body.status)
    path = f"/api/v2/cmdb/system/interface/{urlquote(target_name, safe='')}"
    ok, _, data, raw = fortigate_json(cfg, "PUT", path, {"status": body.status})
    if not ok:
        raise HTTPException(502, parse_api_error(data) or raw[:500] or "HTTP error")
    return {"ok": True, "name": decoded, "target": target_name, "status": body.status}


@router.post("/config/session")
def create_config_session(
    _user: Annotated[dict[str, Any], Depends(_config)],
) -> JSONResponse:
    token, expires_at = _issue_config_session()
    payload = {
        "sessionToken": token,
        "expiresIn": _CONFIG_SESSION_TTL_SECONDS,
        "expiresAt": expires_at,
    }
    return JSONResponse(content=payload, headers=_NO_STORE_HEADERS)


@router.get("/config")
def get_config(
    session: str = Query(..., min_length=12),
    _user: Annotated[dict[str, Any], Depends(_config)] = ...,
) -> JSONResponse:
    _require_valid_config_session(session)
    cfg = get_fortigate_config()
    if not cfg:
        raise HTTPException(503, "FortiGate no configurado")
    ok_g, _, global_res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/system/global")
    ok_i, _, iface_res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/system/interface")
    ok_p, _, policy_res, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/firewall/policy")
    if not ok_g or not global_res:
        raise HTTPException(502, parse_api_error(global_res) or "global")
    global_row = first_result_object(global_res)
    hostname = str(global_row.get("hostname") or cfg.host) if global_row else cfg.host
    interfaces = as_results_list(iface_res) if ok_i and iface_res else []
    policies = as_results_list(policy_res) if ok_p and policy_res else []
    text = build_config_summary_text(hostname, global_row, interfaces, policies)
    return JSONResponse(content={"text": text, "truncatedPolicies": len(policies) > 25}, headers=_NO_STORE_HEADERS)


@router.post("/actions/reboot")
def action_reboot(_user: Annotated[dict[str, Any], Depends(_admin_actions)]) -> dict[str, Any]:
    cfg = get_fortigate_config()
    if not cfg:
        raise HTTPException(503, "FortiGate no configurado")
    ok, _, data, raw = fortigate_json(cfg, "POST", "/api/v2/monitor/system/os/reboot", {})
    if not ok:
        raise HTTPException(502, parse_api_error(data) or raw[:500] or "HTTP error")
    return {"ok": True}


@router.post("/actions/save-config")
def action_save_config(
    _user: Annotated[dict[str, Any], Depends(_admin_actions)],
) -> dict[str, Any]:
    cfg = get_fortigate_config()
    if not cfg:
        raise HTTPException(503, "FortiGate no configurado")
    attempts = [
        {"commands": ["execute cfg save"]},
        {"command": "execute cfg save"},
        {"cmd": "execute cfg save"},
    ]
    last_raw = ""
    last_status = 0
    for body in attempts:
        ok, status, _, raw = fortigate_json(cfg, "POST", "/api/v2/monitor/system/config/execute", body)
        last_raw = raw
        last_status = status
        if ok:
            return {"ok": True, "method": "/api/v2/monitor/system/config/execute"}
    raise HTTPException(
        status_code=502,
        detail={
            "error": "No se pudo ejecutar guardado por API en este firmware. Use la GUI o CLI: execute cfg save.",
            "detail": last_raw[:500],
            "httpStatus": last_status,
        },
    )


@router.post("/actions/shutdown")
def action_shutdown(
    _user: Annotated[dict[str, Any], Depends(_admin_actions)],
) -> dict[str, Any]:
    cfg = get_fortigate_config()
    if not cfg:
        raise HTTPException(503, "FortiGate no configurado")
    ok, http_st, data, raw = fortigate_json(cfg, "POST", "/api/v2/monitor/system/os/shutdown", {})
    if not ok:
        msg = parse_api_error(data) or "Apagado por API no disponible en este modelo."
        raise HTTPException(
            status_code=502,
            detail={"error": msg, "httpStatus": http_st},
        )
    return {"ok": True}


@router.get("/actions/diagnostics")
def action_diagnostics(
    _user: Annotated[dict[str, Any], Depends(_admin_actions)],
) -> dict[str, Any]:
    cfg = get_fortigate_config()
    if not cfg:
        raise HTTPException(503, "FortiGate no configurado")
    ok, _, data, _ = fortigate_json(cfg, "GET", "/api/v2/monitor/system/resource/usage")
    if ok and data:
        res = data.get("results")
        row = None
        if isinstance(res, list) and res:
            row = res[0]
        elif isinstance(res, dict):
            row = res
        return {"source": "resource/usage", "summary": row or {}}
    ok2, _, fb, _ = fortigate_json(cfg, "GET", "/api/v2/monitor/system/status")
    if not ok2 or not fb:
        raise HTTPException(502, parse_api_error(fb) or "diagnostics")
    res = fb.get("results")
    row = None
    if isinstance(res, list) and res:
        row = res[0]
    elif isinstance(res, dict):
        row = res
    return {"source": "system/status", "summary": row or {}}
