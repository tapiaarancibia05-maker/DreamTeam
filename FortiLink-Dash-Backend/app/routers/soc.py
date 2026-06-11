"""API SOC: compliance y bloqueos FortiGate (sin UI)."""

from __future__ import annotations

import ipaddress
import re
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.auth import require_any_permission
from app.config import get_fortigate_config, load_env
from app.security_alerts_store import get_alert, list_alerts, summary_counts, update_alert_status
from app.soc.alert_evaluator import run_all_evaluators
from app.soc.block_registry import apply_block, apply_release, audit_list, normalize_mac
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
    reason: str = Field("manual", max_length=64)
    source: str = Field("soc_panel", max_length=64)


class BlockUrlBody(BaseModel):
    url: str = Field(..., min_length=1, max_length=512)
    url_type: Literal["simple", "wildcard", "regex"] = "simple"
    action: Literal["block", "allow", "exempt"] = "block"
    reason: str = Field("manual", max_length=64)
    source: str = Field("soc_panel", max_length=64)


class BlockMacBody(BaseModel):
    mac: str
    comment: str = Field("", max_length=255)
    reason: str = Field("manual", max_length=64)
    source: str = Field("soc_panel", max_length=64)


class EnforceBlockBody(BaseModel):
    block_type: Literal["ip", "mac", "url", "user"]
    target: str = Field(..., min_length=1, max_length=512)
    comment: str = Field("", max_length=512)
    reason: str = Field("manual", max_length=64)
    source: str = Field("soc_panel", max_length=64)
    also_block_ip: bool = True


class BlockPortBody(BaseModel):
    port: int = Field(..., ge=1, le=65535)
    protocol: Literal["tcp", "udp", "both"] = "tcp"
    direction: Literal["inbound", "outbound", "both"] = "inbound"
    description: str = Field("", max_length=255)


class AlertPatchBody(BaseModel):
    status: Literal["acked", "resolved"]
    note: str = Field("", max_length=512)


def _validate_ipv4(ip: str) -> str:
    raw = ip.strip()
    if not _IPV4_RE.match(raw):
        raise HTTPException(status_code=422, detail=f"IPv4 inválida: {ip}")
    try:
        ipaddress.IPv4Address(raw)
    except ipaddress.AddressValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return raw


def _actor(user: dict[str, Any]) -> str:
    return str(user.get("username") or "")


@router.get("/baseline/compliance")
def soc_compliance(_user: Annotated[dict, Depends(_view)]) -> dict[str, Any]:
    core = ensure_installed()
    load_env()
    cfg = get_fortigate_config()
    client = get_soc_client()
    host = normalize_fortigate_host(cfg.host if cfg else "")
    return core.generate_status_report(client, host)


@router.get("/blocks/audit")
def blocks_audit(
    status: Literal["active", "released"] | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    _user: Annotated[dict, Depends(_view)] = ...,
) -> dict[str, Any]:
    return audit_list(status=status, limit=limit)


def _blocklist_missing_response(kind: str) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "success": True,
        kind: [],
        "count": 0,
        "baseline_required": True,
        "message": "SOC_BLOCKLIST no existe; aplique baseline FP0-FP4.",
    }
    if kind in ("macs", "ips"):
        payload["items"] = []
    return payload


def _merge_blocklist_audit_comments(
    result: dict[str, Any],
    *,
    block_type: str,
    target_key: str,
) -> dict[str, Any]:
    """Prioriza comentario del panel (BD) sobre el texto en FortiGate."""
    items = result.get("items") or []
    if not items:
        return result
    try:
        audit = audit_list(status="active", limit=500)
        rows = audit.get("items") or []
        by_target = {
            row["target"]: (row.get("comment") or "").strip()
            for row in rows
            if row.get("blockType") == block_type and row.get("target")
        }
        for item in items:
            target = item.get(target_key, "")
            panel_comment = by_target.get(target, "")
            if panel_comment:
                item["comment"] = panel_comment
    except HTTPException:
        pass
    return result


@router.get("/blocks/ips")
def list_blocked_ips(_user: Annotated[dict, Depends(_view)]) -> dict[str, Any]:
    client = get_soc_client()
    result = client.list_blocked_ips()
    if result.get("success"):
        return _merge_blocklist_audit_comments(result, block_type="ip", target_key="ip")
    if "404" in str(result.get("message", "")):
        return _blocklist_missing_response("ips")
    raise HTTPException(status_code=400, detail=result)


@router.get("/blocks/macs")
def list_blocked_macs(_user: Annotated[dict, Depends(_view)]) -> dict[str, Any]:
    client = get_soc_client()
    result = client.list_blocked_macs()
    if result.get("success"):
        return _merge_blocklist_audit_comments(result, block_type="mac", target_key="mac")
    if "404" in str(result.get("message", "")):
        return _blocklist_missing_response("macs")
    raise HTTPException(status_code=400, detail=result)


@router.post("/blocks/ips")
def block_ip(
    body: BlockIpBody,
    user: Annotated[dict, Depends(_action)],
) -> dict[str, Any]:
    ip = _validate_ipv4(body.ip)
    return apply_block(
        block_type="ip",
        target=ip,
        comment=body.comment.strip(),
        reason=body.reason.strip() or "manual",
        source=body.source.strip() or "soc_panel",
        blocked_by=_actor(user),
    )


@router.delete("/blocks/ips/{ip}")
def unblock_ip(
    ip: str,
    user: Annotated[dict, Depends(_action)],
) -> dict[str, Any]:
    return apply_release(block_type="ip", target=_validate_ipv4(ip))


@router.post("/blocks/mac")
def block_mac(
    body: BlockMacBody,
    user: Annotated[dict, Depends(_action)],
) -> dict[str, Any]:
    mac = normalize_mac(body.mac)
    return apply_block(
        block_type="mac",
        target=mac,
        comment=body.comment.strip(),
        reason=body.reason.strip() or "manual",
        source=body.source.strip() or "soc_panel",
        blocked_by=_actor(user),
    )


@router.delete("/blocks/mac/{mac}")
def unblock_mac(
    mac: str,
    user: Annotated[dict, Depends(_action)],
) -> dict[str, Any]:
    return apply_release(block_type="mac", target=normalize_mac(mac))


@router.post("/blocks/enforce")
def enforce_block(
    body: EnforceBlockBody,
    user: Annotated[dict, Depends(_action)],
) -> dict[str, Any]:
    """Bloqueo unificado (panel SOC, analytics, automatización)."""
    target = body.target.strip()
    if body.block_type == "ip":
        target = _validate_ipv4(target)
    elif body.block_type == "mac":
        target = normalize_mac(target)
    return apply_block(
        block_type=body.block_type,
        target=target,
        comment=body.comment.strip(),
        reason=body.reason.strip() or "manual",
        source=body.source.strip() or "soc_panel",
        blocked_by=_actor(user),
        also_block_ip=body.also_block_ip,
    )


@router.get("/blocks/urls")
def list_blocked_urls(_user: Annotated[dict, Depends(_view)]) -> dict[str, Any]:
    client = get_soc_client()
    result = client.list_blocked_urls()
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result)
    return result


@router.post("/blocks/urls")
def block_url(
    body: BlockUrlBody,
    user: Annotated[dict, Depends(_action)],
) -> dict[str, Any]:
    if body.action != "block":
        client = get_soc_client()
        return soc_response(
            client.add_url_to_blocklist(
                body.url.strip(), url_type=body.url_type, action=body.action
            )
        )
    return apply_block(
        block_type="url",
        target=body.url.strip(),
        comment="",
        reason=body.reason.strip() or "manual",
        source=body.source.strip() or "soc_panel",
        blocked_by=_actor(user),
    )


@router.delete("/blocks/urls")
def unblock_url(
    url: str,
    user: Annotated[dict, Depends(_action)],
) -> dict[str, Any]:
    if not url.strip():
        raise HTTPException(status_code=422, detail="Parámetro url requerido")
    return apply_release(block_type="url", target=url.strip())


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


def _alerts_store_error(exc: Exception) -> HTTPException:
    return HTTPException(status_code=503, detail=str(exc))


@router.get("/alerts/summary")
def alerts_summary(_user: Annotated[dict, Depends(_view)]) -> dict[str, Any]:
    try:
        counts = summary_counts()
    except RuntimeError as exc:
        raise _alerts_store_error(exc) from exc
    return {"success": True, **counts}


@router.get("/alerts")
def alerts_list(
    status: Literal["open", "acked", "resolved"] | None = None,
    severity: Literal["low", "medium", "high", "critical"] | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    _user: Annotated[dict, Depends(_view)] = ...,
) -> dict[str, Any]:
    try:
        items = list_alerts(status=status, severity=severity, limit=limit)
    except RuntimeError as exc:
        raise _alerts_store_error(exc) from exc
    return {"success": True, "items": items, "count": len(items)}


@router.post("/alerts/evaluate")
def alerts_evaluate(user: Annotated[dict, Depends(_action)]) -> dict[str, Any]:
    """Dispara evaluación manual de reglas (mismo job que evaluate_security_alerts.py)."""
    _ = user
    return run_all_evaluators()


@router.patch("/alerts/{alert_id}")
def alerts_patch(
    alert_id: int,
    body: AlertPatchBody,
    user: Annotated[dict, Depends(_action)],
) -> dict[str, Any]:
    try:
        ok = update_alert_status(
            alert_id,
            status=body.status,
            note=body.note.strip(),
            actor=_actor(user),
        )
    except RuntimeError as exc:
        raise _alerts_store_error(exc) from exc
    if not ok:
        raise HTTPException(status_code=404, detail="Alerta no encontrada")
    item = get_alert(alert_id)
    return {"success": True, "item": item}


@router.post("/alerts/{alert_id}/enforce")
def alerts_enforce(
    alert_id: int,
    user: Annotated[dict, Depends(_action)],
) -> dict[str, Any]:
    try:
        item = get_alert(alert_id)
    except RuntimeError as exc:
        raise _alerts_store_error(exc) from exc
    if not item:
        raise HTTPException(status_code=404, detail="Alerta no encontrada")
    rule = item.get("ruleId") or ""
    if rule == "V2" and item.get("userLabel"):
        result = apply_block(
            block_type="user",
            target=str(item["userLabel"]),
            comment=f"Alerta #{alert_id} {item.get('message', '')[:200]}",
            reason="security_alert",
            source="soc_alerts",
            blocked_by=_actor(user),
        )
        update_alert_status(alert_id, status="resolved", note="Bloqueo aplicado", actor=_actor(user))
        return {"success": True, "enforce": result, "item": get_alert(alert_id)}
    if item.get("srcIp"):
        ip = _validate_ipv4(str(item["srcIp"]))
        result = apply_block(
            block_type="ip",
            target=ip,
            comment=f"Alerta #{alert_id}",
            reason="security_alert",
            source="soc_alerts",
            blocked_by=_actor(user),
        )
        update_alert_status(alert_id, status="resolved", note="IP bloqueada", actor=_actor(user))
        return {"success": True, "enforce": result, "item": get_alert(alert_id)}
    raise HTTPException(
        status_code=422,
        detail="Esta alerta no admite bloqueo automático (solo V2 con usuario o IP).",
    )
