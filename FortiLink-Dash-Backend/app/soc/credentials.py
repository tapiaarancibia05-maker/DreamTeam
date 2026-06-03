"""Credenciales baseline desde .env.local del backend."""

from __future__ import annotations

import sys

from app.config import FortiGateConfig, get_fortigate_config, load_env
from app.soc.fortilink_baseline_env import api_admin_username, env_file_path

try:
    from colorama import Fore
except ImportError:

    class Fore:
        RED = YELLOW = CYAN = WHITE = ""


def load_credentials() -> FortiGateConfig:
    """Carga configuración FortiGate; termina el proceso si falta."""
    load_env()
    cfg = get_fortigate_config()
    if not cfg or not cfg.api_key:
        print(Fore.RED + "ERROR: Credenciales no configuradas.")
        print(f"  Edite: {env_file_path()}")
        print(Fore.YELLOW + "    FORTIGATE_HOST=fortidream.fortiddns.com:8443")
        print(Fore.YELLOW + "    FORTIGATE_API_KEY=<token usuario Dream>")
        print(Fore.YELLOW + "    FORTIGATE_TOKEN_IN_QUERY=true")
        print(Fore.CYAN + f"  FortiGate GUI → Administrators → {api_admin_username()} → API Key")
        sys.exit(1)
    return cfg
