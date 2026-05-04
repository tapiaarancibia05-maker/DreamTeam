from __future__ import annotations

import json
from typing import Any
from urllib.parse import quote

import httpx

from app.config import FortiGateConfig, authorization_header


def with_vdom(path: str, vdom: str) -> str:
    sep = "&" if "?" in path else "?"
    return f"{path}{sep}vdom={quote(vdom, safe='')}"


def with_access_token(path: str, token: str) -> str:
    sep = "&" if "?" in path else "?"
    return f"{path}{sep}access_token={quote(token, safe='')}"


def fortigate_json(
    cfg: FortiGateConfig,
    method: str,
    path: str,
    body: dict[str, Any] | None = None,
) -> tuple[bool, int, dict[str, Any] | None, str]:
    url_path = with_vdom(path, cfg.vdom)
    if cfg.token_in_query and cfg.api_key:
        url_path = with_access_token(url_path, cfg.api_key)
    url = f"https://{cfg.host}{url_path}"
    headers: dict[str, str] = {"Accept": "application/json"}
    if not (cfg.token_in_query and cfg.api_key):
        headers["Authorization"] = authorization_header(cfg)
    if body is not None:
        headers["Content-Type"] = "application/json"

    try:
        with httpx.Client(verify=cfg.verify_ssl, timeout=45.0) as client:
            r = client.request(method, url, headers=headers, json=body)
    except httpx.RequestError as e:
        return False, 0, None, str(e)

    raw = r.text
    parsed: dict[str, Any] | None = None
    if raw:
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = None

    ok = 200 <= r.status_code < 300
    return ok, r.status_code, parsed, raw
