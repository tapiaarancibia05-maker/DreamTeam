# Limpia VMs locales y despliega codigo actual del repo (respaldo AWS en GitHub).
# Uso: $env:FORTILINK_VM_PASSWORD = 'Duoc.2025'; .\deploy\local\deploy-lab-from-github.ps1

param(
    [SecureString]$SshPassword,
    [string]$BackendHost = "192.168.1.110",
    [string]$FrontendHost = "192.168.1.109",
    [string]$SshUser = "miguel"
)

$ErrorActionPreference = "Stop"
Import-Module Posh-SSH -ErrorAction Stop

$Repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$Staging = Join-Path $env:TEMP "fortilink-lab-staging"
$ArchiveBackend = Join-Path $env:TEMP "fortilink-lab-backend.tar.gz"
$ArchiveFrontend = Join-Path $env:TEMP "fortilink-lab-frontend.tar.gz"

$plainPassword = $env:FORTILINK_VM_PASSWORD
if ($SshPassword) {
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($SshPassword)
    try { $plainPassword = [Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
}
if (-not $plainPassword) { throw "Defina FORTILINK_VM_PASSWORD" }
$SshPassword = ConvertTo-SecureString $plainPassword -AsPlainText -Force

function New-Tarballs {
    if (Test-Path $Staging) { Remove-Item $Staging -Recurse -Force }
    New-Item -ItemType Directory -Path $Staging | Out-Null
    robocopy (Join-Path $Repo "FortiLink-Dash-Backend") (Join-Path $Staging "FortiLink-Dash-Backend") /E /XD .venv node_modules __pycache__ .git /XF .env.local *.pyc /NFL /NDL /NJH /NJS | Out-Null
    robocopy (Join-Path $Repo "FortiLink-Dash-Frontend") (Join-Path $Staging "FortiLink-Dash-Frontend") /E /XD node_modules .next __pycache__ .git /XF .env.local /NFL /NDL /NJH /NJS | Out-Null
    robocopy (Join-Path $Repo "deploy") (Join-Path $Staging "deploy") /E /NFL /NDL /NJH /NJS | Out-Null
    Get-ChildItem (Join-Path $Staging "deploy\local\*.sh"), (Join-Path $Staging "deploy\local\*.service") | ForEach-Object {
        $t = [IO.File]::ReadAllText($_.FullName).Replace("`r`n", "`n").Replace("`r", "`n")
        [IO.File]::WriteAllText($_.FullName, $t, (New-Object System.Text.UTF8Encoding $false))
    }
    if (Test-Path $ArchiveBackend) { Remove-Item $ArchiveBackend -Force }
    if (Test-Path $ArchiveFrontend) { Remove-Item $ArchiveFrontend -Force }
    tar -czf $ArchiveBackend -C $Staging FortiLink-Dash-Backend deploy
    tar -czf $ArchiveFrontend -C $Staging FortiLink-Dash-Frontend deploy
}

function Invoke-Remote($HostName, [string]$Command) {
    $cred = New-Object System.Management.Automation.PSCredential($SshUser, $SshPassword)
    $session = New-SSHSession -ComputerName $HostName -Credential $cred -AcceptKey -ConnectionTimeout 30
    try {
        $r = Invoke-SSHCommand -SSHSession $session -Command $Command -TimeOut 900
        if ($r.Output) { Write-Host ($r.Output -join "`n") }
        if ($r.ExitStatus -ne 0) {
            if ($r.Error) { Write-Host $r.Error }
            throw "Comando fallo en ${SshUser}@${HostName} (exit $($r.ExitStatus))"
        }
    }
    finally {
        Remove-SSHSession -SessionId $session.SessionId -ErrorAction SilentlyContinue | Out-Null
    }
}

function Send-File($HostName, $LocalPath) {
    $cred = New-Object System.Management.Automation.PSCredential($SshUser, $SshPassword)
    Set-SCPItem -ComputerName $HostName -Credential $cred -Path $LocalPath -Destination "/home/$SshUser/" -AcceptKey
}

Write-Host "Repo: $Repo"
Write-Host "Git: $(git -C $Repo log -1 --oneline)"
Write-Host "Empaquetando..."
New-Tarballs

$sudoEsc = $plainPassword.Replace("'", "'\\''")

$cmdCleanB = "export FORTILINK_SUDO_PASSWORD='$sudoEsc'; [ -f `$HOME/FortiLink-Dash-Backend/.env.local ] && cp `$HOME/FortiLink-Dash-Backend/.env.local /tmp/fortilink-env-backend.bak; echo `$FORTILINK_SUDO_PASSWORD | sudo -S systemctl stop fortilink-backend fortilink-backend-v2 2>/dev/null || true; rm -rf `$HOME/FortiLink-Dash `$HOME/FortiLink-Dash.v2-deploy-backup-* `$HOME/fortilink-vm-deploy.tar.gz; rm -rf `$HOME/FortiLink-Dash-Backend `$HOME/deploy"
$cmdInstallB = "export FORTILINK_SUDO_PASSWORD='$sudoEsc'; tar -xzf `$HOME/fortilink-lab-backend.tar.gz -C `$HOME; find `$HOME/deploy/local -name '*.sh' -exec sed -i 's/\r$//' {} + 2>/dev/null || true; bash `$HOME/deploy/local/setup-backend-lab.sh"

$cmdCleanF = "export FORTILINK_SUDO_PASSWORD='$sudoEsc'; [ -f `$HOME/FortiLink-Dash-Frontend/.env.local ] && cp `$HOME/FortiLink-Dash-Frontend/.env.local /tmp/fortilink-env-frontend.bak; echo `$FORTILINK_SUDO_PASSWORD | sudo -S systemctl stop fortilink-frontend fortilink-frontend-v2 2>/dev/null || true; rm -rf `$HOME/FortiLink-Dash `$HOME/FortiLink-Dash.v2-deploy-backup-* `$HOME/fortilink-vm-deploy.tar.gz; rm -rf `$HOME/FortiLink-Dash-Frontend `$HOME/deploy"
$cmdInstallF = "export FORTILINK_SUDO_PASSWORD='$sudoEsc'; tar -xzf `$HOME/fortilink-lab-frontend.tar.gz -C `$HOME; find `$HOME/deploy/local -name '*.sh' -exec sed -i 's/\r$//' {} + 2>/dev/null || true; bash `$HOME/deploy/local/setup-frontend-lab.sh"

Write-Host "`n=== Backend ${BackendHost}: limpiar e instalar ==="
Invoke-Remote $BackendHost $cmdCleanB
Send-File $BackendHost $ArchiveBackend
Invoke-Remote $BackendHost $cmdInstallB

Write-Host "`n=== Frontend ${FrontendHost}: limpiar e instalar ==="
Invoke-Remote $FrontendHost $cmdCleanF
Send-File $FrontendHost $ArchiveFrontend
Invoke-Remote $FrontendHost $cmdInstallF

Write-Host "`nListo:"
Write-Host "  Backend:  http://${BackendHost}:8000/"
Write-Host "  Health:   http://${BackendHost}:8000/api/fortigate/health"
Write-Host "  Frontend: http://${FrontendHost}:9002/dashboard"
