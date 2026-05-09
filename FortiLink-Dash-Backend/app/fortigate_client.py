from __future__ import annotations

import hashlib
import hmac
import json
import socket
import ssl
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


def _host_port(host: str) -> tuple[str, int]:
    h = host.strip()
    if h.startswith("[") and "]" in h:
        name, _, rest = h[1:].partition("]")
        if rest.startswith(":") and rest[1:].isdigit():
            return name, int(rest[1:])
        return name, 443
    if h.count(":") == 1:
        name, port = h.rsplit(":", 1)
        if port.isdigit():
            return name, int(port)
    return h, 443


def _normalized_fingerprint(value: str) -> str:
    return value.replace(":", "").replace(" ", "").strip().upper()


def _tls_min_version(raw: str) -> ssl.TLSVersion:
    if raw == "1.3":
        return ssl.TLSVersion.TLSv1_3
    return ssl.TLSVersion.TLSv1_2


def _build_ssl_context(cfg: FortiGateConfig) -> ssl.SSLContext:
    if cfg.verify_ssl:
        ctx = ssl.create_default_context()
    else:
        ctx = ssl._create_unverified_context()  # noqa: SLF001
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    ctx.minimum_version = _tls_min_version(cfg.min_tls)
    return ctx


def _server_cert_sha256(host: str, port: int, timeout: float, min_tls: str) -> str:
    ctx = ssl._create_unverified_context()  # noqa: SLF001
    ctx.minimum_version = _tls_min_version(min_tls)
    with socket.create_connection((host, port), timeout=timeout) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as tls_sock:
            cert_der = tls_sock.getpeercert(binary_form=True)
    digest = hashlib.sha256(cert_der).hexdigest().upper()
    return digest


def _enforce_cert_pin(cfg: FortiGateConfig, timeout: float = 10.0) -> None:
    if not cfg.tls_pin_sha256:
        return
    host, port = _host_port(cfg.host)
    expected = _normalized_fingerprint(cfg.tls_pin_sha256)
    actual = _server_cert_sha256(host, port, timeout, cfg.min_tls)
    if not hmac.compare_digest(expected, actual):
        pretty_actual = ":".join(actual[i : i + 2] for i in range(0, len(actual), 2))
        raise RuntimeError(f"TLS certificate pin mismatch for {host}:{port}. actual={pretty_actual}")


def fortigate_json(
    cfg: FortiGateConfig,
    method: str,
    path: str,
    body: dict[str, Any] | None = None,
) -> tuple[bool, int, dict[str, Any] | None, str]:
    if not cfg.verify_ssl and not cfg.tls_pin_sha256:
        return (
            False,
            0,
            None,
            "FORTIGATE_VERIFY_SSL=false without FORTIGATE_TLS_PIN_SHA256 is blocked for security.",
        )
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
        _enforce_cert_pin(cfg)
        ssl_ctx = _build_ssl_context(cfg)
        with httpx.Client(verify=ssl_ctx, timeout=45.0) as client:
            r = client.request(method, url, headers=headers, json=body)
    except httpx.RequestError as e:
        return False, 0, None, str(e)
    except RuntimeError as e:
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
