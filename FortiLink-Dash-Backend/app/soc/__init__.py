"""Motor SOC FortiGate integrado en FortiLink Dash."""

from app.soc.bootstrap import install_fortilink_integration
from app.soc.client import FortiLinkBaselineClient
from app.soc.service import get_soc_client, soc_response

__all__ = [
    "FortiLinkBaselineClient",
    "get_soc_client",
    "install_fortilink_integration",
    "soc_response",
]
