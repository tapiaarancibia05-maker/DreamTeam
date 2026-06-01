#!/usr/bin/env bash
# ============================================================================
# Volcado COMPLETO de la red AWS para respaldo/recreacion en otra cuenta.
# Pensado para ejecutarse en AWS CloudShell (ya trae credenciales + aws cli).
# Solo lectura: no modifica nada en la cuenta.
#
# USO en CloudShell:
#   1) Pega todo este script en un archivo:  nano dump-vpc.sh   (pega y guarda)
#   2) bash dump-vpc.sh
#   3) Al terminar genera ~/aws-backup-<region>.tar.gz
#   4) Descargalo: menu "Actions" > "Download file" >  aws-backup-<region>.tar.gz
#   5) Deja ese .tar.gz en la carpeta deploy/aws-backup/ del repo.
# ============================================================================
set -uo pipefail
export AWS_PAGER=""

REGION="${AWS_REGION:-${AWS_DEFAULT_REGION:-us-east-1}}"
TS="$(date +%Y%m%d-%H%M%S)"
OUT="$HOME/aws-backup/${REGION}"
mkdir -p "$OUT"

echo "============================================"
echo " Region        : $REGION"
echo " Salida        : $OUT"
echo " Cuenta        : $(aws sts get-caller-identity --query Account --output text 2>/dev/null)"
echo "============================================"

dump () {
  local name="$1"; shift
  printf '  %-28s ' "$name"
  if aws "$@" --region "$REGION" --output json > "$OUT/$name.json" 2>"$OUT/$name.err"; then
    rm -f "$OUT/$name.err"; echo "OK"
  else
    echo "FAIL ($(head -1 "$OUT/$name.err" 2>/dev/null))"
  fi
}

echo "--- Identidad / zonas ---"
dump caller-identity      sts get-caller-identity
dump availability-zones   ec2 describe-availability-zones

echo "--- Red base ---"
dump vpcs                 ec2 describe-vpcs
dump subnets              ec2 describe-subnets
dump route-tables         ec2 describe-route-tables
dump internet-gateways    ec2 describe-internet-gateways
dump egress-only-igw      ec2 describe-egress-only-internet-gateways
dump nat-gateways         ec2 describe-nat-gateways
dump elastic-ips          ec2 describe-addresses
dump network-interfaces   ec2 describe-network-interfaces
dump dhcp-options         ec2 describe-dhcp-options
dump vpc-peering          ec2 describe-vpc-peering-connections
dump vpc-endpoints        ec2 describe-vpc-endpoints
dump prefix-lists         ec2 describe-managed-prefix-lists

echo "--- Seguridad ---"
dump security-groups      ec2 describe-security-groups
dump network-acls         ec2 describe-network-acls

echo "--- Computo ---"
dump instances            ec2 describe-instances
dump volumes              ec2 describe-volumes
dump snapshots-own        ec2 describe-snapshots --owner-ids self
dump images-own           ec2 describe-images --owners self
dump key-pairs            ec2 describe-key-pairs
dump launch-templates     ec2 describe-launch-templates

echo "--- Balanceo ---"
dump elbv2-load-balancers elbv2 describe-load-balancers
dump elbv2-target-groups  elbv2 describe-target-groups
dump elbv2-listeners-note echo   # placeholder; listeners se sacan por LB abajo

echo "--- Bases de datos ---"
dump rds-instances        rds describe-db-instances
dump rds-subnet-groups    rds describe-db-subnet-groups
dump rds-parameter-groups rds describe-db-parameter-groups
dump rds-snapshots        rds describe-db-snapshots --snapshot-type manual

echo "--- DNS (global) ---"
aws route53 list-hosted-zones --output json > "$OUT/route53-zones.json" 2>/dev/null && echo "  route53-zones                OK" || echo "  route53-zones                FAIL"

# Listeners por cada ALB/NLB (detalle util para recrear reglas)
if [ -s "$OUT/elbv2-load-balancers.json" ]; then
  for arn in $(python3 -c "import json,sys;print('\n'.join(l['LoadBalancerArn'] for l in json.load(open('$OUT/elbv2-load-balancers.json')).get('LoadBalancers',[])))" 2>/dev/null); do
    short="$(echo "$arn" | awk -F/ '{print $3}')"
    aws elbv2 describe-listeners --load-balancer-arn "$arn" --region "$REGION" --output json > "$OUT/elbv2-listeners-$short.json" 2>/dev/null
  done
fi

# Resumen humano rapido
SUMMARY="$OUT/_RESUMEN.txt"
{
  echo "Resumen snapshot $TS  region=$REGION"
  echo "Cuenta: $(aws sts get-caller-identity --query Account --output text 2>/dev/null)"
  echo ""
  echo "VPCs:      $(python3 -c "import json;print(len(json.load(open('$OUT/vpcs.json'))['Vpcs']))" 2>/dev/null)"
  echo "Subnets:   $(python3 -c "import json;print(len(json.load(open('$OUT/subnets.json'))['Subnets']))" 2>/dev/null)"
  echo "RouteTbls: $(python3 -c "import json;print(len(json.load(open('$OUT/route-tables.json'))['RouteTables']))" 2>/dev/null)"
  echo "SecGroups: $(python3 -c "import json;print(len(json.load(open('$OUT/security-groups.json'))['SecurityGroups']))" 2>/dev/null)"
  echo "Instances: $(python3 -c "import json;print(sum(len(r['Instances']) for r in json.load(open('$OUT/instances.json'))['Reservations']))" 2>/dev/null)"
  echo "RDS:       $(python3 -c "import json;print(len(json.load(open('$OUT/rds-instances.json'))['DBInstances']))" 2>/dev/null)"
} > "$SUMMARY"
cat "$SUMMARY"

TARBALL="$HOME/aws-backup-${REGION}-${TS}.tar.gz"
tar -czf "$TARBALL" -C "$HOME/aws-backup" "$REGION"
echo ""
echo "============================================"
echo " LISTO. Descarga este archivo desde CloudShell:"
echo "   $TARBALL"
echo " (Menu Actions > Download file > pega la ruta de arriba)"
echo "============================================"
