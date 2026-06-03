"""Variables y parches FortiLink sobre el baseline SOC v3."""

from __future__ import annotations

import os
import re
from pathlib import Path
from types import ModuleType
from urllib.parse import quote

from app.config import FortiGateConfig, authorization_header, load_env

_BACKEND_ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = _BACKEND_ROOT / "baseline_reports"
BACKUP_DIR = _BACKEND_ROOT / "baseline_backups"


def normalize_fortigate_host(host: str) -> str:
    h = (host or "").strip().rstrip("/")
    for prefix in ("https://", "http://"):
        if h.lower().startswith(prefix):
            h = h[len(prefix) :]
    return h


def with_vdom(path: str, vdom: str) -> str:
    sep = "&" if "?" in path else "?"
    return f"{path}{sep}vdom={quote(vdom, safe='')}"


def with_access_token(path: str, token: str) -> str:
    sep = "&" if "?" in path else "?"
    return f"{path}{sep}access_token={quote(token, safe='')}"


def fortigate_api_url(cfg: FortiGateConfig, endpoint: str) -> str:
    path = endpoint if endpoint.startswith("/") else f"/{endpoint}"
    path = with_vdom(path, cfg.vdom)
    if cfg.token_in_query and cfg.api_key:
        path = with_access_token(path, cfg.api_key)
    host = normalize_fortigate_host(cfg.host)
    return f"https://{host}{path}"


def session_headers(cfg: FortiGateConfig) -> dict[str, str]:
    headers = {"Accept": "application/json", "Content-Type": "application/json"}
    if not (cfg.token_in_query and cfg.api_key):
        headers["Authorization"] = authorization_header(cfg)
    return headers


def env_file_path() -> Path:
    return _BACKEND_ROOT / ".env.local"


def update_env_value(key: str, value: str) -> None:
    path = env_file_path()
    lines: list[str] = []
    if path.exists():
        lines = path.read_text(encoding="utf-8").splitlines()
    pattern = re.compile(rf"^{re.escape(key)}=")
    replaced = False
    new_lines: list[str] = []
    for line in lines:
        if pattern.match(line):
            new_lines.append(f"{key}={value}")
            replaced = True
        else:
            new_lines.append(line)
    if not replaced:
        new_lines.append(f"{key}={value}")
    path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    os.environ[key] = value


def get_fortilink_soc_settings() -> dict:
    load_env()
    return {
        "syslog_host": (
            (os.getenv("SOC_SYSLOG_HOST") or "").strip()
            or (os.getenv("SYSLOG_INGEST_HOST") or "").strip()
            or "32.192.27.94"
        ),
        "syslog_port": int((os.getenv("SOC_SYSLOG_PORT") or "514").strip() or "514"),
        "api_user": (os.getenv("FORTIGATE_API_USER") or "Dream").strip(),
        "trusthost_ip": (os.getenv("FORTILINK_BACKEND_PUBLIC_IP") or "34.231.132.86").strip(),
        "enable_web_filter": os.getenv("SOC_BASELINE_ENABLE_WEB_FILTER", "false").lower()
        in ("true", "1", "yes"),
        "radius_name": (os.getenv("FORTILINK_RADIUS_NAME") or "RDS_RADIUS").strip(),
        "radius_groups": {
            (os.getenv("FORTILINK_RADIUS_GROUP") or "FL_RADIUS_CP").strip(),
            (os.getenv("FORTILINK_LEGACY_CAPTIVE_GROUP") or "RDS_CAPTIVE_GROUP").strip(),
        },
    }


def patch_baseline_policies(baseline_policies: dict, settings: dict) -> None:
    for policy in baseline_policies.get("logging", []):
        if policy.get("id") != "L1":
            continue
        host = settings["syslog_host"]
        port = settings["syslog_port"]
        policy["name"] = f"Syslog hacia servidor SOC FortiLink ({host}:{port})"
        policy["payload"]["server"] = host
        policy["payload"]["port"] = port
        verification = policy.get("verification") or {}
        check = verification.get("check_fields") or {}
        check["server"] = host
        check["port"] = str(port)
        verification["check_fields"] = check
        policy["verification"] = verification

    if not settings["enable_web_filter"]:
        baseline_policies["web_blocking"] = []


def build_protected_objects(settings: dict) -> dict:
    return {
        "api-users": {settings["api_user"]},
        "accprofiles": {"api_full_access", "prof_admin", "super_admin"},
        "addrgrp": set(settings["radius_groups"]),
        "user.radius": {settings["radius_name"]},
    }


def apply_fortilink_patches(core_module: ModuleType) -> dict:
    settings = get_fortilink_soc_settings()
    patch_baseline_policies(core_module.BASELINE_POLICIES, settings)
    core_module.PROTECTED_OBJECTS = build_protected_objects(settings)
    core_module.VERSION = "3.0.0-fortilink"
    core_module.REPORT_DIR = REPORT_DIR
    core_module.BACKUP_DIR = BACKUP_DIR
    core_module.LOG_FILE = REPORT_DIR / f"baseline_{core_module.TIMESTAMP}.log"
    core_module.LAST_IP_FILE = _BACKEND_ROOT / ".soc_baseline_last_ip"
    core_module.FORTILINK_SETTINGS = settings
    if not settings["enable_web_filter"]:
        core_module.FortiGateClient.OUTBOUND_SOC_IDS = [101, 201, 202]
    return settings


def api_admin_username() -> str:
    return get_fortilink_soc_settings()["api_user"]


def fortigate_gui_url(host: str) -> str:
    return f"https://{normalize_fortigate_host(host)}"
