# Recrea red FortiLink MINIMA en cuenta nueva (sin NAT/VPN/EC2/RDS).
# Uso: aws configure --profile cristian  ;  .\deploy\aws-backup\create-network-minimal.ps1
param(
    [string]$Profile = "cristian",
    [string]$Region = "us-east-1"
)

$ErrorActionPreference = "Stop"
$aws = { param($Args) & aws @Args --profile $Profile --region $Region --output json 2>&1 }

function Invoke-AwsJson([string[]]$cmd) {
    $raw = & aws @cmd --profile $Profile --region $Region --output json 2>&1
    if ($LASTEXITCODE -ne 0) { throw ($raw -join "`n") }
    if ([string]::IsNullOrWhiteSpace($raw)) { return $null }
    return $raw | ConvertFrom-Json
}

function Tag([string]$ResourceId, [string]$Key, [string]$Value) {
    & aws ec2 create-tags --resources $ResourceId --tags "Key=$Key,Value=$Value" --profile $Profile --region $Region | Out-Null
}

Write-Host "=== FortiLink red minima ($Profile / $Region) ==="

# VPC 10.0.0.0/16
$vpc = Invoke-AwsJson @("ec2", "create-vpc", "--cidr-block", "10.0.0.0/16")
$vpcId = $vpc.Vpc.VpcId
Tag $vpcId "Name" "VPCtest"
& aws ec2 modify-vpc-attribute --vpc-id $vpcId --enable-dns-hostnames --profile $Profile --region $Region | Out-Null
& aws ec2 modify-vpc-attribute --vpc-id $vpcId --enable-dns-support --profile $Profile --region $Region | Out-Null
Write-Host "VPC: $vpcId"

# IGW
$igw = Invoke-AwsJson @("ec2", "create-internet-gateway")
$igwId = $igw.InternetGateway.InternetGatewayId
Tag $igwId "Name" "GTWTest"
& aws ec2 attach-internet-gateway --internet-gateway-id $igwId --vpc-id $vpcId --profile $Profile --region $Region | Out-Null
Write-Host "IGW: $igwId"

# Subnets (mismos CIDR que produccion, solo las necesarias)
$pub = Invoke-AwsJson @("ec2", "create-subnet", "--vpc-id", $vpcId, "--cidr-block", "10.0.100.0/24", "--availability-zone", "us-east-1a")
$pubId = $pub.Subnet.SubnetId
Tag $pubId "Name" "publica1"
Write-Host "Subnet publica1: $pubId (10.0.100.0/24)"

$rds1 = Invoke-AwsJson @("ec2", "create-subnet", "--vpc-id", $vpcId, "--cidr-block", "10.0.0.128/25", "--availability-zone", "us-east-1a")
$rds1Id = $rds1.Subnet.SubnetId
Tag $rds1Id "Name" "RDS-Pvt-subnet-1"
Write-Host "Subnet RDS-Pvt-1: $rds1Id (10.0.0.128/25)"

$rds2 = Invoke-AwsJson @("ec2", "create-subnet", "--vpc-id", $vpcId, "--cidr-block", "10.0.2.0/25", "--availability-zone", "us-east-1e")
$rds2Id = $rds2.Subnet.SubnetId
Tag $rds2Id "Name" "RDS-Pvt-subnet-2"
Write-Host "Subnet RDS-Pvt-2: $rds2Id (10.0.2.0/25)"

# Route table publica -> IGW
$rtPub = Invoke-AwsJson @("ec2", "create-route-table", "--vpc-id", $vpcId)
$rtPubId = $rtPub.RouteTable.RouteTableId
Tag $rtPubId "Name" "rtpublicas"
& aws ec2 create-route --route-table-id $rtPubId --destination-cidr-block "0.0.0.0/0" --gateway-id $igwId --profile $Profile --region $Region | Out-Null
& aws ec2 associate-route-table --route-table-id $rtPubId --subnet-id $pubId --profile $Profile --region $Region | Out-Null
Write-Host "RT publica: $rtPubId"

# Route table RDS (solo local VPC)
$rtRds = Invoke-AwsJson @("ec2", "create-route-table", "--vpc-id", $vpcId)
$rtRdsId = $rtRds.RouteTable.RouteTableId
Tag $rtRdsId "Name" "RDS-Pvt-rt"
& aws ec2 associate-route-table --route-table-id $rtRdsId --subnet-id $rds1Id --profile $Profile --region $Region | Out-Null
& aws ec2 associate-route-table --route-table-id $rtRdsId --subnet-id $rds2Id --profile $Profile --region $Region | Out-Null
Write-Host "RT RDS: $rtRdsId"

# SG Bastion (reglas minimas para FortiLink; Forti WAN ~186.78.x)
$sgB = Invoke-AwsJson @("ec2", "create-security-group", "--group-name", "SG-Bastion", "--description", "FortiLink EC2 bastion", "--vpc-id", $vpcId)
$sgBId = $sgB.GroupId
Tag $sgBId "Name" "SG-Bastion"

$fortiCidr = "186.78.100.185/32"  # WAN Forti_Dream (ajustar si cambia)
foreach ($p in 22, 8000, 3000) {
    & aws ec2 authorize-security-group-ingress --group-id $sgBId --protocol tcp --port $p --cidr 0.0.0.0/0 --profile $Profile --region $Region 2>$null | Out-Null
}
foreach ($p in 514, 1812) {
    & aws ec2 authorize-security-group-ingress --group-id $sgBId --protocol udp --port $p --cidr 0.0.0.0/0 --profile $Profile --region $Region 2>$null | Out-Null
    & aws ec2 authorize-security-group-ingress --group-id $sgBId --protocol udp --port $p --cidr $fortiCidr --profile $Profile --region $Region 2>$null | Out-Null
}
& aws ec2 authorize-security-group-egress --group-id $sgBId --protocol -1 --port -1 --cidr 0.0.0.0/0 --profile $Profile --region $Region 2>$null | Out-Null
Write-Host "SG-Bastion: $sgBId"

# SG RDS (3306 desde SG-Bastion)
$sgRds = Invoke-AwsJson @("ec2", "create-security-group", "--group-name", "rds-ec2-1", "--description", "RDS MySQL from EC2 SG-Bastion", "--vpc-id", $vpcId)
$sgRdsId = $sgRds.GroupId
Tag $sgRdsId "Name" "rds-ec2-1"
& aws ec2 authorize-security-group-ingress --group-id $sgRdsId --protocol tcp --port 3306 --source-group $sgBId --profile $Profile --region $Region | Out-Null
Write-Host "rds-ec2-1: $sgRdsId"

# DB subnet group (2 AZ minimo)
$subnetGroup = "rds-ec2-db-subnet-group-1"
try {
    Invoke-AwsJson @("rds", "create-db-subnet-group", "--db-subnet-group-name", $subnetGroup, "--db-subnet-group-description", "FortiLink RDS subnets", "--subnet-ids", $rds1Id, $rds2Id) | Out-Null
    Write-Host "DB subnet group: $subnetGroup"
} catch {
    Write-Host "DB subnet group: $($_.Exception.Message)"
}

# Guardar IDs para siguientes pasos
$outDir = Join-Path $PSScriptRoot "created"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$state = [ordered]@{
    created_at = (Get-Date).ToString("o")
    profile    = $Profile
    region     = $Region
    account    = (Invoke-AwsJson @("sts", "get-caller-identity")).Account
    vpc_id     = $vpcId
    igw_id     = $igwId
    subnet_publica1 = $pubId
    subnet_rds_1    = $rds1Id
    subnet_rds_2    = $rds2Id
    rt_public       = $rtPubId
    rt_rds          = $rtRdsId
    sg_bastion      = $sgBId
    sg_rds          = $sgRdsId
    db_subnet_group = $subnetGroup
}
$statePath = Join-Path $outDir "network-$Region.json"
$state | ConvertTo-Json | Set-Content -Path $statePath -Encoding UTF8
Write-Host "`nGuardado: $statePath"
Write-Host "`nOmitido (no necesario): NAT, privada1, VGW/VPN, 3 subnets RDS extra."
Write-Host "Siguiente: EC2 + EIP + RDS (o MariaDB en backend)."
