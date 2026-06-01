#!/usr/bin/env bash
# Cosecha TODO lo posible desde IMDS dentro de una EC2 (sin aws cli ni rol).
set -uo pipefail
TOKEN=$(curl -s -X PUT 'http://169.254.169.254/latest/api/token' -H 'X-aws-ec2-metadata-token-ttl-seconds: 180')
md() { curl -s -H "X-aws-ec2-metadata-token: $TOKEN" "http://169.254.169.254/latest/meta-data/$1"; }
echo "instance-id: $(md instance-id)"
echo "instance-type: $(md instance-type)"
echo "ami-id: $(md ami-id)"
echo "hostname: $(md hostname)"
echo "local-ipv4: $(md local-ipv4)"
echo "public-ipv4: $(md public-ipv4)"
echo "az: $(md placement/availability-zone)"
echo "region: $(md placement/region)"
echo "profile: $(md profile)"
echo "security-groups (names):"
md security-groups; echo
for MAC in $(md network/interfaces/macs/); do
  echo "--- ENI mac=$MAC ---"
  echo "  vpc-id: $(md network/interfaces/macs/${MAC}vpc-id)"
  echo "  subnet-id: $(md network/interfaces/macs/${MAC}subnet-id)"
  echo "  subnet-cidr: $(md network/interfaces/macs/${MAC}subnet-ipv4-cidr-block)"
  echo "  vpc-cidr: $(md network/interfaces/macs/${MAC}vpc-ipv4-cidr-block)"
  echo "  sg-ids: $(md network/interfaces/macs/${MAC}security-group-ids)"
  echo "  local-ipv4s: $(md network/interfaces/macs/${MAC}local-ipv4s)"
  echo "  public-ipv4s: $(md network/interfaces/macs/${MAC}public-ipv4s)"
done
echo "=== block-device-mapping ==="
for d in $(md block-device-mapping/); do echo "  $d -> $(md block-device-mapping/$d)"; done
echo "=== user-data (si existe) ==="
curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/user-data 2>/dev/null | head -40
echo "(fin)"
