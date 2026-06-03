"""Cliente baseline que usa la misma autenticación que FortiLink-Dash-Backend."""

from __future__ import annotations

import datetime

import requests

from app.config import FortiGateConfig
from app.soc.fortigate_baseline_core import FortiGateClient
from app.soc.fortilink_baseline_env import fortigate_api_url, normalize_fortigate_host, session_headers


class FortiLinkBaselineClient(FortiGateClient):
    """FortiGateClient con host https, vdom y token en query según .env.local."""

    def __init__(self, cfg: FortiGateConfig):
        self.cfg = cfg
        self.host = normalize_fortigate_host(cfg.host)
        self.token = (cfg.api_key or "").strip()
        self.session = requests.Session()
        self.session.verify = cfg.verify_ssl
        self.session.headers = session_headers(cfg)
        self._log_entries: list[dict] = []
        self._applied_policies: list[dict] = []

    def _url(self, endpoint: str) -> str:
        return fortigate_api_url(self.cfg, endpoint)

    def _ts(self) -> str:
        return datetime.datetime.now().strftime("%H:%M:%S")
