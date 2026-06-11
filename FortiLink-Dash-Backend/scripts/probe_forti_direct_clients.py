#!/usr/bin/env python3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.config import get_fortigate_config, load_env
from app.fortigate_client import fortigate_json
from app.fortigate_mappers import as_results_list, scalar_text
from app.forti_lan_clients import build_forti_direct_lan_clients
load_env()
cfg = get_fortigate_config()
ok_c, _, cmdb_data, _ = fortigate_json(cfg, "GET", "/api/v2/cmdb/system/interface")
ok_m, _, mon_data, _ = fortigate_json(cfg, "GET", "/api/v2/monitor/system/interface")
from app.fortigate_mappers import merge_interfaces

interfaces = merge_interfaces(as_results_list(cmdb_data), as_results_list(mon_data) if ok_m else [])
details_by_interface = {}
ok_u, _, users_data, _ = fortigate_json(cfg, "GET", "/api/v2/monitor/user/device/select")
for user in as_results_list(users_data) if ok_u else []:
    iface = scalar_text(user.get("interface"))
    if not iface:
        continue
    details_by_interface.setdefault(iface, []).append(
        {
            "hostname": scalar_text(user.get("host")) or scalar_text(user.get("hostname")),
            "ip": scalar_text(user.get("addr")) or scalar_text(user.get("ip")),
            "mac": scalar_text(user.get("mac")),
            "osVersion": " ".join(
                x for x in [scalar_text(user.get("os")), scalar_text(user.get("software_version"))] if x
            ),
            "source": "device-monitor",
            "lastSeenSeconds": int(user.get("last_seen")) if user.get("last_seen") is not None else None,
        }
    )

clients = build_forti_direct_lan_clients(interfaces, details_by_interface)
print("=== Forti directLanClients (sin duplicar PCs del switch) ===")
for c in clients:
    print(c["port"], c["device"], c["mac"], c["ip"], c["status"])
