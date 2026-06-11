"""Orquestación bloqueos: FortiGate + BD + usuario cautivo."""
from __future__ import annotations

import re
from typing import Any

from fastapi import HTTPException

from app.blocked_devices_store import list_audit, record_block, release_block
from app.db import db_connection, get_db_config
from app.soc.service import get_soc_client, soc_response

_MAC_RE = re.compile(r"^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$")
_IPV4_RE = re.compile(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$")


def _format_mac_hex(hex_part: str) -> str | None:
    compact = re.sub(r"[^0-9A-Fa-f]", "", hex_part).upper()
    if len(compact) == 12 and re.fullmatch(r"[0-9A-F]{12}", compact):
        return ":".join(compact[i : i + 2].lower() for i in range(0, 12, 2))
    return None


def normalize_mac(mac: str) -> str:
    """Acepta aa:bb:cc:dd:ee:ff, nombres Forti BLOCK-MAC-… o MAC-… (listado IP legado)."""
    raw = mac.strip()
    upper = raw.upper()
    for prefix in ("BLOCK-MAC-", "MAC-"):
        if upper.startswith(prefix):
            parsed = _format_mac_hex(upper[len(prefix) :])
            if parsed:
                return parsed
            break

    parsed = _format_mac_hex(raw)
    if parsed:
        return parsed

    normalized = raw.lower().replace("-", ":")
    if not _MAC_RE.match(normalized):
        raise HTTPException(422, detail=f"MAC inválida: {mac}")
    parts = normalized.split(":")
    return ":".join(p.zfill(2) for p in parts)


def _db_required():
    cfg = get_db_config()
    if not cfg:
        raise HTTPException(503, "DB no configurada")
    return cfg


def _persist_safe(**kwargs: Any) -> None:
    try:
        record_block(**kwargs)
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc


def _release_safe(block_type: str, target: str) -> None:
    try:
        release_block(block_type=block_type, target_value=target)
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc


def resolve_user_ip(username: str) -> str | None:
    """Última IP vista en traffic_sessions para el usuario de portal."""
    label = username.strip()
    if not label:
        return None
    alt = label if label.endswith("@duocuc") else f"{label}@duocuc"
    alt_cl = f"{label}.cl" if label.endswith("@duocuc") else f"{label}@duocuc.cl"
    cfg = get_db_config()
    if not cfg:
        return None
    names = tuple({label, alt, alt_cl, label.replace("@duocuc.cl", "@duocuc")})
    placeholders = ",".join(["%s"] * len(names))
    sql = f"""
        SELECT src_ip FROM traffic_sessions
        WHERE user_name IN ({placeholders})
          AND src_ip IS NOT NULL AND TRIM(src_ip) != ''
        ORDER BY event_ts DESC
        LIMIT 1
    """
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, names)
            row = cur.fetchone()
    if not row or not row.get("src_ip"):
        return None
    ip = str(row["src_ip"]).strip()
    return ip if _IPV4_RE.match(ip) else None


def deactivate_network_user(username: str) -> bool:
    cfg = _db_required()
    label = username.strip()
    candidates = {label, label.replace("@duocuc.cl", "@duocuc")}
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            updated = 0
            for name in candidates:
                cur.execute(
                    "UPDATE users SET is_active = 0 WHERE Username = %s",
                    (name,),
                )
                updated += cur.rowcount
        conn.commit()
    return updated > 0


def reactivate_network_user(username: str) -> bool:
    cfg = _db_required()
    label = username.strip()
    candidates = {label, label.replace("@duocuc.cl", "@duocuc")}
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            updated = 0
            for name in candidates:
                cur.execute(
                    "UPDATE users SET is_active = 1 WHERE Username = %s",
                    (name,),
                )
                updated += cur.rowcount
        conn.commit()
    return updated > 0


def apply_block(
    *,
    block_type: str,
    target: str,
    comment: str,
    reason: str,
    source: str,
    blocked_by: str | None,
    also_block_ip: bool = True,
) -> dict[str, Any]:
    client = get_soc_client()
    t = block_type.strip().lower()
    tgt = target.strip()
    messages: list[str] = []
    fg_ok = False

    if t == "ip":
        if not _IPV4_RE.match(tgt):
            raise HTTPException(422, detail="IPv4 inválida")
        result = soc_response(client.block_ip(tgt, comment=comment))
        fg_ok = True
        _persist_safe(
            block_type="ip",
            target_value=tgt,
            reason=reason,
            comment=comment,
            source=source,
            blocked_by=blocked_by,
            fortigate_applied=True,
        )
        return {**result, "auditRecorded": True}

    if t == "mac":
        mac = normalize_mac(tgt)
        result = soc_response(client.block_mac(mac, comment=comment))
        fg_ok = True
        _persist_safe(
            block_type="mac",
            target_value=mac,
            reason=reason,
            comment=comment,
            source=source,
            blocked_by=blocked_by,
            fortigate_applied=True,
        )
        return {**result, "auditRecorded": True}

    if t == "url":
        result = soc_response(
            client.add_url_to_blocklist(tgt, url_type="simple", action="block")
        )
        fg_ok = True
        _persist_safe(
            block_type="url",
            target_value=tgt,
            reason=reason,
            comment=comment,
            source=source,
            blocked_by=blocked_by,
            fortigate_applied=True,
        )
        return {**result, "auditRecorded": True}

    if t == "user":
        if not deactivate_network_user(tgt):
            raise HTTPException(404, detail=f"Usuario de red no encontrado: {tgt}")
        messages.append("Usuario de red desactivado (no autentica en cautivo).")
        ip_blocked = False
        if also_block_ip:
            ip = resolve_user_ip(tgt)
            if ip:
                try:
                    soc_response(client.block_ip(ip, comment=f"Bloqueo usuario {tgt}"))
                    ip_blocked = True
                    messages.append(f"IP {ip} agregada a SOC_BLOCKLIST.")
                    _persist_safe(
                        block_type="ip",
                        target_value=ip,
                        reason=reason,
                        comment=f"Derivado de usuario {tgt}",
                        source=source,
                        blocked_by=blocked_by,
                        fortigate_applied=True,
                    )
                except HTTPException:
                    messages.append(f"No se pudo bloquear IP {ip} en Forti.")
            else:
                messages.append("Sin IP reciente en analytics para bloquear en Forti.")
        _persist_safe(
            block_type="user",
            target_value=tgt,
            reason=reason,
            comment=comment,
            source=source,
            blocked_by=blocked_by,
            fortigate_applied=ip_blocked,
        )
        return {
            "success": True,
            "status": "blocked",
            "message": " ".join(messages),
            "auditRecorded": True,
        }

    raise HTTPException(422, detail=f"block_type no soportado: {block_type}")


def apply_release(
    *,
    block_type: str,
    target: str,
    reactivate_user: bool = False,
) -> dict[str, Any]:
    client = get_soc_client()
    t = block_type.strip().lower()
    tgt = target.strip()

    if t == "ip":
        result = soc_response(client.unblock_ip(tgt))
        _release_safe("ip", tgt)
        return result
    if t == "mac":
        mac = normalize_mac(tgt)
        result = soc_response(client.unblock_mac(mac))
        _release_safe("mac", mac)
        return result
    if t == "url":
        result = soc_response(client.remove_url_from_blocklist(tgt))
        _release_safe("url", tgt)
        return result
    if t == "user":
        if reactivate_user:
            reactivate_network_user(tgt)
        _release_safe("user", tgt)
        return {
            "success": True,
            "status": "released",
            "message": f"Registro de bloqueo liberado para {tgt}",
        }
    raise HTTPException(422, detail=f"block_type no soportado: {block_type}")


def audit_list(*, status: str | None, limit: int) -> dict[str, Any]:
    try:
        items = list_audit(status=status, limit=limit)
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc
    return {"items": items, "count": len(items)}
