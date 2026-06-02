# Tras encender la VM MariaDB (.112), crea tabla dashboard_users y usuario admin.
param(
    [string]$SshUser = "miguel",
    [string]$SshPassword = $env:FORTILINK_VM_PASSWORD,
    [string]$DbHost = "192.168.1.112",
    [int]$MaxWaitSec = 180
)

$ErrorActionPreference = "Stop"
if (-not $SshPassword) { $SshPassword = "Duoc.2025" }

Write-Host "Esperando MySQL en ${DbHost}:3306 (max ${MaxWaitSec}s)..."
$deadline = (Get-Date).AddSeconds($MaxWaitSec)
$ready = $false
while ((Get-Date) -lt $deadline) {
    $t = Test-NetConnection -ComputerName $DbHost -Port 3306 -WarningAction SilentlyContinue
    if ($t.TcpTestSucceeded) {
        $ready = $true
        break
    }
    Start-Sleep -Seconds 5
}

if (-not $ready) {
    Write-Host "ERROR: MariaDB no responde en ${DbHost}:3306"
    Write-Host "Encienda la VM 192.168.1.112 en VirtualBox y ejecute:"
    Write-Host "  sudo systemctl start mariadb"
    exit 1
}

Write-Host "MySQL disponible. Ejecutando seed en backend .110..."
$esc = $SshPassword.Replace("'", "'\''")
$cmd = "cd ~/FortiLink-Dash-Backend && . .venv/bin/activate && pip install -q bcrypt PyJWT && python3 scripts/seed_dashboard_admin.py && echo '$esc' | sudo -S systemctl restart fortilink-backend"
plink -ssh -pw $SshPassword -batch "${SshUser}@192.168.1.110" $cmd

Write-Host "`nListo. Login: http://192.168.1.109:9002/login"
Write-Host "  usuario: admin"
Write-Host "  password: FortiLink_Admin_2026!"
