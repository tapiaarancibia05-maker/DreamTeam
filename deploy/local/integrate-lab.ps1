# Integra stack lab: DB .112, syslog .111, backend .110, frontend .109
param(
    [string]$SshUser = "miguel",
    [string]$SshPassword = $env:FORTILINK_VM_PASSWORD
)

$ErrorActionPreference = "Stop"
if (-not $SshPassword) { $SshPassword = "Duoc.2025" }

$Repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$BackendEnv = Join-Path $Repo "FortiLink-Dash-Backend\.env.local"
$ApiKey = ""
if (Test-Path $BackendEnv) {
    foreach ($line in Get-Content $BackendEnv) {
        if ($line -match '^FORTIGATE_API_KEY=(.+)$') { $ApiKey = $Matches[1].Trim() }
    }
}

$hosts = @{
    "109" = "frontend"
    "110" = "backend"
    "111" = "syslog"
    "112" = "db"
}

function Invoke-Plink($ip, $cmd, [switch]$AllowFail) {
    $r = plink -ssh -pw $SshPassword -batch "${SshUser}@${ip}" $cmd 2>&1
    Write-Host $r
    if (-not $AllowFail -and $LASTEXITCODE -ne 0) { throw "Fallo en $ip" }
}

# Subir script
pscp -pw $SshPassword -batch (Join-Path $PSScriptRoot "integrate-lab.sh") "${SshUser}@192.168.1.110:/home/miguel/"
pscp -pw $SshPassword -batch (Join-Path $PSScriptRoot "integrate-lab.sh") "${SshUser}@192.168.1.109:/home/miguel/"
pscp -pw $SshPassword -batch (Join-Path $PSScriptRoot "integrate-lab.sh") "${SshUser}@192.168.1.111:/home/miguel/"
pscp -pw $SshPassword -batch (Join-Path $PSScriptRoot "integrate-lab.sh") "${SshUser}@192.168.1.112:/home/miguel/"

$esc = $SshPassword.Replace("'", "'\''")
$base = "export FORTILINK_SUDO_PASSWORD='$esc'; sed -i 's/\r$//' ~/integrate-lab.sh; chmod +x ~/integrate-lab.sh"

Write-Host "=== DB 112 ==="
Invoke-Plink "192.168.1.112" "$base; bash ~/integrate-lab.sh db"

Write-Host "=== Syslog 111 ==="
Invoke-Plink "192.168.1.111" "$base; bash ~/integrate-lab.sh syslog" -AllowFail

Write-Host "=== Backend 110 ==="
$fg = if ($ApiKey) { "export FORTIGATE_API_KEY='$($ApiKey.Replace("'","'\''"))';" } else { "" }
Invoke-Plink "192.168.1.110" "$base; $fg bash ~/integrate-lab.sh backend"

Write-Host "=== Frontend 109 ==="
Invoke-Plink "192.168.1.109" "$base; bash ~/integrate-lab.sh frontend"

Write-Host "`n=== Health desde PC ==="
try {
    $u = Invoke-RestMethod -Uri "http://192.168.1.110:8000/api/users" -TimeoutSec 15
    Write-Host "GET /api/users: OK ($($u.Count) usuarios)"
} catch { Write-Host "GET /api/users: $($_.Exception.Message)" }
try {
    $a = Invoke-RestMethod -Uri "http://192.168.1.110:8000/api/analytics/summary" -TimeoutSec 15
    Write-Host "GET /api/analytics/summary: OK"
} catch { Write-Host "GET /api/analytics/summary: $($_.Exception.Message)" }
try {
    $r = Invoke-WebRequest -Uri "http://192.168.1.109:9002/dashboard" -TimeoutSec 15 -UseBasicParsing
    Write-Host "Frontend dashboard: HTTP $($r.StatusCode)"
} catch { Write-Host "Frontend: $($_.Exception.Message)" }

Write-Host "`nDashboard: http://192.168.1.109:9002/dashboard"
Write-Host "API: http://192.168.1.110:8000"
