from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from app.auth import require_permission
from app.db import db_connection, get_db_config

router = APIRouter(tags=["analytics"])
_analytics = require_permission("analytics:view")

# Unifica cri.tapiaa@duocuc y cri.tapiaa@duocuc.cl (RADIUS vs logs FortiGate)
_USER_LABEL_SQL = """
CASE
  WHEN user_name IS NULL OR TRIM(user_name) = '' THEN 'sin_usuario'
  WHEN user_name LIKE '%%@duocuc.cl' THEN REPLACE(user_name, '.cl', '')
  ELSE user_name
END
"""

_AUTH_DOMAINS = ("radius", "rds_radius")


def _group_sites_by_user(rows: list[dict[str, Any]], sites_per_user: int) -> list[dict[str, Any]]:
    users: dict[str, dict[str, Any]] = {}
    for row in rows:
        label = str(row.get("user_label") or "sin_usuario")
        if label == "sin_usuario":
            continue
        site = str(row.get("site") or "").strip()
        if not site:
            continue
        visits = int(row.get("visits") or 0)
        bytes_val = int(row.get("bytes") or 0)
        bucket = users.setdefault(
            label,
            {"user_label": label, "total_visits": 0, "sites": []},
        )
        bucket["total_visits"] += visits
        bucket["sites"].append({"site": site, "visits": visits, "bytes": bytes_val})

    out: list[dict[str, Any]] = []
    for bucket in users.values():
        total = int(bucket["total_visits"]) or 1
        sites = sorted(bucket["sites"], key=lambda s: s["visits"], reverse=True)[:sites_per_user]
        for site in sites:
            site["pct"] = round(100.0 * site["visits"] / total, 1)
        out.append(
            {
                "user_label": bucket["user_label"],
                "total_visits": bucket["total_visits"],
                "sites": sites,
            }
        )
    out.sort(key=lambda u: u["total_visits"], reverse=True)
    return out


def _normalize_user_label(username: str | None) -> str:
    if not username:
        return ""
    u = username.strip()
    if u.endswith("@duocuc.cl"):
        return u[:-3]
    return u


def _merge_registered_users(
    ranked: list[dict[str, Any]], registered: list[str]
) -> list[dict[str, Any]]:
    """Incluye usuarios de `users` aunque aún no tengan sitios en el ranking."""
    by_label = {u["user_label"]: u for u in ranked}
    for label in registered:
        if not label or label in by_label:
            continue
        by_label[label] = {
            "user_label": label,
            "total_visits": 0,
            "sites": [],
        }
    out = list(by_label.values())
    out.sort(key=lambda u: (u["total_visits"], u["user_label"]), reverse=True)
    return out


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
def analytics_summary(
    days: int = Query(default=7, ge=1, le=90),
    _user: Annotated[dict[str, Any], Depends(_analytics)] = ...,
) -> dict[str, Any]:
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
                    WHEN user_name LIKE '%%@duocuc.cl' THEN REPLACE(user_name, '.cl', '')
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
    _user: Annotated[dict[str, Any], Depends(_analytics)] = ...,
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
    _user: Annotated[dict[str, Any], Depends(_analytics)] = ...,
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
    _user: Annotated[dict[str, Any], Depends(_analytics)] = ...,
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
    _user: Annotated[dict[str, Any], Depends(_analytics)] = ...,
) -> dict[str, Any]:
    cfg = _db_required()
    since = _since(days)
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                WITH user_dest AS (
                  SELECT
                    {_USER_LABEL_SQL} AS label,
                    COALESCE(
                      NULLIF(LOWER(TRIM(REPLACE(domain, 'www.', ''))), ''),
                      dst_ip
                    ) AS site,
                    COUNT(*) AS visits,
                    SUM(sent_bytes + rcvd_bytes) AS bytes
                  FROM traffic_sessions
                  WHERE event_ts >= %s
                    AND COALESCE(NULLIF(domain, ''), dst_ip) IS NOT NULL
                  GROUP BY label, site
                ),
                user_totals AS (
                  SELECT
                    label,
                    COUNT(*) AS sites,
                    SUM(visits) AS sessions,
                    SUM(bytes) AS total_bytes
                  FROM user_dest
                  GROUP BY label
                ),
                ranked AS (
                  SELECT
                    label,
                    site,
                    ROW_NUMBER() OVER (
                      PARTITION BY label ORDER BY visits DESC, bytes DESC
                    ) AS rn
                  FROM user_dest
                )
                SELECT
                  t.label,
                  t.sites,
                  t.sessions,
                  t.total_bytes AS bytes,
                  r.site AS top_site
                FROM user_totals t
                JOIN ranked r ON r.label = t.label AND r.rn = 1
                ORDER BY t.sites DESC, t.total_bytes DESC
                LIMIT %s
                """,
                (since, limit),
            )
            rows = cur.fetchall()
    return {"days": days, "items": rows}


@router.get("/analytics/sites-ranking")
def analytics_sites_ranking(
    days: int = Query(default=7, ge=1, le=90),
    limit: int = Query(default=80, ge=10, le=200),
    per_user: int = Query(default=8, ge=3, le=15),
    _user: Annotated[dict[str, Any], Depends(_analytics)] = ...,
) -> dict[str, Any]:
    """Ranking de sitios por usuario (solo nombres de dominio, no IPs)."""
    cfg = _db_required()
    since = _since(days)
    auth_placeholders = ", ".join(["%s"] * len(_AUTH_DOMAINS))
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT
                  {_USER_LABEL_SQL} AS user_label,
                  LOWER(TRIM(REPLACE(domain, 'www.', ''))) AS site,
                  COUNT(*) AS visits,
                  SUM(sent_bytes + rcvd_bytes) AS bytes
                FROM traffic_sessions
                WHERE event_ts >= %s
                  AND (service IS NULL OR service NOT IN ('AUTH', 'DNS', 'udp/53'))
                  AND user_name IS NOT NULL AND TRIM(user_name) != ''
                  AND domain IS NOT NULL AND TRIM(domain) != ''
                  AND LOWER(TRIM(domain)) NOT IN ({auth_placeholders})
                  AND domain NOT LIKE 'ip:%%'
                  AND dst_port IS NOT NULL AND dst_port != 53
                GROUP BY user_label, site
                HAVING user_label != 'sin_usuario' AND site != ''
                ORDER BY visits DESC, bytes DESC
                LIMIT %s
                """,
                (since, *_AUTH_DOMAINS, limit),
            )
            rows = cur.fetchall()
            registered: list[str] = []
            try:
                cur.execute("SELECT Username FROM users ORDER BY ID")
                registered = [
                    lbl
                    for row in cur.fetchall()
                    if (lbl := _normalize_user_label(row.get("Username")))
                ]
            except Exception:
                registered = []
    users = _merge_registered_users(_group_sites_by_user(rows, per_user), registered)
    return {"days": days, "per_user": per_user, "users": users}


@router.post("/analytics/ingest/run")
def analytics_ingest_run(
    reset: bool = Query(default=False),
    max_lines: int | None = Query(default=None, ge=1),
    _user: Annotated[dict[str, Any], Depends(require_permission("dashboard_users:manage"))] = ...,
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
