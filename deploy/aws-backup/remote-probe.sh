#!/usr/bin/env bash
# Sonda ejecutada DENTRO de la EC2: detecta aws cli, rol IAM, region y vpc.
set -uo pipefail
echo "=== aws cli ==="
if command -v aws >/dev/null 2>&1; then aws --version 2>&1; else echo "NO_AWS_CLI"; fi
echo "=== IMDS token ==="
TOKEN=$(curl -s -X PUT 'http://169.254.169.254/latest/api/token' -H 'X-aws-ec2-metadata-token-ttl-seconds: 120')
md() { curl -s -H "X-aws-ec2-metadata-token: $TOKEN" "http://169.254.169.254/latest/meta-data/$1"; }
echo "=== IAM role ==="
ROLE=$(md iam/security-credentials/); echo "ROLE=[$ROLE]"
echo "=== region ==="
REGION=$(md placement/region); echo "REGION=[$REGION]"
echo "=== vpc / instancia ==="
MAC=$(md network/interfaces/macs/ | head -1)
echo "VPC=$(md network/interfaces/macs/${MAC}vpc-id)"
echo "SUBNET=$(md network/interfaces/macs/${MAC}subnet-id)"
echo "INSTANCE=$(md instance-id)"
echo "=== prueba de permisos describe ==="
if command -v aws >/dev/null 2>&1; then
  aws ec2 describe-vpcs --region "$REGION" --query 'Vpcs[].VpcId' --output text 2>&1 | head -3
else
  echo "sin aws cli, no se puede probar"
fi
