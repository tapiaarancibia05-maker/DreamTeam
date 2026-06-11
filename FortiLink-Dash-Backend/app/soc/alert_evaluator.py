"""Evaluador de reglas de alertas de seguridad (§9 MVP)."""
from __future__ import annotations

import os
from typing import Any

from app.config import load_env
from app.db import db_connection, get_db_config
from app.security_alerts_store import insert_alert
from app.config import get_fortigate_config
from app.soc.bootstrap import ensure_installed
from app.soc.fortilink_baseline_env import normalize_fortigate_host
from app.soc.service import get_soc_client

_USER_LABEL_SQL = """
CASE
  WHEN user_name IS NULL OR TRIM(user_name) = '' THEN NULL
  WHEN user_name LIKE '%%@duocuc.cl' THEN REPLACE(user_name, '.cl', '')
  ELSE user_name
END
"""


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def evaluate_traffic_spike(*, dedup_minutes: int) -> list[int]:
    """V2: bytes agregados por usuario superan umbral en ventana reciente."""
    load_env()
    cfg = get_db_config()
    if not cfg:
        return []
    threshold = _env_int("ALERT_TRAFFIC_BYTES_THRESHOLD", 524_288_000)
    window_min = _env_int("ALERT_TRAFFIC_WINDOW_MINUTES", 60)
    created: list[int] = []
    sql = f"""
        SELECT {_USER_LABEL_SQL} AS user_label,
               SUM(sent_bytes + rcvd_bytes) AS total_bytes,
               MAX(src_ip) AS src_ip
        FROM traffic_sessions
        WHERE event_ts >= NOW() - INTERVAL %s MINUTE
        GROUP BY user_label
        HAVING user_label IS NOT NULL
           AND total_bytes >= %s
    """
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (window_min, threshold))
            rows = cur.fetchall() or []
    for row in rows:
        user = str(row["user_label"])
        total = int(row["total_bytes"] or 0)
        mb = total / (1024 * 1024)
        alert_id = insert_alert(
            alert_type="traffic_spike",
            rule_id="V2",
            severity="medium",
            user_label=user,
            src_ip=str(row["src_ip"]) if row.get("src_ip") else None,
            target=user,
            message=(
                f"Usuario {user} superó umbral de tráfico "
                f"({mb:.1f} MB en {window_min} min, límite {threshold // (1024*1024)} MB)."
            ),
            dedup_minutes=dedup_minutes,
        )
        if alert_id:
            created.append(alert_id)
    return created


def evaluate_compliance_regression(*, dedup_minutes: int) -> list[int]:
    """V5: cumplimiento baseline SOC por debajo del mínimo configurado."""
    load_env()
    min_pct = _env_int("ALERT_COMPLIANCE_MIN_PCT", 95)
    created: list[int] = []
    try:
        core = ensure_installed()
        cfg = get_fortigate_config()
        host = normalize_fortigate_host(cfg.host if cfg else "")
        client = get_soc_client(require_connection=False)
        report = core.generate_status_report(client, host)
    except Exception:
        alert_id = insert_alert(
            alert_type="compliance_check_failed",
            rule_id="V5",
            severity="high",
            message="No se pudo evaluar compliance SOC (FortiGate o baseline).",
            target="soc_baseline",
            dedup_minutes=dedup_minutes,
        )
        if alert_id:
            created.append(alert_id)
        return created

    overall = float(report.get("overall_pct") or 0)
    if overall >= min_pct:
        return created

    missing: list[str] = []
    for name, cat in (report.get("compliance") or {}).items():
        if not isinstance(cat, dict):
            continue
        pct = float(cat.get("pct") or 0)
        if pct < 100:
            missing.extend([f"{name}:{m}" for m in (cat.get("missing") or [])[:3]])

    detail = ", ".join(missing[:5]) if missing else f"score global {overall:.0f}%"
    alert_id = insert_alert(
        alert_type="compliance_regression",
        rule_id="V5",
        severity="high",
        message=f"Compliance SOC {overall:.0f}% (< {min_pct}%). {detail}",
        target="soc_baseline",
        dedup_minutes=dedup_minutes,
    )
    if alert_id:
        created.append(alert_id)
    return created


def run_all_evaluators() -> dict[str, Any]:
    """Ejecuta reglas MVP y devuelve resumen."""
    load_env()
    dedup = _env_int("ALERT_DEDUP_MINUTES", 60)
    v2 = evaluate_traffic_spike(dedup_minutes=dedup)
    v5 = evaluate_compliance_regression(dedup_minutes=dedup)
    created = v2 + v5
    return {
        "success": True,
        "created": len(created),
        "alertIds": created,
        "rules": {"V2_traffic_spike": len(v2), "V5_compliance": len(v5)},
    }
