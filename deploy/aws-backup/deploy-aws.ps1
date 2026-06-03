# Despliega FortiLink en EC2 AWS (usa created/compute-*.json y secrets.local.json)
param(
    [string]$Profile = "cristian",
    [string]$Region = "us-east-1"
)

$ErrorActionPreference = "Stop"
$Repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$Created = Join-Path $PSScriptRoot "created"
$computePath = Join-Path $Created "compute-$Region.json"
$secretsPath = Join-Path $Created "secrets.local.json"
if (-not (Test-Path $computePath)) { throw "Falta $computePath" }
if (-not (Test-Path $secretsPath)) { throw "Falta $secretsPath" }
$compute = Get-Content $computePath -Raw | ConvertFrom-Json
$secrets = Get-Content $secretsPath -Raw | ConvertFrom-Json
$pem = $compute.key_pem
if (-not (Test-Path $pem)) { throw "Falta PEM: $pem" }

$backendIp = $compute.instances.'fortilink-backend'.public_ip
$frontendIp = $compute.instances.'fortilink-frontend'.public_ip
$syslogIp = $compute.instances.'fortilink-syslog'.public_ip
$backendUser = $compute.instances.'fortilink-backend'.ssh_user
$frontendUser = $compute.instances.'fortilink-frontend'.ssh_user
$syslogUser = $compute.instances.'fortilink-syslog'.ssh_user

$fgKey = ""
$fgHost = "fortidream.fortiddns.com:443"
$localEnv = Join-Path $Repo "FortiLink-Dash-Backend\.env.local"
if (Test-Path $localEnv) {
    foreach ($line in Get-Content $localEnv) {
        if ($line -match '^FORTIGATE_API_KEY=(.+)$') { $fgKey = $Matches[1].Trim() }
        if ($line -match '^FORTIGATE_HOST=(.+)$') { $fgHost = $Matches[1].Trim() }
    }
}

$staging = Join-Path $env:TEMP "fortilink-aws-staging"
$archiveB = Join-Path $env:TEMP "fortilink-lab-backend.tar.gz"
$archiveF = Join-Path $env:TEMP "fortilink-lab-frontend.tar.gz"
if (Test-Path $staging) { Remove-Item $staging -Recurse -Force }
New-Item -ItemType Directory -Path $staging | Out-Null
robocopy (Join-Path $Repo "FortiLink-Dash-Backend") (Join-Path $staging "FortiLink-Dash-Backend") /E /XD .venv node_modules __pycache__ .git /XF .env.local *.pyc /NFL /NDL /NJH /NJS | Out-Null
robocopy (Join-Path $Repo "FortiLink-Dash-Frontend") (Join-Path $staging "FortiLink-Dash-Frontend") /E /XD node_modules .next __pycache__ .git /XF .env.local /NFL /NDL /NJH /NJS | Out-Null
robocopy (Join-Path $Repo "deploy") (Join-Path $staging "deploy") /E /NFL /NDL /NJH /NJS | Out-Null
Get-ChildItem (Join-Path $staging "deploy\local\*.sh") | ForEach-Object {
    $t = [IO.File]::ReadAllText($_.FullName).Replace("`r`n", "`n").Replace("`r", "`n")
    [IO.File]::WriteAllText($_.FullName, $t, (New-Object System.Text.UTF8Encoding $false))
}
tar -czf $archiveB -C $staging FortiLink-Dash-Backend deploy
tar -czf $archiveF -C $staging FortiLink-Dash-Frontend deploy

$sshOpts = @("-i", $pem, "-o", "StrictHostKeyChecking=accept-new", "-o", "ConnectTimeout=30")
function Invoke-Ssh([string]$User, [string]$HostAddr, [string]$Cmd) {
    & ssh @sshOpts "${User}@${HostAddr}" $Cmd
    if ($LASTEXITCODE -ne 0) { throw "SSH failed on ${User}@${HostAddr}" }
}
function Send-Scp([string]$User, [string]$HostAddr, [string]$Local, [string]$Remote) {
    & scp @sshOpts $Local "${User}@${HostAddr}:${Remote}"
    if ($LASTEXITCODE -ne 0) { throw "SCP failed" }
}

$dbPass = $secrets.db_master_password
$dbHost = $secrets.rds_endpoint
$frontUrl = "http://${frontendIp}:3000"
$apiUrl = "http://${backendIp}:8000"

Write-Host "=== Bootstrap backend $backendIp ==="
Send-Scp $backendUser $backendIp (Join-Path $Repo "deploy\local\bootstrap-ubuntu-aws.sh") "/tmp/bootstrap.sh"
Invoke-Ssh $backendUser $backendIp "sed -i 's/\r$//' /tmp/bootstrap.sh && bash /tmp/bootstrap.sh"

Write-Host "=== Deploy backend ==="
Invoke-Ssh $backendUser $backendIp "rm -rf ~/FortiLink-Dash-Backend ~/deploy; mkdir -p ~"
Send-Scp $backendUser $backendIp $archiveB "~/fortilink-lab-backend.tar.gz"
$envB = "export DB_HOST='$dbHost' DB_PASSWORD='$($dbPass -replace "'","'\\''")' DB_USER=admin DB_NAME=logs_seguridad FORTIGATE_HOST='$fgHost' FORTIGATE_API_KEY='$($fgKey -replace "'","'\\''")' FRONTEND_PUBLIC_URL='$frontUrl'"
Invoke-Ssh $backendUser $backendIp "$envB; tar -xzf ~/fortilink-lab-backend.tar.gz -C ~; find ~/deploy/local -name '*.sh' -exec sed -i 's/\r$//' {} +; bash ~/deploy/local/setup-backend-aws.sh"

Write-Host "=== Bootstrap frontend $frontendIp ==="
Send-Scp $frontendUser $frontendIp (Join-Path $Repo "deploy\local\bootstrap-ubuntu-aws.sh") "/tmp/bootstrap.sh"
Invoke-Ssh $frontendUser $frontendIp "sed -i 's/\r$//' /tmp/bootstrap.sh && bash /tmp/bootstrap.sh"

Write-Host "=== Deploy frontend (build ~3-5 min) ==="
Invoke-Ssh $frontendUser $frontendIp "rm -rf ~/FortiLink-Dash-Frontend ~/deploy; mkdir -p ~"
Send-Scp $frontendUser $frontendIp $archiveF "~/fortilink-lab-frontend.tar.gz"
Invoke-Ssh $frontendUser $frontendIp "export NEXT_PUBLIC_API_URL='$apiUrl'; tar -xzf ~/fortilink-lab-frontend.tar.gz -C ~; find ~/deploy/local -name '*.sh' -exec sed -i 's/\r$//' {} +; bash ~/deploy/local/setup-frontend-aws.sh"

Write-Host "=== Deploy syslog $syslogIp ==="
Invoke-Ssh $syslogUser $syslogIp "rm -rf ~/FortiLink-Dash-Backend ~/deploy; mkdir -p ~"
Send-Scp $syslogUser $syslogIp $archiveB "~/fortilink-lab-backend.tar.gz"
$envS = "export DB_HOST='$dbHost' DB_PASSWORD='$($dbPass -replace "'","'\\''")' DB_USER=admin DB_NAME=logs_seguridad"
Invoke-Ssh $syslogUser $syslogIp "$envS; tar -xzf ~/fortilink-lab-backend.tar.gz -C ~; find ~/deploy/local -name '*.sh' -exec sed -i 's/\r$//' {} +; bash ~/deploy/local/setup-syslog-aws.sh"

Write-Host ""
Write-Host "Listo:"
Write-Host "  Dashboard: http://${frontendIp}:3000/dashboard"
Write-Host "  API:       http://${backendIp}:8000/docs"
Write-Host "  Syslog:    ${syslogIp}:514/udp"
Write-Host "  FortiGate: syslog -> $syslogIp | RADIUS -> $backendIp"
