<#
.SYNOPSIS
  Vuelca la configuracion completa de una VPC (y recursos asociados) a JSON.
.DESCRIPTION
  Recorre la cuenta/region indicada y exporta a deploy/aws-backup/snapshot/<region>/
  todos los objetos necesarios para recrear la red desde cero en otra cuenta:
  VPC, subnets, route tables, IGW, NAT GW, EIP, ENI, security groups, NACL,
  VPC endpoints, peering, DHCP options, EC2 instances, volumenes, AMIs propias,
  key pairs (solo metadatos), load balancers, target groups, RDS, etc.
  No requiere permisos de escritura: solo describe/list.
.PARAMETER Region
  Region AWS (por defecto us-east-1).
.PARAMETER VpcId
  Opcional. Si se indica, filtra recursos de esa VPC. Si se omite, vuelca todas.
.EXAMPLE
  .\dump-vpc.ps1 -Region us-east-1
#>
param(
  [string]$Region = "us-east-1",
  [string]$VpcId = ""
)

$ErrorActionPreference = "Continue"
$env:Path += ";C:\Program Files\Amazon\AWSCLIV2"
$env:AWS_PAGER = ""

$Root = Split-Path $PSScriptRoot -Parent | Split-Path -Parent
$OutDir = Join-Path $PSScriptRoot "snapshot\$Region"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

function Dump($name, [string[]]$awsArgs) {
  $file = Join-Path $OutDir "$name.json"
  Write-Host ("[{0,-26}] " -f $name) -NoNewline
  $out = & aws @awsArgs --region $Region --output json 2>&1
  if ($LASTEXITCODE -eq 0) {
    $out | Out-File -FilePath $file -Encoding utf8
    Write-Host "OK -> $name.json" -ForegroundColor Green
  } else {
    Write-Host "FAIL: $($out | Select-Object -First 1)" -ForegroundColor Red
    $out | Out-File -FilePath (Join-Path $OutDir "$name.ERROR.txt") -Encoding utf8
  }
}

# Filtro opcional por VPC
$vpcFilter = @()
if ($VpcId) { $vpcFilter = @("--filters", "Name=vpc-id,Values=$VpcId") }

Write-Host "`n=== Identidad / contexto ===" -ForegroundColor Cyan
Dump "caller-identity"        @("sts","get-caller-identity")
Dump "region"                 @("ec2","describe-availability-zones")

Write-Host "`n=== Red base ===" -ForegroundColor Cyan
Dump "vpcs"                   @("ec2","describe-vpcs")
Dump "subnets"                (@("ec2","describe-subnets") + $vpcFilter)
Dump "route-tables"           (@("ec2","describe-route-tables") + $vpcFilter)
Dump "internet-gateways"      @("ec2","describe-internet-gateways")
Dump "egress-only-igw"        @("ec2","describe-egress-only-internet-gateways")
Dump "nat-gateways"           @("ec2","describe-nat-gateways")
Dump "elastic-ips"            @("ec2","describe-addresses")
Dump "network-interfaces"     (@("ec2","describe-network-interfaces") + $vpcFilter)
Dump "dhcp-options"           @("ec2","describe-dhcp-options")
Dump "vpc-peering"            @("ec2","describe-vpc-peering-connections")
Dump "vpc-endpoints"          (@("ec2","describe-vpc-endpoints") + $vpcFilter)
Dump "prefix-lists"           @("ec2","describe-prefix-lists")

Write-Host "`n=== Seguridad ===" -ForegroundColor Cyan
Dump "security-groups"        (@("ec2","describe-security-groups") + $vpcFilter)
Dump "network-acls"           (@("ec2","describe-network-acls") + $vpcFilter)

Write-Host "`n=== Computo ===" -ForegroundColor Cyan
Dump "instances"              @("ec2","describe-instances")
Dump "volumes"                @("ec2","describe-volumes")
Dump "snapshots-own"          @("ec2","describe-snapshots","--owner-ids","self")
Dump "images-own"             @("ec2","describe-images","--owners","self")
Dump "key-pairs"              @("ec2","describe-key-pairs")
Dump "launch-templates"       @("ec2","describe-launch-templates")

Write-Host "`n=== Balanceo ===" -ForegroundColor Cyan
Dump "elbv2-load-balancers"   @("elbv2","describe-load-balancers")
Dump "elbv2-target-groups"    @("elbv2","describe-target-groups")
Dump "elb-classic"            @("elb","describe-load-balancers")

Write-Host "`n=== Bases de datos ===" -ForegroundColor Cyan
Dump "rds-instances"          @("rds","describe-db-instances")
Dump "rds-subnet-groups"      @("rds","describe-db-subnet-groups")
Dump "rds-parameter-groups"   @("rds","describe-db-parameter-groups")
Dump "rds-snapshots"          @("rds","describe-db-snapshots","--snapshot-type","manual")

Write-Host "`n=== DNS / Route53 (global) ===" -ForegroundColor Cyan
& aws route53 list-hosted-zones --output json 2>$null | Out-File (Join-Path $OutDir "route53-zones.json") -Encoding utf8

Write-Host "`nSnapshot guardado en: $OutDir" -ForegroundColor Cyan
Write-Host "Siguiente paso: generar prompt de recreacion desde estos JSON." -ForegroundColor Yellow
