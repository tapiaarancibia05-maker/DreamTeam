"""Persistencia de alertas de violación de seguridad (§9)."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Literal

from app.db import db_connection, get_db_config

AlertStatus = Literal["open", "acked", "resolved"]
AlertSeverity = Literal["low", "medium", "high", "critical"]


def _cfg_required():
    cfg = get_db_config()
    if not cfg:
        raise RuntimeError("DB no configurada")
    return cfg


def _schema_hint(exc: Exception) -> str | None:
    msg = str(exc)
    if "security_alerts" in msg and ("doesn't exist" in msg or "1146" in msg):
        return "Falta tabla security_alerts. Ejecute scripts/migrate_security_alerts.py"
    return None


def _row_to_item(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": int(row["id"]),
        "alertType": row["alert_type"],
        "ruleId": row["rule_id"],
        "severity": row["severity"],
        "userLabel": row.get("user_label"),
        "srcIp": row.get("src_ip"),
        "mac": row.get("mac"),
        "target": row.get("target"),
        "message": row["message"],
        "source": row["source"],
        "status": row["status"],
        "note": row.get("note") or "",
        "resolvedBy": row.get("resolved_by"),
        "createdAt": row["created_at"].isoformat() if row.get("created_at") else None,
        "ackedAt": row["acked_at"].isoformat() if row.get("acked_at") else None,
        "resolvedAt": row["resolved_at"].isoformat() if row.get("resolved_at") else None,
    }


def has_recent_duplicate(
    *,
    rule_id: str,
    user_label: str | None,
    target: str | None,
    dedup_minutes: int,
) -> bool:
    cfg = _cfg_required()
    since = datetime.utcnow() - timedelta(minutes=max(1, dedup_minutes))
    user = (user_label or "").strip() or None
    tgt = (target or "").strip() or None
    sql = """
        SELECT id FROM security_alerts
        WHERE rule_id = %s AND status IN ('open', 'acked')
          AND created_at >= %s
    """
    params: list[Any] = [rule_id, since]
    if user:
        sql += " AND user_label = %s"
        params.append(user)
    else:
        sql += " AND user_label IS NULL"
    if tgt:
        sql += " AND target = %s"
        params.append(tgt)
    else:
        sql += " AND (target IS NULL OR target = '')"
    sql += " LIMIT 1"
    try:
        with db_connection(cfg) as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return cur.fetchone() is not None
    except Exception as exc:
        hint = _schema_hint(exc)
        if hint:
            raise RuntimeError(hint) from exc
        raise


def insert_alert(
    *,
    alert_type: str,
    rule_id: str,
    severity: AlertSeverity,
    message: str,
    user_label: str | None = None,
    src_ip: str | None = None,
    mac: str | None = None,
    target: str | None = None,
    source: str = "evaluator",
    dedup_minutes: int = 60,
) -> int | None:
    if has_recent_duplicate(
        rule_id=rule_id,
        user_label=user_label,
        target=target,
        dedup_minutes=dedup_minutes,
    ):
        return None
    cfg = _cfg_required()
    try:
        with db_connection(cfg) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO security_alerts
                      (alert_type, rule_id, severity, user_label, src_ip, mac, target,
                       message, source, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'open')
                    """,
                    (
                        alert_type[:32],
                        rule_id[:16],
                        severity,
                        (user_label or "")[:120] or None,
                        (src_ip or "")[:45] or None,
                        (mac or "")[:32] or None,
                        (target or "")[:512] or None,
                        message[:1024],
                        source[:16],
                    ),
                )
                alert_id = int(cur.lastrowid or 0)
            conn.commit()
        return alert_id
    except Exception as exc:
        hint = _schema_hint(exc)
        if hint:
            raise RuntimeError(hint) from exc
        raise


def list_alerts(
    *,
    status: AlertStatus | None = None,
    severity: AlertSeverity | None = None,
    since: datetime | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    cfg = _cfg_required()
    lim = max(1, min(limit, 500))
    clauses: list[str] = []
    params: list[Any] = []
    if status:
        clauses.append("status = %s")
        params.append(status)
    if severity:
        clauses.append("severity = %s")
        params.append(severity)
    if since:
        clauses.append("created_at >= %s")
        params.append(since)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(lim)
    sql = f"""
        SELECT * FROM security_alerts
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
    return [_row_to_item(row) for row in rows]


def summary_counts() -> dict[str, int]:
    cfg = _cfg_required()
    sql = """
        SELECT
          SUM(status = 'open') AS open_count,
          SUM(status = 'open' AND severity IN ('high','critical')) AS open_high,
          SUM(status = 'acked') AS acked_count,
          SUM(status = 'resolved') AS resolved_count
        FROM security_alerts
    """
    try:
        with db_connection(cfg) as conn:
            with conn.cursor() as cur:
                cur.execute(sql)
                row = cur.fetchone() or {}
    except Exception as exc:
        hint = _schema_hint(exc)
        if hint:
            raise RuntimeError(hint) from exc
        raise
    return {
        "open": int(row.get("open_count") or 0),
        "openHigh": int(row.get("open_high") or 0),
        "acked": int(row.get("acked_count") or 0),
        "resolved": int(row.get("resolved_count") or 0),
    }


def get_alert(alert_id: int) -> dict[str, Any] | None:
    cfg = _cfg_required()
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM security_alerts WHERE id = %s", (alert_id,))
            row = cur.fetchone()
    return _row_to_item(row) if row else None


def update_alert_status(
    alert_id: int,
    *,
    status: AlertStatus,
    note: str = "",
    actor: str | None = None,
) -> bool:
    cfg = _cfg_required()
    fields = ["status = %s", "note = %s"]
    params: list[Any] = [status, note[:512]]
    if status == "acked":
        fields.append("acked_at = NOW()")
    if status == "resolved":
        fields.append("resolved_at = NOW()")
        fields.append("resolved_by = %s")
        params.append((actor or "")[:120] or None)
    params.append(alert_id)
    sql = f"UPDATE security_alerts SET {', '.join(fields)} WHERE id = %s"
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            changed = cur.rowcount > 0
        conn.commit()
    return changed
