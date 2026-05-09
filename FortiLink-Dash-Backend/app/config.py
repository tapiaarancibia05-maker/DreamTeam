"""Carga .env desde la raíz del proyecto backend."""

from __future__ import annotations

import base64
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

_BACKEND_ROOT = Path(__file__).resolve().parents[1]


def load_env() -> None:
    load_dotenv(_BACKEND_ROOT / ".env.local", override=True)
    load_dotenv(_BACKEND_ROOT / ".env", override=True)


@dataclass
class FortiGateConfig:
    host: str
    vdom: str
    verify_ssl: bool
    min_tls: str
    tls_pin_sha256: str | None
    api_key: str | None
    username: str | None
    password: str | None
    token_in_query: bool = False


def authorization_header(cfg: FortiGateConfig) -> str:
    if cfg.api_key:
        return f"Bearer {cfg.api_key}"
    if cfg.username and cfg.password:
        token = base64.b64encode(f"{cfg.username}:{cfg.password}".encode("utf-8")).decode("ascii")
        return f"Basic {token}"
    raise RuntimeError("Sin método de autenticación")


def get_fortigate_config() -> FortiGateConfig | None:
    load_env()
    host = (os.getenv("FORTIGATE_HOST") or "").strip()
    api_key = (os.getenv("FORTIGATE_API_KEY") or "").strip() or None
    username = (os.getenv("FORTIGATE_USERNAME") or "").strip() or None
    password = (os.getenv("FORTIGATE_PASSWORD") or "").strip() or None
    if not host:
        return None
    if not api_key and (not username or not password):
        return None
    vdom = (os.getenv("FORTIGATE_VDOM") or "root").strip()
    verify_ssl = os.getenv("FORTIGATE_VERIFY_SSL", "true").lower() not in ("false", "0", "no")
    min_tls = (os.getenv("FORTIGATE_MIN_TLS") or "1.2").strip()
    tls_pin_sha256 = (os.getenv("FORTIGATE_TLS_PIN_SHA256") or "").strip().upper() or None
    token_in_query = os.getenv("FORTIGATE_TOKEN_IN_QUERY", "false").lower() in ("true", "1", "yes")
    return FortiGateConfig(
        host=host,
        vdom=vdom,
        verify_ssl=verify_ssl,
        min_tls=min_tls,
        tls_pin_sha256=tls_pin_sha256,
        api_key=api_key,
        username=username,
        password=password,
        token_in_query=bool(api_key and token_in_query),
    )
