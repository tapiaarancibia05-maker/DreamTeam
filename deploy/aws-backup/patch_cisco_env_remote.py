#!/usr/bin/env python3
"""Escribe variables Cisco/Forti en .env.local del backend EC2 (no commitear secretos)."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

try:
    import paramiko
except ImportError:
    sys.exit("pip install paramiko")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--region", default="us-east-1")
    parser.add_argument("--cisco-password", default=os.environ.get("CISCO_SSH_PASSWORD", "Duoc.2026"))
    parser.add_argument("--forti-user", default=os.environ.get("FORTIGATE_USERNAME", "admin"))
    parser.add_argument("--forti-password", default=os.environ.get("FORTIGATE_PASSWORD", "Duoc.2026"))
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    compute = json.loads((root / "created" / f"compute-{args.region}.json").read_text(encoding="utf-8-sig"))
    inst = compute["instances"]["fortilink-backend"]
    host, user, pem = inst["public_ip"], inst["ssh_user"], compute["key_pem"]

    pairs = [
        ("CISCO_TRANSPORT", "forti_ssh"),
        ("CISCO_LAN5_HOST", "192.168.50.10"),
        ("CISCO_SSH_USER", "fortilink"),
        ("CISCO_SSH_PASSWORD", args.cisco_password),
        ("CISCO_TELNET_PORT", "23"),
        ("CISCO_PROTECTED_PORTS", "Gi0/1"),
        ("CISCO_FORTI_JUMP_TIMEOUT", "45"),
        ("FORTIGATE_SSH_HOST", "fortidream.fortiddns.com"),
        ("FORTIGATE_SSH_PORT", "22"),
        ("FORTIGATE_USERNAME", args.forti_user),
        ("FORTIGATE_PASSWORD", args.forti_password),
    ]

    lines = [
        "#!/usr/bin/env bash",
        "set -euo pipefail",
        "cd ~/FortiLink-Dash-Backend",
        "touch .env.local",
        "chmod 600 .env.local",
        "ensure_kv() {",
        '  key="$1"; val="$2"',
        '  if grep -q "^${key}=" .env.local 2>/dev/null; then',
        '    sed -i "s|^${key}=.*|${key}=${val}|" .env.local',
        "  else",
        '    echo "${key}=${val}" >> .env.local',
        "  fi",
        "}",
    ]
    for key, val in pairs:
        safe = val.replace("\\", "\\\\").replace("|", "\\|").replace('"', '\\"')
        lines.append(f'ensure_kv "{key}" "{safe}"')
    lines.extend(
        [
            "grep -E '^CISCO_|^FORTIGATE_SSH|^FORTIGATE_USERNAME|^FORTIGATE_PASSWORD=' .env.local | cut -d= -f1",
            "sudo systemctl restart fortilink-backend",
            "sleep 2",
            "systemctl is-active fortilink-backend",
        ]
    )
    remote_sh = "\n".join(lines) + "\n"

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(host, username=user, key_filename=pem, timeout=30)
    stdin, stdout, stderr = client.exec_command("bash -s", timeout=90)
    stdin.write(remote_sh)
    stdin.channel.shutdown_write()
    out = stdout.read().decode(errors="replace")
    err = stderr.read().decode(errors="replace")
    code = stdout.channel.recv_exit_status()
    client.close()
    print(out)
    if err.strip():
        print(err, file=sys.stderr)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
