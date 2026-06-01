# Reinicia servicios lab y valida conectividad
param([string]$SshPassword = $(if ($env:FORTILINK_VM_PASSWORD) { $env:FORTILINK_VM_PASSWORD } else { "Duoc.2025" }))

$ErrorActionPreference = "Continue"
$Repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$esc = $SshPassword.Replace("'", "'\''")
$prep = "export FORTILINK_SUDO_PASSWORD='$esc'; export FORTILINK_LAB_DB_PASS='FortiLink_Lab_2025!';"

function Invoke-VM($ip, $role) {
    Write-Host "`n========== $ip ($role) ==========" -ForegroundColor Cyan
    plink -ssh -pw $SshPassword -batch "miguel@${ip}" "sed -i 's/\r$//' ~/restart-and-verify-lab.sh; chmod +x ~/restart-and-verify-lab.sh; export FORTILINK_SUDO_PASSWORD='$esc'; export FORTILINK_LAB_DB_PASS='FortiLink_Lab_2025!'; bash ~/restart-and-verify-lab.sh $role" 2>&1 | ForEach-Object { Write-Host $_ }
}

# Subir script a todas las VMs
$sh = Join-Path $PSScriptRoot "restart-and-verify-lab.sh"
foreach ($ip in @("109","110","111","112")) {
    pscp -pw $SshPassword -batch $sh "miguel@192.168.1.${ip}:/home/miguel/" 2>&1 | Out-Null
}

Write-Host "`n### FASE 1: REINICIO DE SERVICIOS ###" -ForegroundColor Yellow
Invoke-VM "192.168.1.112" "db"
Invoke-VM "192.168.1.111" "syslog"
Invoke-VM "192.168.1.110" "backend"
Invoke-VM "192.168.1.109" "frontend"

Start-Sleep -Seconds 5

Write-Host "`n### FASE 2: CONECTIVIDAD DE RED ###" -ForegroundColor Yellow
$targets = @(
    @{ Name = "Frontend SSH"; Host = "192.168.1.109"; Port = 22 },
    @{ Name = "Backend SSH"; Host = "192.168.1.110"; Port = 22 },
    @{ Name = "Syslog SSH"; Host = "192.168.1.111"; Port = 22 },
    @{ Name = "DB SSH"; Host = "192.168.1.112"; Port = 22 },
    @{ Name = "Backend API"; Host = "192.168.1.110"; Port = 8000 },
    @{ Name = "Frontend UI"; Host = "192.168.1.109"; Port = 9002 },
    @{ Name = "MariaDB"; Host = "192.168.1.112"; Port = 3306 },
    @{ Name = "Syslog UDP"; Host = "192.168.1.111"; Port = 514 },
    @{ Name = "Syslog TLS"; Host = "192.168.1.111"; Port = 6514 }
)
foreach ($t in $targets) {
    $r = Test-NetConnection -ComputerName $t.Host -Port $t.Port -WarningAction SilentlyContinue
    $st = if ($r.TcpTestSucceeded) { "OK" } else { "FAIL" }
    Write-Host ("{0,-16} {1}:{2} -> {3}" -f $t.Name, $t.Host, $t.Port, $st)
}

Write-Host "`n### FASE 3: VALIDACION API Y UI ###" -ForegroundColor Yellow
$checks = @(
    @{ Label = "GET /api/users"; Uri = "http://192.168.1.110:8000/api/users" },
    @{ Label = "GET /api/analytics/summary"; Uri = "http://192.168.1.110:8000/api/analytics/summary" },
    @{ Label = "GET /api/fortigate/health"; Uri = "http://192.168.1.110:8000/api/fortigate/health" },
    @{ Label = "Frontend /dashboard"; Uri = "http://192.168.1.109:9002/dashboard" }
)
foreach ($c in $checks) {
    try {
        if ($c.Uri -match "/dashboard") {
            $r = Invoke-WebRequest -Uri $c.Uri -TimeoutSec 20 -UseBasicParsing
            Write-Host ("{0} -> HTTP {1}" -f $c.Label, $r.StatusCode) -ForegroundColor Green
        } else {
            $j = Invoke-RestMethod -Uri $c.Uri -TimeoutSec 20
            $extra = ""
            if ($c.Label -match "users") { $extra = " ($($j.users.Count) usuarios)" }
            if ($c.Label -match "analytics") { $extra = " ($($j.sessions) sesiones)" }
            if ($c.Label -match "health") { $extra = " (reachable=$($j.reachable))" }
            Write-Host ("{0} -> OK{1}" -f $c.Label, $extra) -ForegroundColor Green
        }
    } catch {
        Write-Host ("{0} -> FAIL: {1}" -f $c.Label, $_.Exception.Message) -ForegroundColor Red
    }
}

Write-Host "`n### FASE 4: CRUCE ENTRE VMs (backend/syslog -> DB) ###" -ForegroundColor Yellow
$mq = "mysql -h 192.168.1.112 -u fortilink -pFortiLink_Lab_2025! logs_seguridad -e 'SELECT COUNT(*) AS c FROM users;' 2>&1 | tail -1"
Write-Host "--- backend .110 -> .112 ---"
plink -ssh -pw $SshPassword -batch miguel@192.168.1.110 $mq 2>&1
Write-Host "--- syslog .111 -> .112 ---"
plink -ssh -pw $SshPassword -batch miguel@192.168.1.111 $mq 2>&1

Write-Host "`nDashboard: http://192.168.1.109:9002/dashboard" -ForegroundColor Cyan
