# Actualiza variables Cisco + salto Forti en EC2 backend (.env.local). No commitear secretos.
param(
    [string]$Region = "us-east-1",
    [string]$CiscoPassword = $env:CISCO_SSH_PASSWORD,
    [string]$FortiSshUser = $(if ($env:FORTIGATE_USERNAME) { $env:FORTIGATE_USERNAME } else { "admin" }),
    [string]$FortiSshPassword = $env:FORTIGATE_PASSWORD
)

$ErrorActionPreference = "Stop"
$Repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$computePath = Join-Path $PSScriptRoot "created\compute-$Region.json"
$compute = Get-Content $computePath -Raw | ConvertFrom-Json
$pem = $compute.key_pem
$backendIp = $compute.instances.'fortilink-backend'.public_ip
$backendUser = $compute.instances.'fortilink-backend'.ssh_user

if (-not $CiscoPassword) { $CiscoPassword = "Duoc.2026" }
if (-not $FortiSshPassword) { $FortiSshPassword = "Duoc.2026" }

$py = @"
import os, sys, base64
import paramiko

host = "$backendIp"
user = "$backendUser"
pem = r"$($pem -replace '\\','\\')"
cisco_pwd = base64.b64decode("$([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($CiscoPassword)))").decode()
forti_user = base64.b64decode("$([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($FortiSshUser)))").decode()
forti_pwd = base64.b64decode("$([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($FortiSshPassword)))").decode()

pairs = [
    ("CISCO_TRANSPORT", "forti_ssh"),
    ("CISCO_LAN5_HOST", "192.168.50.10"),
    ("CISCO_SSH_USER", "fortilink"),
    ("CISCO_SSH_PASSWORD", cisco_pwd),
    ("CISCO_TELNET_PORT", "23"),
    ("CISCO_PROTECTED_PORTS", "Gi0/1"),
    ("CISCO_FORTI_JUMP_TIMEOUT", "45"),
    ("FORTIGATE_SSH_HOST", "fortidream.fortiddns.com"),
    ("FORTIGATE_SSH_PORT", "22"),
    ("FORTIGATE_USERNAME", forti_user),
    ("FORTIGATE_PASSWORD", forti_pwd),
]

def esc(v):
    return v.replace("\\\\", "\\\\\\\\").replace("|", "\\\\|").replace("&", "\\\\&")

script = '''cd ~/FortiLink-Dash-Backend || exit 1
touch .env.local
chmod 600 .env.local
ensure_kv() {
  key="\$1"; val="\$2"
  if grep -q "^\${key}=" .env.local 2>/dev/null; then
    sed -i "s|^\${key}=.*|\${key}=\${val}|" .env.local
  else
    echo "\${key}=\${val}" >> .env.local
  fi
}
'''
for k, v in pairs:
    script += f'ensure_kv {k} "{esc(v)}"\n'
script += "sudo systemctl restart fortilink-backend\nsleep 2\nsystemctl is-active fortilink-backend\n"

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(host, username=user, key_filename=pem, timeout=30)
stdin, stdout, stderr = client.exec_command("bash -s", timeout=60)
stdin.write(script)
stdin.channel.shutdown_write()
out = stdout.read().decode(errors="replace")
err = stderr.read().decode(errors="replace")
code = stdout.channel.recv_exit_status()
client.close()
print(out)
if err.strip():
    print(err, file=sys.stderr)
sys.exit(code)
"@

$tmp = Join-Path $env:TEMP "patch-cisco-env-ec2.py"
Set-Content -Path $tmp -Value $py -Encoding UTF8
python $tmp
if ($LASTEXITCODE -ne 0) { throw "patch env fallo" }
Remove-Item $tmp -Force
Write-Host "OK variables Cisco/Forti en $backendUser@${backendIp}"
