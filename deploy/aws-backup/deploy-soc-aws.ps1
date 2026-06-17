# Despliega modulo SOC (app/soc + router) al backend AWS v3 sin redeploy completo.
param(
    [string]$Region = "us-east-1"
)

$ErrorActionPreference = "Stop"
$Repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$Created = Join-Path $PSScriptRoot "created"
$computePath = Join-Path $Created "compute-$Region.json"
if (-not (Test-Path $computePath)) { throw "Falta $computePath. Ejecute create-compute-minimal.ps1 antes." }

$compute = Get-Content $computePath -Raw | ConvertFrom-Json
$pem = $compute.key_pem
if (-not (Test-Path $pem)) { throw "Falta PEM: $pem" }

$backendIp = $compute.instances.'fortilink-backend'.public_ip
$backendUser = $compute.instances.'fortilink-backend'.ssh_user
$syslogIp = $compute.instances.'fortilink-syslog'.public_ip

$staging = Join-Path $env:TEMP "fortilink-soc-staging"
$archive = Join-Path $env:TEMP "fortilink-soc-patch.tar.gz"
if (Test-Path $staging) { Remove-Item $staging -Recurse -Force }
New-Item -ItemType Directory -Path $staging | Out-Null

$backendSrc = Join-Path $Repo "FortiLink-Dash-Backend"
$backendDst = Join-Path $staging "FortiLink-Dash-Backend"
New-Item -ItemType Directory -Path $backendDst | Out-Null

# Archivos minimos para SOC + dependencias
$paths = @(
    "app\main.py",
    "app\cisco_config.py",
    "app\cisco_client.py",
    "app\cisco_forti_jump.py",
    "app\cisco_identity.py",
    "app\cisco_relay_client.py",
    "app\forti_lan_clients.py",
    "app\routers\cisco.py",
    "app\routers\fortigate.py",
    "app\routers\analytics.py",
    "app\permissions.py",
    "app\config.py",
    "app\auth.py",
    "app\routers\auth.py",
    "app\permissions.py",
    "app\db.py",
    "app\fortigate_client.py",
    "app\routers\soc.py",
    "app\blocked_devices_store.py",
    "app\security_alerts_store.py",
    "app\soc\alert_evaluator.py",
    "app\soc\block_registry.py",
    "app\soc\__init__.py",
    "app\soc\bootstrap.py",
    "app\soc\client.py",
    "app\soc\credentials.py",
    "app\soc\fortilink_baseline_env.py",
    "app\soc\fortigate_baseline_core.py",
    "app\soc\service.py",
    "requirements.txt",
    "scripts\fortigate_baseline.py",
    "scripts\run_aws_smoke.py",
    "scripts\run_aws_full_test.py",
    "scripts\migrate_blocked_devices.py",
    "scripts\migrate_security_alerts.py",
    "scripts\evaluate_security_alerts.py",
    "scripts\fortilink-security-alerts.service",
    "scripts\fortilink-security-alerts.timer",
    "scripts\run_security_alerts_e2e.py",
    "scripts\seed_test_security_alert.py",
    "scripts\seed_profesor_alert.py",
    "scripts\resolve_open_security_alerts.py",
    "scripts\verify_captive_all_lans.py",
    "scripts\test_cisco_forti_jump.py",
    "scripts\diagnose_cisco_forti_path.py",
    "scripts\probe_cisco_enriched.py",
    "scripts\probe_forti_direct_clients.py",
    "scripts\enable_aws_ssh_for_cisco_jump.py",
    ".env.aws.example"
)
foreach ($rel in $paths) {
    $src = Join-Path $backendSrc $rel
    if (-not (Test-Path $src)) { throw "Falta en repo: $rel" }
    $dst = Join-Path $backendDst $rel
    $dir = Split-Path $dst -Parent
    if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
    Copy-Item $src $dst -Force
}

tar -czf $archive -C $staging FortiLink-Dash-Backend
if (-not (Test-Path $archive)) { throw "No se creo $archive" }

$sshOpts = @("-i", $pem, "-o", "StrictHostKeyChecking=accept-new", "-o", "ConnectTimeout=30")
function Invoke-Ssh([string]$Cmd) {
    & ssh @sshOpts "${backendUser}@${backendIp}" $Cmd
    if ($LASTEXITCODE -ne 0) { throw "SSH fallo: $Cmd" }
}
function Send-Scp([string]$Local, [string]$Remote) {
    & scp @sshOpts $Local "${backendUser}@${backendIp}:${Remote}"
    if ($LASTEXITCODE -ne 0) { throw "SCP fallo -> $Remote" }
}

Write-Host "=== Deploy SOC -> $backendUser@${backendIp} ==="
Send-Scp $archive "~/fortilink-soc-patch.tar.gz"

$localSh = Join-Path $Repo "deploy\local\deploy-soc-remote.sh"
Send-Scp $localSh "~/deploy-soc-remote.sh"
$timerSh = Join-Path $Repo "deploy\local\setup-security-alerts-timer.sh"
Send-Scp $timerSh "~/deploy/local/setup-security-alerts-timer.sh"
Invoke-Ssh "sed -i 's/\r$//' ~/deploy-soc-remote.sh && chmod +x ~/deploy-soc-remote.sh && SOC_SYSLOG_IP='$syslogIp' FORTILINK_BACKEND_PUBLIC_IP='$backendIp' bash ~/deploy-soc-remote.sh"

Write-Host ""
Write-Host "Verificacion desde Internet:"
Write-Host "  curl -s http://${backendIp}:8000/openapi.json | grep soc"
Write-Host "  python FortiLink-Dash-Backend/scripts/run_aws_smoke.py"
Write-Host "Listo."
