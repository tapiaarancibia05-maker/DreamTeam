from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query

from app.db import db_connection, get_db_config

router = APIRouter(tags=["analytics"])

# Unifica cri.tapiaa@duocuc y cri.tapiaa@duocuc.cl (RADIUS vs logs FortiGate)
_USER_LABEL_SQL = """
CASE
  WHEN user_name IS NULL OR TRIM(user_name) = '' THEN 'sin_usuario'
  WHEN user_name LIKE '%@duocuc.cl' THEN REPLACE(user_name, '.cl', '')
  ELSE user_name
END
"""


def _db_required():
    cfg = get_db_config()
    if not cfg:
        raise HTTPException(
            503,
            "Configuración DB incompleta. Defina DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME.",
        )
    return cfg


def _since(days: int) -> datetime:
    return datetime.utcnow() - timedelta(days=max(1, min(days, 90)))


def _fill_bandwidth_series(
    rows: list[dict[str, Any]],
    since: datetime,
    granularity: Literal["hour", "day"],
) -> list[dict[str, Any]]:
    """Rellena buckets sin datos con 0 para evitar líneas que saltan huecos en el gráfico."""
    by_bucket: dict[str, dict[str, Any]] = {}
    for row in rows:
        key = str(row.get("bucket") or "")
        by_bucket[key] = row

    now = datetime.utcnow()
    items: list[dict[str, Any]] = []

    if granularity == "hour":
        cursor = since.replace(minute=0, second=0, microsecond=0)
        end = now.replace(minute=0, second=0, microsecond=0)
        step = timedelta(hours=1)
        key_fmt = "%Y-%m-%d %H:00:00"
        label_fmt = "%d/%m %H:%M"
    else:
        cursor = since.replace(hour=0, minute=0, second=0, microsecond=0)
        end = now.replace(hour=0, minute=0, second=0, microsecond=0)
        step = timedelta(days=1)
        key_fmt = "%Y-%m-%d"
        label_fmt = "%d/%m"

    while cursor <= end:
        bucket = cursor.strftime(key_fmt)
        label = cursor.strftime(label_fmt)
        row = by_bucket.get(bucket)
        items.append(
            {
                "bucket": bucket,
                "bucket_label": label,
                "sent_bytes": int(row["sent_bytes"]) if row else 0,
                "rcvd_bytes": int(row["rcvd_bytes"]) if row else 0,
                "total_bytes": int(row["total_bytes"]) if row else 0,
            }
        )
        cursor += step

    return items


@router.get("/analytics/summary")
def analytics_summary(days: int = Query(default=7, ge=1, le=90)) -> dict[str, Any]:
    cfg = _db_required()
    since = _since(days)
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT
                  COUNT(*) AS sessions,
                  COALESCE(SUM(sent_bytes + rcvd_bytes), 0) AS total_bytes,
                  COUNT(DISTINCT CASE
                    WHEN user_name IS NULL OR TRIM(user_name) = '' THEN NULL
                    WHEN user_name LIKE '%@duocuc.cl' THEN REPLACE(user_name, '.cl', '')
                    ELSE user_name
                  END) AS unique_users,
                  COUNT(DISTINCT COALESCE(NULLIF(domain,''), dst_ip)) AS unique_destinations
                FROM traffic_sessions
                WHERE event_ts >= %s
                """,
                (since,),
            )
            row = cur.fetchone()
    return {"days": days, **row}


@router.get("/analytics/services")
def analytics_services(
    days: int = Query(default=7, ge=1, le=90),
    limit: int = Query(default=10, ge=1, le=30),
) -> dict[str, Any]:
    cfg = _db_required()
    since = _since(days)
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                  COALESCE(service, 'desconocido') AS label,
                  COUNT(*) AS sessions,
                  SUM(sent_bytes + rcvd_bytes) AS bytes
                FROM traffic_sessions
                WHERE event_ts >= %s AND service IS NOT NULL AND service != ''
                GROUP BY label
                ORDER BY bytes DESC
                LIMIT %s
                """,
                (since, limit),
            )
            rows = cur.fetchall()
    return {"days": days, "items": rows}


@router.get("/analytics/domains")
def analytics_domains(
    days: int = Query(default=7, ge=1, le=90),
    limit: int = Query(default=15, ge=1, le=50),
) -> dict[str, Any]:
    cfg = _db_required()
    since = _since(days)
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                  COALESCE(NULLIF(domain, ''), CONCAT('ip:', dst_ip)) AS label,
                  COUNT(*) AS visits,
                  SUM(sent_bytes + rcvd_bytes) AS bytes
                FROM traffic_sessions
                WHERE event_ts >= %s AND dst_ip IS NOT NULL
                GROUP BY label
                ORDER BY visits DESC
                LIMIT %s
                """,
                (since, limit),
            )
            rows = cur.fetchall()
    return {"days": days, "items": rows}


@router.get("/analytics/bandwidth")
def analytics_bandwidth(
    days: int = Query(default=7, ge=1, le=90),
    granularity: Literal["hour", "day"] = Query(default="day"),
) -> dict[str, Any]:
    cfg = _db_required()
    since = _since(days)
    fmt = "%Y-%m-%d %H:00:00" if granularity == "hour" else "%Y-%m-%d"
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT
                  DATE_FORMAT(event_ts, %s) AS bucket,
                  SUM(sent_bytes) AS sent_bytes,
                  SUM(rcvd_bytes) AS rcvd_bytes,
                  SUM(sent_bytes + rcvd_bytes) AS total_bytes
                FROM traffic_sessions
                WHERE event_ts >= %s
                GROUP BY bucket
                ORDER BY bucket ASC
                """,
                (fmt, since),
            )
            rows = cur.fetchall()
    items = _fill_bandwidth_series(rows, since, granularity)
    return {"days": days, "granularity": granularity, "items": items}


@router.get("/analytics/users-sites")
def analytics_users_sites(
    days: int = Query(default=7, ge=1, le=90),
    limit: int = Query(default=15, ge=1, le=50),
) -> dict[str, Any]:
    cfg = _db_required()
    since = _since(days)
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT
                  {_USER_LABEL_SQL} AS label,
                  COUNT(DISTINCT COALESCE(NULLIF(domain, ''), dst_ip)) AS sites,
                  COUNT(*) AS sessions,
                  SUM(sent_bytes + rcvd_bytes) AS bytes
                FROM traffic_sessions
                WHERE event_ts >= %s
                GROUP BY label
                ORDER BY sites DESC, bytes DESC
                LIMIT %s
                """,
                (since, limit),
            )
            rows = cur.fetchall()
    return {"days": days, "items": rows}


@router.post("/analytics/ingest/run")
def analytics_ingest_run(
    reset: bool = Query(default=False),
    max_lines: int | None = Query(default=None, ge=1),
) -> dict[str, Any]:
    """Trigger syslog ingest if SYSLOG_FORTIGATE_PATH is configured on this host."""
    log_path = (os.getenv("SYSLOG_FORTIGATE_PATH") or "").strip()
    if not log_path:
        raise HTTPException(
            400,
            "SYSLOG_FORTIGATE_PATH no configurado en backend. Ejecute ingest en servidor syslog.",
        )
    if not Path(log_path).exists():
        raise HTTPException(404, f"Archivo no encontrado: {log_path}")

    script = Path(__file__).resolve().parents[2] / "scripts" / "ingest_fortigate_syslog.py"
    cmd = [sys.executable, str(script), "--log-path", log_path]
    if reset:
        cmd.append("--reset")
    if max_lines:
        cmd.extend(["--max-lines", str(max_lines)])

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600, check=False)
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(408, "Ingestión excedió tiempo máximo") from exc

    if proc.returncode != 0:
        raise HTTPException(500, proc.stderr or proc.stdout or "ingest failed")

    return {"ok": True, "output": proc.stdout.strip()}
