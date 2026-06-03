"""Servicio SOC para routers FastAPI."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException

from app.config import get_fortigate_config, load_env
from app.soc.bootstrap import ensure_installed
from app.soc.client import FortiLinkBaselineClient


def get_soc_client(*, require_connection: bool = True) -> FortiLinkBaselineClient:
    ensure_installed()
    load_env()
    cfg = get_fortigate_config()
    if not cfg or not cfg.api_key:
        raise HTTPException(
            status_code=503,
            detail="FortiGate no configurado (FORTIGATE_HOST / FORTIGATE_API_KEY).",
        )
    client = FortiLinkBaselineClient(cfg)
    if require_connection and not client.test_connection():
        raise HTTPException(
            status_code=502,
            detail="No se pudo conectar al FortiGate. Revise token Dream y Trusted Host.",
        )
    return client


def soc_response(result: dict[str, Any]) -> dict[str, Any]:
    if result.get("success"):
        return result
    status = str(result.get("status", "error"))
    if status == "already_exists":
        raise HTTPException(status_code=409, detail=result)
    if status == "not_found":
        raise HTTPException(status_code=404, detail=result)
    if "SOC_BLOCKLIST" in str(result.get("message", "")) and "404" in str(result.get("message", "")):
        raise HTTPException(
            status_code=503,
            detail={
                **result,
                "hint": "Aplique baseline firewall_policies (FP0-FP4) con scripts/fortigate_baseline.py",
            },
        )
    raise HTTPException(status_code=400, detail=result)
