"""API Cisco Catalyst (Telnet) — Data Center / switch lan5."""
from __future__ import annotations

from typing import Annotated, Any, Literal
from urllib.parse import unquote

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.auth import require_any_permission, require_permission
from app.cisco_client import (
    CiscoTelnetError,
    fetch_switch_snapshot,
    set_interface_description,
    set_interface_status,
)
from app.cisco_config import get_cisco_config, get_cisco_transport, get_forti_jump_config

router = APIRouter(tags=["cisco"])
_view = require_any_permission("cisco:view", "dashboard:view")
_action = require_any_permission("cisco:action", "dashboard:action")


class InterfacePutBody(BaseModel):
    status: Literal["up", "down"] | None = None
    description: str | None = Field(default=None, max_length=80)


def _cfg_required():
    cfg = get_cisco_config()
    if not cfg:
        raise HTTPException(
            503,
            "Cisco no configurado. Defina CISCO_LAN5_HOST, CISCO_SSH_USER y "
            "CISCO_SSH_PASSWORD en el backend (.env.local).",
        )
    return cfg


def _normalize_port(name: str) -> str:
    raw = unquote(name).strip()
    if not raw:
        raise HTTPException(422, "Nombre de puerto requerido")
    return raw


@router.get("/health")
def cisco_health(_user: Annotated[dict, Depends(_view)]) -> dict[str, Any]:
    cfg = _cfg_required()
    jump = get_forti_jump_config()
    try:
        snap = fetch_switch_snapshot(cfg)
        return {
            "online": True,
            "host": cfg.host,
            "hostname": snap["device"].get("hostname"),
            "transport": get_cisco_transport(),
            "fortiJump": jump.host if jump else None,
        }
    except CiscoTelnetError as exc:
        return {
            "online": False,
            "host": cfg.host,
            "transport": get_cisco_transport(),
            "fortiJump": jump.host if jump else None,
            "message": str(exc),
        }


@router.get("/device")
def cisco_device(_user: Annotated[dict, Depends(_view)]) -> dict[str, Any]:
    cfg = _cfg_required()
    try:
        snap = fetch_switch_snapshot(cfg)
        return {"online": True, "device": snap["device"]}
    except CiscoTelnetError as exc:
        raise HTTPException(502, str(exc)) from exc


@router.get("/interfaces")
def cisco_interfaces(_user: Annotated[dict, Depends(_view)]) -> dict[str, Any]:
    cfg = _cfg_required()
    try:
        snap = fetch_switch_snapshot(cfg)
    except CiscoTelnetError as exc:
        raise HTTPException(502, str(exc)) from exc
    protected = set(cfg.protected_ports)
    for iface in snap["interfaces"]:
        name = str(iface.get("name") or "")
        iface["protected"] = name in protected
        if iface["protected"]:
            iface["protectedReason"] = "Enlace crítico (uplink Forti / gestión)"
        iface["connectedClients"] = 0
        iface["connectedHostnames"] = []
    return {
        "interfaces": snap["interfaces"],
        "device": snap["device"],
        "lanClients": snap.get("lanClients") or [],
        "online": True,
    }


@router.put("/interfaces/{port_name:path}")
def cisco_put_interface(
    port_name: str,
    body: InterfacePutBody,
    _user: Annotated[dict, Depends(_action)],
) -> dict[str, Any]:
    cfg = _cfg_required()
    port = _normalize_port(port_name)
    if port in cfg.protected_ports and body.status == "down":
        raise HTTPException(403, f"No se puede apagar el puerto protegido {port}")
    try:
        if body.status is not None:
            set_interface_status(cfg, port, body.status == "up")
        if body.description is not None:
            set_interface_description(cfg, port, body.description)
    except CiscoTelnetError as exc:
        raise HTTPException(502, str(exc)) from exc
    return {"ok": True, "port": port, "status": body.status, "description": body.description}
