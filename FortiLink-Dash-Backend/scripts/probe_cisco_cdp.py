#!/usr/bin/env python3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.cisco_config import get_cisco_config
from app.config import load_env
from app.cisco_forti_jump import open_cisco_client

load_env()
cfg = get_cisco_config()
cmds = [
    "show cdp neighbors detail",
    "show cdp neighbors",
    "show mac address-table",
    "show interfaces description",
]
with open_cisco_client(cfg) as cli:
    for c in cmds:
        print("===", c, "===")
        print(cli.run(c, 2.0))
