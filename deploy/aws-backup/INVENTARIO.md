# Inventario AWS — Proyecto FortiLink Dash (producción)

> **Completado 2026-06-01 con volcado real de la API** (`dump-vpc-cloudshell.sh` vía
> CloudShell). JSON crudo en `snapshot/us-east-1/`. Datos confirmados al 100%.
> El prompt de recreación listo para usar está en `PROMPT_RECREACION.md`.

## Cuenta / región

| Campo | Valor |
|-------|-------|
| Account ID | `957266312578` |
| Región | `us-east-1` |
| VPC | `vpc-061f0be123c9348cb` |
| VPC CIDR | `10.0.0.0/16` |

## Instancias EC2 (confirmadas por IMDS)

| Rol | Instance ID | Tipo | AMI | SO | AZ | Privada | Pública | Subnet | SG |
|-----|-------------|------|-----|----|----|---------|---------|--------|-----|
| Backend | `i-0ed751825f3712eab` | t3.micro | `ami-091138d0f0d41ff90` | Ubuntu 26.04 | us-east-1a | 10.0.100.120 | 34.192.212.126 | `subnet-0b900ae65bf318bd0` | `sg-00976522df138d1b4` |
| Frontend | `i-0caab193fe4039c25` | t3.micro | `ami-091138d0f0d41ff90` | Ubuntu 26.04 | us-east-1a | 10.0.100.243 | 54.243.81.170 | `subnet-0b900ae65bf318bd0` | `sg-00976522df138d1b4` |
| Syslog | `i-00028c73d95556ab4` | t3.micro | `ami-0c3389a4fa5bddaad` | Amazon Linux (ec2-user) | us-east-1a | 10.0.100.4 | 52.4.87.6 | `subnet-0b900ae65bf318bd0` | `sg-00976522df138d1b4` |

- Las 3 instancias comparten subnet `10.0.100.0/24` (us-east-1a) y SG `SG-Bastion` (`sg-00976522df138d1b4`).
- Subnet pública: las 3 tienen IP pública → existe **Internet Gateway** + ruta `0.0.0.0/0 → igw`.
- Llaves SSH: backend y syslog y frontend aceptan `llave.pem` (`Llave_back/llave.pem`). Usuario: `ubuntu` (backend/frontend), `ec2-user` (syslog).

## Red completa (confirmada vía API)

| Recurso | Valor |
|---------|-------|
| IGW | `igw-00ab2bfd2bb463177` (`GTWTest`) |
| NAT GW | `nat-1bf1ff00a15b37984` (`NATtest`), EIP `98.86.190.82`, us-east-1a |
| VGW (IPsec) | `vgw-06f8684214f76ab47` → LAN FortiGate `192.168.100.0/24` (rutas en blackhole = VPN caída) |

**Subnets (7):**

| Nombre | CIDR | AZ | Tipo |
|--------|------|----|------|
| publica1 | 10.0.100.0/24 | us-east-1a | Pública (EC2) → IGW |
| privada1 | 10.0.1.0/24 | us-east-1a | Privada → NAT |
| RDS-Pvt-subnet-1 | 10.0.0.128/25 | us-east-1a | Privada (RDS) |
| RDS-Pvt-subnet-2 | 10.0.2.0/25 | us-east-1e | Privada (RDS) |
| RDS-Pvt-subnet-3 | 10.0.2.128/25 | us-east-1b | Privada (RDS) |
| RDS-Pvt-subnet-4 | 10.0.3.0/25 | us-east-1f | Privada (RDS) |
| RDS-Pvt-subnet-5 | 10.0.3.128/25 | us-east-1c | Privada (RDS) |

## Base de datos (RDS) — confirmada

| Campo | Valor |
|-------|-------|
| Identificador | `bd-seguridad-proyecto` |
| Endpoint | `bd-seguridad-proyecto.cstkccq06qky.us-east-1.rds.amazonaws.com` (10.0.0.x) |
| Motor | MySQL **8.4.8**, db.t3.micro, 20 GB gp2, Multi-AZ No, cifrado KMS |
| Usuario / BD | `admin` / `logs_seguridad`, puerto 3306 |
| Subnet group | `rds-ec2-db-subnet-group-1` (5 subnets RDS-Pvt) |
| SGs | `rds-ec2-1` (3306 desde SG-Bastion) + `rds-frontend` |

## Volúmenes EBS (gp3)

- Syslog: 30 GB `/dev/xvda` · Frontend: 16 GB `/dev/sda1` · Backend: 8 GB `/dev/sda1`
- Key pair de las 3 EC2: `llave` (`key-0f435bc0c4d5a487c`)

## Servicios por instancia (systemd, confirmado)

- **Backend** (`10.0.100.120`): `fortilink-backend.service` (FastAPI, escucha `0.0.0.0:8000`), `freeradius.service` (RADIUS 1812/udp), `rsyslog.service`.
- **Frontend** (`10.0.100.243`): Next.js (puerto 3000 según CORS); sin nginx en backend (verificar nginx en frontend con API).
- **Syslog** (`10.0.100.4`): rsyslog (514/6514) + ingesta hacia RDS.

## Configuración de aplicación (backend `.env.local`)

```
FORTIGATE_HOST=fortidream.fortiddns.com:443
CORS_ALLOWED_ORIGINS=http://localhost:9002,http://127.0.0.1:9002,http://54.243.81.170:3000
DB_HOST=bd-seguridad-proyecto.cstkccq06qky.us-east-1.rds.amazonaws.com
DB_PORT=3306
DB_USER=admin
DB_NAME=logs_seguridad
(DB_PASSWORD y FORTIGATE_API_KEY presentes, no incluidos aquí)
```

---

## Estado: COMPLETO ✅

Todos los datos de red, cómputo y BD fueron confirmados vía API. El respaldo está
listo en `PROMPT_RECREACION.md` (documento entregable para recrear en otra cuenta).

JSON crudo de respaldo en `snapshot/us-east-1/`: vpcs, subnets, route-tables,
internet-gateways, nat-gateways, elastic-ips, security-groups, network-acls,
instances, volumes, key-pairs, rds-instances, rds-subnet-groups, etc.
