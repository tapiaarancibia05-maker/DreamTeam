"""Registra el baseline en el runtime FortiLink (CLI + API)."""

from __future__ import annotations

from types import ModuleType

from app.soc.client import FortiLinkBaselineClient
from app.soc.credentials import load_credentials
from app.soc.fortilink_baseline_env import (
    api_admin_username,
    apply_fortilink_patches,
    fortigate_gui_url,
    update_env_value,
)

_INSTALLED = False


def install_fortilink_integration(core_module: ModuleType) -> None:
    global _INSTALLED
    apply_fortilink_patches(core_module)
    core_module.FortiGateClient = FortiLinkBaselineClient
    core_module.load_credentials = load_credentials
    core_module.update_env_value = update_env_value
    _INSTALLED = True


def ensure_installed() -> ModuleType:
    from app.soc import fortigate_baseline_core as core

    if not _INSTALLED:
        install_fortilink_integration(core)
    return core


def trusthost_ip_hint() -> str:
    import os

    from app.soc.fortigate_baseline_core import FORTILINK_SETTINGS, get_public_ip

    forced = (os.getenv("SOC_BASELINE_TRUSTHOST_IP") or "").strip()
    if forced:
        return forced
    if FORTILINK_SETTINGS.get("trusthost_ip"):
        return FORTILINK_SETTINGS["trusthost_ip"]
    return get_public_ip()
