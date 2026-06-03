# Despliega FortiLink-Dash-Frontend en EC2 AWS (build local + .next en servidor).
param(
    [string]$Region = "us-east-1"
)

$ErrorActionPreference = "Stop"
$Repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$Created = Join-Path $PSScriptRoot "created"
$computePath = Join-Path $Created "compute-$Region.json"
if (-not (Test-Path $computePath)) { throw "Falta $computePath" }
$compute = Get-Content $computePath -Raw | ConvertFrom-Json
$pem = $compute.key_pem
if (-not (Test-Path $pem)) { throw "Falta PEM: $pem" }

$frontendIp = $compute.instances.'fortilink-frontend'.public_ip
$backendIp = $compute.instances.'fortilink-backend'.public_ip
$frontendUser = $compute.instances.'fortilink-frontend'.ssh_user
$apiUrl = "http://${backendIp}:8000"
$frontDir = Join-Path $Repo "FortiLink-Dash-Frontend"

Write-Host "=== Build local Next.js ==="
Push-Location $frontDir
$env:NEXT_PUBLIC_API_URL = $apiUrl
$env:NODE_ENV = "production"
Remove-Item -Recurse -Force .next -ErrorAction SilentlyContinue
npx next build
if ($LASTEXITCODE -ne 0) { throw "next build fallo" }
Pop-Location

$staging = Join-Path $env:TEMP "fortilink-frontend-staging"
$archiveF = Join-Path $env:TEMP "fortilink-lab-frontend.tar.gz"
if (Test-Path $staging) { Remove-Item $staging -Recurse -Force }
New-Item -ItemType Directory -Path $staging | Out-Null
robocopy $frontDir (Join-Path $staging "FortiLink-Dash-Frontend") /E /XD node_modules __pycache__ .git /XF .env.local /NFL /NDL /NJH /NJS | Out-Null
robocopy (Join-Path $Repo "deploy") (Join-Path $staging "deploy") /E /NFL /NDL /NJH /NJS | Out-Null
Get-ChildItem (Join-Path $staging "deploy\local\*.sh") | ForEach-Object {
    $t = [IO.File]::ReadAllText($_.FullName).Replace("`r`n", "`n").Replace("`r", "`n")
    [IO.File]::WriteAllText($_.FullName, $t, (New-Object System.Text.UTF8Encoding $false))
}
tar -czf $archiveF -C $staging FortiLink-Dash-Frontend deploy
if (-not (Test-Path $archiveF)) { throw "No se creo $archiveF" }

$sshOpts = @("-i", $pem, "-o", "StrictHostKeyChecking=accept-new", "-o", "ConnectTimeout=30")
function Invoke-Ssh([string]$Cmd) {
    & ssh @sshOpts "${frontendUser}@${frontendIp}" $Cmd
    if ($LASTEXITCODE -ne 0) { throw "SSH fallo: $Cmd" }
}
function Send-Scp([string]$Local, [string]$Remote) {
    & scp @sshOpts $Local "${frontendUser}@${frontendIp}:${Remote}"
    if ($LASTEXITCODE -ne 0) { throw "SCP fallo -> $Remote" }
}

Write-Host "=== Deploy frontend -> $frontendUser@${frontendIp} (API $apiUrl) ==="
Invoke-Ssh "rm -rf ~/FortiLink-Dash-Frontend ~/deploy; mkdir -p ~"
Send-Scp $archiveF "~/fortilink-lab-frontend.tar.gz"
Invoke-Ssh "export NEXT_PUBLIC_API_URL='$apiUrl' && tar -xzf ~/fortilink-lab-frontend.tar.gz -C `$HOME && find ~/deploy/local -name '*.sh' | while read f; do sed -i 's/\r`$//' `"`$f; done"
Invoke-Ssh "test -f /swapfile || (sudo fallocate -l 2G /swapfile 2>/dev/null || sudo dd if=/dev/zero of=/swapfile bs=1M count=2048) && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile || true"
Invoke-Ssh "export NEXT_PUBLIC_API_URL='$apiUrl' && bash ~/deploy/local/setup-frontend-aws-prebuilt.sh"

Write-Host ""
Write-Host "Dashboard SOC: http://${frontendIp}:3000/dashboard/soc/compliance"
Write-Host "Listo."
