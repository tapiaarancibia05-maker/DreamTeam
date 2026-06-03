# EC2 (3) + EIP + RDS minimo. Requiere created/network-us-east-1.json
param(
    [string]$Profile = "cristian",
    [string]$Region = "us-east-1",
    [string]$KeyName = "fortilink-lab",
    [switch]$SkipRds
)

$ErrorActionPreference = "Stop"
$netPath = Join-Path $PSScriptRoot "created/network-$Region.json"
if (-not (Test-Path $netPath)) { throw "Missing $netPath - run create-network-minimal.ps1 first" }
$net = Get-Content $netPath -Raw | ConvertFrom-Json
$createdDir = Join-Path $PSScriptRoot "created"
New-Item -ItemType Directory -Force -Path $createdDir | Out-Null

function AwsJson([string[]]$cmd) {
    $raw = & aws @cmd --profile $Profile --region $Region --output json 2>&1
    if ($LASTEXITCODE -ne 0) { throw ($raw -join "`n") }
    if ([string]::IsNullOrWhiteSpace($raw)) { return $null }
    return $raw | ConvertFrom-Json
}

Write-Host "=== AMIs ==="
$qUbuntu = 'sort_by(Images,&CreationDate)[-1].ImageId'
$ubuntuAmi = (AwsJson @("ec2", "describe-images", "--owners", "099720109477",
    "--filters", "Name=name,Values=ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*", "Name=state,Values=available",
    "--query", $qUbuntu, "--output", "text")).Trim()
$qAl = 'sort_by(Images,&CreationDate)[-1].ImageId'
$alAmi = (AwsJson @("ec2", "describe-images", "--owners", "amazon",
    "--filters", "Name=name,Values=al2023-ami-2023*", "Name=architecture,Values=x86_64", "Name=state,Values=available",
    "--query", $qAl, "--output", "text")).Trim()
Write-Host "Ubuntu: $ubuntuAmi | AL2023: $alAmi"

$pemPath = Join-Path $createdDir "$KeyName.pem"
if (-not (Test-Path $pemPath)) {
    $kp = (AwsJson @("ec2", "create-key-pair", "--key-name", $KeyName, "--key-type", "rsa")).KeyMaterial
    Set-Content -Path $pemPath -Value $kp -Encoding ascii -NoNewline
    Write-Host "Key pair: $pemPath"
} else {
    Write-Host "PEM exists: $pemPath"
}

$roles = @(
    @{ name = "fortilink-backend";  ami = $ubuntuAmi; ip = "10.0.100.120"; user = "ubuntu" },
    @{ name = "fortilink-frontend"; ami = $ubuntuAmi; ip = "10.0.100.243"; user = "ubuntu" },
    @{ name = "fortilink-syslog";    ami = $alAmi;     ip = "10.0.100.4";   user = "ec2-user" }
)

$instances = @{}
foreach ($r in $roles) {
    Write-Host ""
    Write-Host "=== EC2 $($r.name) ==="
    $desc = AwsJson @("ec2", "describe-instances",
        "--filters", "Name=tag:Name,Values=$($r.name)", "Name=instance-state-name,Values=pending,running,stopping,stopped")
    if ($desc.Reservations.Count -gt 0) {
        $iid = $desc.Reservations[0].Instances[0].InstanceId
        Write-Host "Exists: $iid"
    } else {
        $tagSpec = "ResourceType=instance,Tags=[{Key=Name,Value=$($r.name)},{Key=Project,Value=FortiLink}]"
        $run = AwsJson @(
            "ec2", "run-instances",
            "--image-id", $r.ami,
            "--instance-type", "t3.micro",
            "--key-name", $KeyName,
            "--subnet-id", $net.subnet_publica1,
            "--security-group-ids", $net.sg_bastion,
            "--private-ip-address", $r.ip,
            "--tag-specifications", $tagSpec,
            "--count", "1"
        )
        $iid = $run.Instances[0].InstanceId
        Write-Host "Launched: $iid"
        & aws ec2 wait instance-running --instance-ids $iid --profile $Profile --region $Region
    }
    $alloc = (AwsJson @("ec2", "allocate-address", "--domain", "vpc")).AllocationId
    $cur = (AwsJson @("ec2", "describe-instances", "--instance-ids", $iid)).Reservations[0].Instances[0]
    if (-not $cur.PublicIpAddress) {
        AwsJson @("ec2", "associate-address", "--instance-id", $iid, "--allocation-id", $alloc) | Out-Null
    }
    $cur = (AwsJson @("ec2", "describe-instances", "--instance-ids", $iid)).Reservations[0].Instances[0]
    Write-Host "Public IP: $($cur.PublicIpAddress)"
    $instances[$r.name] = @{
        instance_id = $iid
        private_ip  = $r.ip
        public_ip   = $cur.PublicIpAddress
        ssh_user    = $r.user
    }
}

$rdsId = "bd-seguridad-proyecto"
$dbPassword = $null
$rdsEndpoint = $null
if (-not $SkipRds) {
    Write-Host ""
    Write-Host "=== RDS $rdsId ==="
    $secretsPath = Join-Path $createdDir "secrets.local.json"
    if (Test-Path $secretsPath) {
        $sec = Get-Content $secretsPath -Raw | ConvertFrom-Json
        if ($sec.db_master_password) { $dbPassword = $sec.db_master_password }
    }
    if (-not $dbPassword) {
        $dbPassword = -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 24 | ForEach-Object { [char]$_ })
    }
    $existing = $null
    try { $existing = AwsJson @("rds", "describe-db-instances", "--db-instance-identifier", $rdsId) } catch {}
    if ($null -ne $existing -and $existing.DBInstances.Count -gt 0) {
        $rdsEndpoint = $existing.DBInstances[0].Endpoint.Address
        Write-Host "RDS exists: $rdsEndpoint"
    } else {
        AwsJson @(
            "rds", "create-db-instance",
            "--db-instance-identifier", $rdsId,
            "--db-instance-class", "db.t3.micro",
            "--engine", "mysql",
            "--engine-version", "8.4.5",
            "--master-username", "admin",
            "--master-user-password", $dbPassword,
            "--allocated-storage", "20",
            "--storage-type", "gp2",
            "--db-name", "logs_seguridad",
            "--vpc-security-group-ids", $net.sg_rds,
            "--db-subnet-group-name", $net.db_subnet_group,
            "--no-publicly-accessible",
            "--backup-retention-period", "1",
            "--storage-encrypted"
        ) | Out-Null
        Write-Host "Waiting for RDS (10-15 min)..."
        & aws rds wait db-instance-available --db-instance-identifier $rdsId --profile $Profile --region $Region
        $existing = AwsJson @("rds", "describe-db-instances", "--db-instance-identifier", $rdsId)
        $rdsEndpoint = $existing.DBInstances[0].Endpoint.Address
        Write-Host "RDS ready: $rdsEndpoint"
    }
    @{
        db_master_password = $dbPassword
        rds_endpoint       = $rdsEndpoint
        rds_identifier     = $rdsId
        db_user            = "admin"
        db_name            = "logs_seguridad"
    } | ConvertTo-Json | Set-Content $secretsPath -Encoding UTF8
    Write-Host "Secrets: $secretsPath (do not commit)"
}

$out = @{
    created_at = (Get-Date).ToString("o")
    profile    = $Profile
    region     = $Region
    key_name   = $KeyName
    key_pem    = $pemPath
    instances  = $instances
    rds        = @{ identifier = $rdsId; endpoint = $rdsEndpoint }
}
$outPath = Join-Path $createdDir "compute-$Region.json"
$out | ConvertTo-Json -Depth 5 | Set-Content $outPath -Encoding UTF8
Write-Host ""
Write-Host "Saved: $outPath"
if ($instances.ContainsKey("fortilink-backend")) {
    $b = $instances["fortilink-backend"]
    Write-Host "SSH: ssh -i `"$pemPath`" $($b.ssh_user)@$($b.public_ip)"
}
