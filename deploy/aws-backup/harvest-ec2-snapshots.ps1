# Recolecta snapshot IMDS + appinfo de las 3 EC2 AWS v3.
param([string]$Region = "us-east-1")

$ErrorActionPreference = "Stop"
$Repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$Created = Join-Path $PSScriptRoot "created"
$compute = Get-Content (Join-Path $Created "compute-$Region.json") -Raw | ConvertFrom-Json
$pem = $compute.key_pem
$outDir = Join-Path $PSScriptRoot "snapshot-imds"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

$sshOpts = @("-i", $pem, "-o", "StrictHostKeyChecking=accept-new", "-o", "ConnectTimeout=30")
$stamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss UTC"

function Harvest([string]$Name, [string]$User, [string]$Ip, [string[]]$Scripts) {
    Write-Host "=== $Name ($User@$Ip) ===" -ForegroundColor Cyan
    foreach ($script in $Scripts) {
        $base = [IO.Path]::GetFileNameWithoutExtension($script)
        $out = Join-Path $outDir "$Name-$base.txt"
        if ($Name -eq "backend" -and $base -eq "remote-imds") { $out = Join-Path $outDir "backend.txt" }
        if ($Name -eq "frontend" -and $base -eq "remote-imds") { $out = Join-Path $outDir "frontend.txt" }
        if ($Name -eq "frontend" -and $base -eq "remote-appinfo") { $out = Join-Path $outDir "frontend-app.txt" }
        if ($Name -eq "syslog" -and $base -eq "remote-imds") { $out = Join-Path $outDir "syslog.txt" }
        if ($Name -eq "syslog" -and $base -eq "remote-appinfo") { $out = Join-Path $outDir "syslog-app.txt" }
        if ($Name -eq "backend" -and $base -eq "remote-appinfo") { $out = Join-Path $outDir "backend-app.txt" }
        if ($Name -eq "backend" -and $base -eq "remote-rds") { $out = Join-Path $outDir "backend-rds.txt" }
        $local = Join-Path $PSScriptRoot $script
        $header = "# FortiLink backup - $Name - $script`n# harvested: $stamp`n# host: ${User}@${Ip}`n`n"
        $remote = "/tmp/fortilink-$base.sh"
        & scp @sshOpts $local "${User}@${Ip}:$remote"
        if ($LASTEXITCODE -ne 0) { throw "SCP fallo: $Name $script" }
        $body = & ssh @sshOpts "${User}@${Ip}" "sed -i 's/\r$//' $remote && bash $remote" 2>&1
        $text = $header + ($body | Out-String).TrimEnd()
        [IO.File]::WriteAllText($out, $text, (New-Object System.Text.UTF8Encoding $false))
        Write-Host "  OK -> $(Split-Path $out -Leaf)" -ForegroundColor Green
    }
}

$be = $compute.instances.'fortilink-backend'
$fe = $compute.instances.'fortilink-frontend'
$sl = $compute.instances.'fortilink-syslog'

Harvest "backend" $be.ssh_user $be.public_ip @("remote-imds.sh", "remote-appinfo.sh", "remote-rds.sh")
Harvest "frontend" $fe.ssh_user $fe.public_ip @("remote-imds.sh", "remote-appinfo.sh")
Harvest "syslog" $sl.ssh_user $sl.public_ip @("remote-imds.sh", "remote-appinfo.sh")

Write-Host "`nSnapshots en: $outDir" -ForegroundColor Cyan
