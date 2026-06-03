"""API SOC: compliance y bloqueos FortiGate (sin UI)."""

from __future__ import annotations

import ipaddress
import re
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.auth import require_any_permission
from app.config import get_fortigate_config, load_env
from app.soc.bootstrap import ensure_installed
from app.soc.fortilink_baseline_env import normalize_fortigate_host
from app.soc.service import get_soc_client, soc_response

router = APIRouter(tags=["soc"])
_view = require_any_permission("soc:view", "dashboard:view")
_action = require_any_permission("soc:action", "dashboard:action")
_IPV4_RE = re.compile(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$")


class BlockIpBody(BaseModel):
    ip: str
    comment: str = Field("", max_length=255)


class BlockUrlBody(BaseModel):
    url: str = Field(..., min_length=1, max_length=512)
    url_type: Literal["simple", "wildcard", "regex"] = "simple"
    action: Literal["block", "allow", "exempt"] = "block"


class BlockPortBody(BaseModel):
    port: int = Field(..., ge=1, le=65535)
    protocol: Literal["tcp", "udp", "both"] = "tcp"
    direction: Literal["inbound", "outbound", "both"] = "inbound"
    description: str = Field("", max_length=255)


def _validate_ipv4(ip: str) -> str:
    raw = ip.strip()
    if not _IPV4_RE.match(raw):
        raise HTTPException(status_code=422, detail=f"IPv4 inválida: {ip}")
    try:
        ipaddress.IPv4Address(raw)
    except ipaddress.AddressValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return raw


@router.get("/baseline/compliance")
def soc_compliance(_user: Annotated[dict, Depends(_view)]) -> dict[str, Any]:
    core = ensure_installed()
    load_env()
    cfg = get_fortigate_config()
    client = get_soc_client()
    host = normalize_fortigate_host(cfg.host if cfg else "")
    return core.generate_status_report(client, host)


@router.get("/blocks/ips")
def list_blocked_ips(_user: Annotated[dict, Depends(_view)]) -> dict[str, Any]:
    client = get_soc_client()
    result = client.list_blocked_ips()
    if result.get("success"):
        return result
    if "404" in str(result.get("message", "")):
        return {
            "success": True,
            "ips": [],
            "count": 0,
            "baseline_required": True,
            "message": "SOC_BLOCKLIST no existe; aplique baseline FP0-FP4.",
        }
    raise HTTPException(status_code=400, detail=result)


@router.post("/blocks/ips")
def block_ip(body: BlockIpBody, _user: Annotated[dict, Depends(_action)]) -> dict[str, Any]:
    ip = _validate_ipv4(body.ip)
    client = get_soc_client()
    return soc_response(client.block_ip(ip, comment=body.comment.strip()))


@router.delete("/blocks/ips/{ip}")
def unblock_ip(ip: str, _user: Annotated[dict, Depends(_action)]) -> dict[str, Any]:
    client = get_soc_client()
    return soc_response(client.unblock_ip(_validate_ipv4(ip)))


@router.get("/blocks/urls")
def list_blocked_urls(_user: Annotated[dict, Depends(_view)]) -> dict[str, Any]:
    client = get_soc_client()
    result = client.list_blocked_urls()
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result)
    return result


@router.post("/blocks/urls")
def block_url(body: BlockUrlBody, _user: Annotated[dict, Depends(_action)]) -> dict[str, Any]:
    client = get_soc_client()
    return soc_response(
        client.add_url_to_blocklist(body.url.strip(), url_type=body.url_type, action=body.action)
    )


@router.delete("/blocks/urls")
def unblock_url(url: str, _user: Annotated[dict, Depends(_action)]) -> dict[str, Any]:
    if not url.strip():
        raise HTTPException(status_code=422, detail="Parámetro url requerido")
    client = get_soc_client()
    return soc_response(client.remove_url_from_blocklist(url.strip()))


@router.post("/blocks/ports")
def block_port(body: BlockPortBody, _user: Annotated[dict, Depends(_action)]) -> dict[str, Any]:
    client = get_soc_client()
    return soc_response(
        client.add_port_block(
            body.port,
            protocol=body.protocol,
            direction=body.direction,
            description=body.description.strip(),
        )
    )
