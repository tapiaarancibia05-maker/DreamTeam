# Prompt de recreación — Infraestructura AWS "FortiLink Dash"

> **Uso:** entrega este documento completo a un agente de IA (o ingeniero) con
> credenciales de **una cuenta AWS nueva**. Objetivo: **recrear desde cero** la misma
> arquitectura de red y cómputo que el proyecto FortiLink Dash tenía en la cuenta
> original (`957266312578`, región `us-east-1`), que se quedó sin créditos.
>
> **Fuente de verdad:** volcado real de la API de AWS (`describe-*`) tomado el
> 2026-06-01 con `dump-vpc-cloudshell.sh`. Todos los valores de abajo son **exactos**
> (JSON crudo en `deploy/aws-backup/snapshot/us-east-1/`). No quedan supuestos.

---

## 0. Rol y objetivo

Actúa como **Especialista en Cloud (AWS)**. Recrea, en una cuenta AWS limpia y en la
región **us-east-1**, la infraestructura descrita abajo. Trabaja de forma idempotente,
valida cada paso y al final entrega los **nuevos** identificadores (VPC, subnets, IGW,
NAT, SGs, instancias, endpoint RDS) y un informe de diferencias.

**No** reutilices los IDs de la cuenta vieja (no existen en la nueva). Las AMIs y key
pairs son específicas de cuenta/región: usa AMIs equivalentes actuales y crea un key
pair nuevo. Donde se indique una IP pública/privada concreta es **solo referencia** del
original; las nuevas IPs públicas serán distintas (las privadas sí puedes conservarlas).

---

## 1. Arquitectura objetivo

```
                              Internet
                                 │
                         [IGW "GTWTest"]
                                 │
   VPC "VPCtest" 10.0.0.0/16 (us-east-1)
   ┌─────────────────────────────────────────────────────────────────┐
   │  SUBNET PÚBLICA "publica1" 10.0.100.0/24 (us-east-1a)             │
   │    RT "rtpublicas": 0.0.0.0/0 → IGW                               │
   │    ├─ EC2 Backend   10.0.100.120  EIP  (FastAPI :8000, RADIUS :1812/udp)
   │    ├─ EC2 Frontend  10.0.100.243  EIP  (Next.js :3000)
   │    └─ EC2 Syslog    10.0.100.4    EIP  (rsyslog :514 + ingesta)
   │    SG: "SG-Bastion" (las 3 instancias)                            │
   │                                                                   │
   │  SUBNET PRIVADA "privada1" 10.0.1.0/24 (us-east-1a)               │
   │    RT "rtprivadas": 0.0.0.0/0 → NAT "NATtest"                     │
   │                                                                   │
   │  5× SUBNETS PRIVADAS RDS (RT "RDS-Pvt-rt": solo local, sin salida)│
   │    RDS-Pvt-subnet-1 10.0.0.128/25 (us-east-1a)                    │
   │    RDS-Pvt-subnet-2 10.0.2.0/25   (us-east-1e)                    │
   │    RDS-Pvt-subnet-3 10.0.2.128/25 (us-east-1b)                    │
   │    RDS-Pvt-subnet-4 10.0.3.0/25   (us-east-1f)                    │
   │    RDS-Pvt-subnet-5 10.0.3.128/25 (us-east-1c)                    │
   │    └─ RDS MySQL "bd-seguridad-proyecto" (subnet group de las 5)   │
   │                                                                   │
   │  [NAT GW "NATtest" en us-east-1a, EIP propia]                     │
   │  [VGW vgw- para IPsec → FortiGate LAN 192.168.100.0/24] (opcional)│
   └─────────────────────────────────────────────────────────────────┘
```

Flujo: Frontend → Backend (API :8000) → RDS (:3306). Syslog recibe logs del FortiGate
on-prem (DDNS `fortidream.fortiddns.com`) por UDP 514 y los ingiere a RDS. Backend
consulta la API del FortiGate por HTTPS (`:443`). RADIUS (portal cautivo) del FortiGate
apunta al backend (1812/udp).

---

## 2. VPC

| Campo | Valor |
|-------|-------|
| Nombre (tag) | `VPCtest` |
| CIDR | `10.0.0.0/16` |
| Región | `us-east-1` |
| DNS hostnames / resolution | habilitados |
| Tenancy | default |

Crea la VPC con CIDR `10.0.0.0/16` y habilita DNS hostnames + resolution.

---

## 3. Subnets (7)

| Nombre (tag) | CIDR | AZ | Tipo | Auto public IP |
|--------------|------|----|------|----------------|
| `publica1` | `10.0.100.0/24` | us-east-1a | Pública (EC2) | No (usan Elastic IP) |
| `privada1` | `10.0.1.0/24` | us-east-1a | Privada (salida por NAT) | No |
| `RDS-Pvt-subnet-1` | `10.0.0.128/25` | us-east-1a | Privada (RDS) | No |
| `RDS-Pvt-subnet-2` | `10.0.2.0/25` | us-east-1e | Privada (RDS) | No |
| `RDS-Pvt-subnet-3` | `10.0.2.128/25` | us-east-1b | Privada (RDS) | No |
| `RDS-Pvt-subnet-4` | `10.0.3.0/25` | us-east-1f | Privada (RDS) | No |
| `RDS-Pvt-subnet-5` | `10.0.3.128/25` | us-east-1c | Privada (RDS) | No |

> Las 3 EC2 viven en `publica1`; el RDS usa las 5 subnets `RDS-Pvt-*` como subnet group.

---

## 4. Gateways

| Recurso | Nombre | Detalle |
|---------|--------|---------|
| Internet Gateway | `GTWTest` | Adjuntar a la VPC |
| NAT Gateway | `NATtest` | Público, en `us-east-1a`, con su propia Elastic IP (da salida a `privada1`) |
| Virtual Private Gateway (VGW) | — | Para IPsec hacia LAN FortiGate `192.168.100.0/24`. **Opcional**: en el original las rutas estaban en `blackhole` (VPN caída). Omitir salvo que se reactive la VPN. |

---

## 5. Route tables

| Nombre (tag) | Asociada a | Rutas |
|--------------|-----------|-------|
| `rtpublicas` | `publica1` | `10.0.0.0/16` local · `0.0.0.0/0 → IGW` · (`192.168.100.0/24 → VGW`, opcional) |
| `rtprivadas` | `privada1` | `10.0.0.0/16` local · `0.0.0.0/0 → NAT` · (`192.168.100.0/24 → VGW`, opcional) |
| `RDS-Pvt-rt` | las 5 `RDS-Pvt-*` | `10.0.0.0/16` local (sin salida a Internet) |

> RT principal de la VPC: deja la default con `0.0.0.0/0 → IGW` o créala según necesidad.
> El RDS no tiene salida a Internet (correcto: solo accesible dentro de la VPC).

---

## 6. Security Groups

Recrea estos SG en la VPC nueva (los IDs serán nuevos; respeta nombres y reglas). Donde
el original referencia IPs públicas concretas (`186.78.x` = ISP del FortiGate/admin,
`201.187.174.171` = IP del admin), **sustituye por las IPs reales actuales**.

### 6.1 `SG-Bastion` (las 3 EC2)

**Inbound:**
| Proto | Puerto | Origen | Nota |
|-------|--------|--------|------|
| TCP | 22 | `0.0.0.0/0` | SSH (recomendado restringir a tu IP) |
| TCP | 3000 | `0.0.0.0/0` | Next.js (frontend) |
| TCP | 8000 | sí mismo (`SG-Bastion`) | API backend interno |
| TCP | 514 | `0.0.0.0/0` | Syslog TCP |
| UDP | 514 | `0.0.0.0/0`, `192.168.100.0/24` | Syslog |
| ICMP | all | `192.168.100.0/24` | ping desde LAN FortiGate |
| ALL (-1) | all | `0.0.0.0/0`, `186.78.122.59/32` | **regla muy permisiva del original; ENDURECER** |

**Outbound:** TCP 80, TCP 443 (`0.0.0.0/0`), TCP 514, TCP 8000 (self), TCP 8443 a
`186.78.105.64/32` (FortiGate), TCP 3306 al SG de RDS (`rds-ec2-1`), UDP 514, ICMP,
y ALL a `186.78.122.59/32`.

> ⚠️ El original tenía un inbound `ALL traffic` desde `0.0.0.0/0` (muy inseguro).
> Para la cuenta nueva, **reemplázalo** por solo los puertos necesarios
> (22, 3000, 8000, 514, 1812/udp para RADIUS).
> **Falta agregar** explícitamente **1812/udp (RADIUS)** y **443** inbound si el portal
> cautivo / API lo requieren — el original lo cubría con la regla ALL.

### 6.2 `rds-ec2-1` (`sg-07da407c2747de3c9`) — lado RDS

- **Inbound:** TCP `3306` desde `SG-Bastion` y desde el SG conector `ec2-rds-1`.
- Adjuntar al RDS.

### 6.3 `ec2-rds-1` (`sg-06eac5eb40f7c149c`) — lado EC2 (conector RDS)

- **Outbound:** TCP `3306` hacia el SG `rds-ec2-1`.
- (SG generado por la consola RDS al usar "Connect to EC2"; opcional si conectas SGs a mano.)

### 6.4 `rds-frontend` (`sg-0dd7ac5acb900123f`) — también en el RDS

- **Inbound:** TCP `3306` desde `201.187.174.171/32` (IP admin) y `10.0.100.4/32` (syslog).
- Adjuntar al RDS junto con `rds-ec2-1`.

### 6.5 `SG-Syslog` (`sg-0d60ed0ff0ca6509b`) — existe pero NO adjunto a instancias

- Inbound TCP 514 (`186.78.115.0/24`), TCP 22, UDP 514 desde `SG-Bastion`, etc.
- Recréalo solo si lo vas a usar; en el original las EC2 usan `SG-Bastion`.

> SGs `launch-wizard-1/2` y `default` son residuales; no es necesario recrearlos.

---

## 7. EC2 — 3 instancias

Todas: **t3.micro**, AZ **us-east-1a**, subnet **publica1**, SG **SG-Bastion**, key pair
nuevo (en el original todas usaban la key `llave`), con **Elastic IP** asociada.

| Rol | SO / AMI objetivo | IP privada (conservar) | Volumen raíz | Usuario SSH |
|-----|-------------------|------------------------|--------------|-------------|
| Backend | Ubuntu LTS (orig. `ami-091138d0f0d41ff90`) | `10.0.100.120` | 8 GB gp3 `/dev/sda1` | `ubuntu` |
| Frontend | Ubuntu LTS (orig. `ami-091138d0f0d41ff90`) | `10.0.100.243` | 16 GB gp3 `/dev/sda1` | `ubuntu` |
| Syslog | Amazon Linux 2023 (orig. `ami-0c3389a4fa5bddaad`) | `10.0.100.4` | 30 GB gp3 `/dev/xvda` | `ec2-user` |

Pasos por instancia: lanzar en `publica1`, asignar IP privada fija (opcional), asociar
una Elastic IP nueva, adjuntar `SG-Bastion`.

---

## 8. RDS — MySQL

| Campo | Valor exacto |
|-------|--------------|
| Identificador | `bd-seguridad-proyecto` |
| Motor / versión | MySQL **8.4.8** (param group `default.mysql8.4`, option group `default:mysql-8-4`) |
| Clase | `db.t3.micro` |
| Almacenamiento | **20 GB gp2** |
| Multi-AZ | No |
| Cifrado | Sí (KMS; en cuenta nueva usar KMS de esa cuenta) |
| Acceso público | No |
| Usuario maestro | `admin` |
| Base de datos | `logs_seguridad` |
| Puerto | 3306 |
| DB subnet group | `rds-ec2-db-subnet-group-1` = las 5 subnets `RDS-Pvt-*` |
| SGs | `rds-ec2-1` (`3306` desde SG-Bastion) + `rds-frontend` |
| Backup retention | 1 día (ventana 09:34-10:04 UTC) |
| Mantenimiento | wed 07:49-08:19 UTC |
| CA | `rds-ca-rsa2048-g1` |

Pasos:
1. Crear DB subnet group con las 5 subnets `RDS-Pvt-*`.
2. Crear la instancia RDS MySQL 8.4 con los valores de arriba.
3. **Restaurar datos**: importar el dump de `logs_seguridad` (respaldo del proyecto:
   ~166k filas en `traffic_sessions`, tablas `users`, vista `radcheck`, tablas
   auxiliares RADIUS). Ejecutar `mysql` desde la EC2 backend de la misma VPC.
4. Crear usuario/clave de aplicación y permisos sobre `logs_seguridad` (el backend usa
   `admin` directamente en el original; idealmente crear un usuario de app dedicado).

---

## 9. Despliegue de aplicación

Monorepo `FortiLink Dash`: `FortiLink-Dash-Backend` (FastAPI) y `FortiLink-Dash-Frontend`
(Next.js). Plantillas de servicios systemd y scripts en `deploy/local/` y
`FortiLink-Dash-Backend/deploy/` del repo (adaptar IPs y endpoint RDS).

### Backend (`10.0.100.120`)
- Clonar en `/home/ubuntu/FortiLink-Dash/FortiLink-Dash-Backend`.
- `python3 -m venv .venv && pip install -r requirements.txt`.
- `.env.local`:
  ```
  FORTIGATE_HOST=fortidream.fortiddns.com:443
  FORTIGATE_API_KEY=<API key del FortiGate>
  CORS_ALLOWED_ORIGINS=http://localhost:9002,http://127.0.0.1:9002,http://<IP_PUB_FRONTEND>:3000
  DB_HOST=<endpoint nuevo RDS>
  DB_PORT=3306
  DB_USER=admin
  DB_PASSWORD=<clave RDS>
  DB_NAME=logs_seguridad
  ```
- systemd `fortilink-backend.service` (uvicorn `0.0.0.0:8000`).
- FreeRADIUS apuntando a la BD (`radcheck` → `users`); secreto compartido con FortiGate.

### Frontend (`10.0.100.243`)
- Clonar, `npm install && npm run build`, servir Next.js en `:3000` (systemd).
- `.env.local`: `NEXT_PUBLIC_API_URL=http://<IP_PUB_BACKEND>:8000`.

### Syslog (`10.0.100.4`)
- rsyslog escuchando UDP 514 (y TCP 514/6514) desde el FortiGate → `/var/log/fortigate/fortigate.log`.
- Servicio/timer `fortilink-ingest` que parsea y carga a RDS (`traffic_sessions`).
- `.env` de ingesta con credenciales RDS.

---

## 10. Integración FortiGate (on-prem)

- FortiGate (DDNS `fortidream.fortiddns.com`) → syslog a la **nueva IP pública** del syslog.
- Backend → API FortiGate por `:443`.
- RADIUS: servidor en el FortiGate apuntando a la **nueva IP pública** del backend (1812/udp), secreto compartido.
- Ajustar `redirect-url` del portal cautivo a `https://<IP_PUB_BACKEND>:8000/conexion-exitosa`.
- (Opcional) reactivar IPsec FortiGate↔AWS con un VGW si se requiere (en el original estaba caído).

---

## 11. Validación final (checklist)

- [ ] VPC `10.0.0.0/16` + 7 subnets + IGW + NAT + 3 route tables.
- [ ] SG-Bastion (endurecido), SG RDS (`3306` desde SG-Bastion).
- [ ] 3 EC2 t3.micro con EIP, accesibles por SSH con el key pair nuevo.
- [ ] RDS MySQL 8.4 up, `logs_seguridad` restaurada, accesible desde backend.
- [ ] `GET http://<IP_PUB_BACKEND>:8000/api/users` → datos reales.
- [ ] `.../api/analytics/summary` y `.../api/fortigate/health` (reachable=true).
- [ ] Frontend `http://<IP_PUB_FRONTEND>:3000/dashboard` → HTTP 200.
- [ ] `radtest` contra el backend → Access-Accept.
- [ ] Syslog recibe tráfico del FortiGate y la ingesta inserta en `traffic_sessions`.

---

## Anexo A — Recomendaciones de seguridad para la cuenta nueva

1. **Endurecer SG-Bastion**: eliminar la regla `ALL traffic 0.0.0.0/0` del original;
   permitir solo 22 (tu IP), 3000, 8000 (self), 514/udp, 1812/udp (FortiGate).
2. SSH restringido a tu IP en lugar de `0.0.0.0/0`.
3. Usuario de BD dedicado para la app (no usar `admin`).
4. Rotar la API key del FortiGate y los secretos al migrar.

## Anexo B — Identificadores de la cuenta ORIGINAL (solo referencia)

| Recurso | ID original |
|---------|-------------|
| Account | `957266312578` |
| VPC | `vpc-061f0be123c9348cb` (`VPCtest`, 10.0.0.0/16) |
| IGW | `igw-00ab2bfd2bb463177` (`GTWTest`) |
| NAT GW | `nat-1bf1ff00a15b37984` (`NATtest`, EIP 98.86.190.82) |
| Subnet publica1 | `subnet-0b900ae65bf318bd0` |
| Subnet privada1 | `subnet-05695d8e1861f6567` |
| Subnets RDS | `subnet-0a299e301e7a03fd1`, `subnet-0982fa9b6e5bdc7f1`, `subnet-03b073e477db3d5ab`, `subnet-04862d3c2b44f427b`, `subnet-01d3bbc7933f46b23` |
| SG-Bastion | `sg-00976522df138d1b4` |
| SG RDS (ec2) | `sg-07da407c2747de3c9` (`rds-ec2-1`) |
| SG RDS (front) | `sg-0dd7ac5acb900123f` (`rds-frontend`) |
| Key pair (EC2) | `llave` (`key-0f435bc0c4d5a487c`) |
| EC2 Backend | `i-0ed751825f3712eab` — `34.192.212.126` / `10.0.100.120` |
| EC2 Frontend | `i-0caab193fe4039c25` — `54.243.81.170` / `10.0.100.243` |
| EC2 Syslog | `i-00028c73d95556ab4` — `52.4.87.6` / `10.0.100.4` |
| RDS | `bd-seguridad-proyecto.cstkccq06qky.us-east-1.rds.amazonaws.com` (MySQL 8.4.8) |

> JSON crudo completo del volcado en `deploy/aws-backup/snapshot/us-east-1/`.
