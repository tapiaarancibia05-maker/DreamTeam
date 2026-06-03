"""Persistencia de bloqueos (auditoría) en RDS."""
from __future__ import annotations

from typing import Any

from app.db import db_connection, get_db_config


def _cfg_required():
    cfg = get_db_config()
    if not cfg:
        raise RuntimeError("DB no configurada")
    return cfg


def _schema_hint(exc: Exception) -> str | None:
    msg = str(exc)
    if "blocked_devices" in msg and ("doesn't exist" in msg or "1146" in msg):
        return "Falta tabla blocked_devices. Ejecute scripts/migrate_blocked_devices.py"
    return None


def record_block(
    *,
    block_type: str,
    target_value: str,
    reason: str,
    comment: str,
    source: str,
    blocked_by: str | None,
    fortigate_applied: bool,
) -> int:
    cfg = _cfg_required()
    target = target_value.strip()
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id FROM blocked_devices
                WHERE block_type = %s AND target_value = %s AND status = 'active'
                LIMIT 1
                """,
                (block_type, target),
            )
            if cur.fetchone():
                cur.execute(
                    """
                    UPDATE blocked_devices
                    SET reason = %s, comment = %s, source = %s, blocked_by = %s,
                        fortigate_applied = %s, created_at = NOW()
                    WHERE block_type = %s AND target_value = %s AND status = 'active'
                    """,
                    (
                        reason,
                        comment[:512],
                        source[:64],
                        blocked_by,
                        1 if fortigate_applied else 0,
                        block_type,
                        target,
                    ),
                )
            else:
                cur.execute(
                    """
                    INSERT INTO blocked_devices
                      (block_type, target_value, status, reason, comment, source,
                       blocked_by, fortigate_applied)
                    VALUES (%s, %s, 'active', %s, %s, %s, %s, %s)
                    """,
                    (
                        block_type,
                        target,
                        reason[:64],
                        comment[:512],
                        source[:64],
                        blocked_by,
                        1 if fortigate_applied else 0,
                    ),
                )
            block_id = cur.lastrowid
        conn.commit()
    return int(block_id or 0)


def release_block(*, block_type: str, target_value: str) -> bool:
    cfg = _cfg_required()
    target = target_value.strip()
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE blocked_devices
                SET status = 'released', released_at = NOW()
                WHERE block_type = %s AND target_value = %s AND status = 'active'
                """,
                (block_type, target),
            )
            changed = cur.rowcount > 0
        conn.commit()
    return changed


def list_audit(*, status: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
    cfg = _cfg_required()
    lim = max(1, min(limit, 500))
    where = ""
    params: list[Any] = []
    if status in ("active", "released"):
        where = "WHERE status = %s"
        params.append(status)
    params.append(lim)
    sql = f"""
        SELECT id, block_type, target_value, status, reason, comment, source,
               blocked_by, fortigate_applied, created_at, released_at
        FROM blocked_devices
        {where}
        ORDER BY created_at DESC
        LIMIT %s
    """
    try:
        with db_connection(cfg) as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                rows = cur.fetchall() or []
    except Exception as exc:
        hint = _schema_hint(exc)
        if hint:
            raise RuntimeError(hint) from exc
        raise
    out: list[dict[str, Any]] = []
    for row in rows:
        out.append(
            {
                "id": int(row["id"]),
                "blockType": row["block_type"],
                "target": row["target_value"],
                "status": row["status"],
                "reason": row["reason"],
                "comment": row.get("comment") or "",
                "source": row.get("source") or "",
                "blockedBy": row.get("blocked_by"),
                "fortigateApplied": bool(row.get("fortigate_applied")),
                "createdAt": row["created_at"].isoformat() if row.get("created_at") else None,
                "releasedAt": row["released_at"].isoformat() if row.get("released_at") else None,
            }
        )
    return out
