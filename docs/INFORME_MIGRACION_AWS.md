# Informe resumido — Extracción AWS original y recreación en cuenta estudiante

> **Fecha referencia:** 2026-06-01 a 2026-06-03  
> **Documentos fuente:** `deploy/aws-backup/INVENTARIO.md`, `PROMPT_RECREACION.md`, `PROMPT_RECREACION_MINIMO.md`, `AWS_V3_OPERACION.md`, `BITACORA.md`

---

## 1. Motivo de la migración

La cuenta AWS de **producción original** (`957266312578`) quedó **sin créditos**. El proyecto FortiLink Dash seguía necesitando:

- API FastAPI + panel Next.js  
- Base de datos `logs_seguridad` (usuarios, analytics, RADIUS)  
- Syslog del FortiGate + ingesta  
- FreeRADIUS para portal cautivo  

**Decisión:** no “revivir” la cuenta vieja, sino **documentar lo existente**, **extraer configuración y datos**, y **recrear un stack mínimo** en la **cuenta estudiante** (`217722172106`) — hoy llamado **AWS v3**.

---

## 2. Fase 1 — Extracción de información (cuenta original)

### 2.1 Volcado de infraestructura (solo lectura)

Se ejecutó un inventario completo vía **AWS API** (`describe-*`), sin modificar recursos:

| Herramienta | Función |
|-------------|---------|
| `deploy/aws-backup/dump-vpc.ps1` | Exporta VPC, subnets, route tables, IGW, NAT, EIP, SG, EC2, volúmenes, RDS, etc. a JSON |
| `deploy/aws-backup/dump-vpc-cloudshell.sh` | Misma lógica desde **AWS CloudShell** (2026-06-01) |

**Salida:** JSON en `deploy/aws-backup/snapshot/us-east-1/` (VPCs, subnets, security-groups, instances, rds-instances, …).

### 2.2 Inventario consolidado

El archivo `deploy/aws-backup/INVENTARIO.md` resume lo extraído:

| Recurso | Cuenta original |
|---------|-----------------|
| **VPC** | `vpc-061f0be123c9348cb`, CIDR `10.0.0.0/16` |
| **Backend** | `34.192.212.126` (privada `10.0.100.120`) |
| **Frontend** | `54.243.81.170` (privada `10.0.100.243`) |
| **Syslog** | `52.4.87.6` (privada `10.0.100.4`) |
| **RDS** | `bd-seguridad-proyecto.cstkccq06qky.us-east-1.rds.amazonaws.com` |
| **Red** | 7 subnets, IGW, NAT Gateway, VGW IPsec (VPN caída), SG `SG-Bastion` |

También se documentó:

- Servicios **systemd** por EC2 (`fortilink-backend`, `freeradius`, rsyslog, ingesta)  
- Variables de `.env.local` del backend (sin secretos en Git)  
- Reglas de security groups y flujos (API :8000, RADIUS :1812, syslog :514)

### 2.3 Extracción de datos de aplicación

| Qué se extrajo | Cómo |
|----------------|------|
| **Base de datos** `logs_seguridad` | Dump SQL (usuarios, `traffic_sessions`, `dashboard_users`, tablas RADIUS) |
| **Código** | Repositorio Git (`lab-v2`) — ya versionado |
| **Config FreeRADIUS** | Respaldos en `_respaldos/` y scripts `deploy/local/` |
| **Config FortiGate** | Snapshots JSON (políticas cautivas, RADIUS, interfaces) + scripts Python de configuración |
| **Prompt de recreación** | `PROMPT_RECREACION.md` (réplica detallada) y `PROMPT_RECREACION_MINIMO.md` (operación mínima) |

La cuenta vieja **no se clonó tal cual**: se usó como **fuente de verdad** para saber qué recrear y con qué parámetros.

---

## 3. Fase 2 — Estrategia de recreación (cuenta nueva)

Se eligió la **recreación mínima** (`PROMPT_RECREACION_MINIMO.md`), no la réplica 1:1 de `PROMPT_RECREACION.md`:

| Recreado en v3 | Omitido (ahorro / no necesario) |
|--------------|----------------------------------|
| VPC `10.0.0.0/16` + subnet pública | NAT Gateway |
| 2 subnets privadas RDS (2 AZ) | 5 subnets RDS extra de prod |
| 3 EC2 + Elastic IP | VPN / VGW IPsec AWS↔Forti |
| RDS MySQL `bd-seguridad-proyecto` | 7 route tables complejas |
| SG unificado tipo bastion | Clon exacto de todas las reglas `0.0.0.0/0` |

**FortiGate** permanece **on-prem** (`fortidream.fortiddns.com`); solo cambian las **IPs públicas** de destino en syslog y RADIUS.

---

## 4. Fase 3 — Pasos ejecutados en cuenta estudiante

### Orden de despliegue (2026-06-02 / 2026-06-03)

```
1. create-network-minimal.ps1   → VPC, IGW, subnets, SG, route tables
2. create-compute-minimal.ps1   → 3 EC2 + EIP + key pair fortilink-lab
3. RDS bd-seguridad-proyecto    → MySQL 8.4, restore dump logs_seguridad
4. deploy-aws.ps1               → Código backend/frontend/deploy por SSH
5. Scripts setup                → systemd, FreeRADIUS, rsyslog, ingesta
6. FortiGate                    → RADIUS, syslog, trusthost, cautivo
7. Validación                   → smoke tests, radtest, dashboard login
```

**Scripts clave:**

| Script | Rol |
|--------|-----|
| `create-network-minimal.ps1` | Red mínima (perfil CLI `cristian`) |
| `create-compute-minimal.ps1` | EC2 backend, frontend, syslog |
| `deploy-aws.ps1` | Empaqueta repo y despliega en las 3 máquinas |
| `deploy-soc-aws.ps1` / `deploy-frontend-aws.ps1` | Parches incrementales posteriores |

**Estado generado:** `deploy/aws-backup/created/compute-us-east-1.json` + `network-us-east-1.json`.

---

## 5. Comparativa cuentas e IPs

| Elemento | Cuenta original `957266312578` | AWS v3 estudiante `217722172106` |
|----------|-------------------------------|----------------------------------|
| Backend | `34.192.212.126` | **`34.231.132.86`** |
| Frontend | `54.243.81.170` | **`32.192.129.186`** |
| Syslog | `52.4.87.6` | **`32.192.27.94`** |
| RDS endpoint | `…cstkccq06qky…` | **`…cw1ou600cpu7…`** |
| Key SSH | `llave.pem` | **`fortilink-lab.pem`** |
| Código desplegado | Rama `main` / respaldos | Rama **`lab-v2`** (auth, SOC, analytics) |

Misma **lógica de producto**; **IPs y IDs de AWS distintos**.

---

## 6. Reconfiguración obligatoria del FortiGate

Tras recrear AWS, el Forti **no hereda** las IPs antiguas. Se actualizó manualmente o con scripts desde la EC2 backend:

| Parámetro FortiGate | Valor AWS v3 |
|---------------------|--------------|
| Servidor RADIUS | `34.231.132.86:1812` UDP |
| Servidor syslog | `32.192.27.94:514` UDP |
| Redirect portal cautivo | `http://34.231.132.86:8000/conexion-exitosa` |
| Trusted Host API (usuario Dream) | `34.231.132.86/32` |
| API host | `fortidream.fortiddns.com:8443` (sin cambio de DDNS) |

Scripts de apoyo: `configure_fortigate_captive_aws.py`, `depurate_captive_portal_radius.py`, `map_captive_radius_full.py`, `FORTIGATE_TRUSTHOST_AWS.md`.

---

## 7. Validación post-migración

| Prueba | Resultado esperado |
|--------|-------------------|
| `GET /api/fortigate/health` | `reachable: true` |
| Login panel `admin` | JWT OK contra RDS v3 |
| `radtest` → backend | Access-Accept |
| Syslog Forti → EC2 syslog | Filas nuevas en `traffic_sessions` |
| Analytics / SOC | Gráficos y compliance operativos |
| `run_aws_smoke.py` | Suite PASS |

**Nota:** RDS y EC2 pueden quedar en estado **stopped** por ahorro de créditos; se **arrancan** con `aws rds start-db-instance` y start EC2 — **sin recrear** la instancia (ver `AWS_V3_OPERACION.md`).

---

## 8. Qué NO se migró / diferencias importantes

| Tema | Situación |
|------|-----------|
| Cuenta `34.192.x` | Congelada; solo emergencias |
| VPN IPsec AWS↔Forti | No recreada (Forti alcanzable por Internet) |
| TLS syslog `:6514` | v3 usa UDP `:514` (suficiente para lab) |
| Réplica exacta de 7 subnets | Sustituida por red mínima |
| Credenciales AWS / API keys | Nuevas en cuenta estudiante; no en Git |

---

## 9. Resumen en una frase

Se **extrajo** la arquitectura y datos de la cuenta AWS sin créditos mediante **volcado API + dump SQL + documentación**, y se **recreó** en la cuenta estudiante un **stack mínimo de 3 EC2 + RDS** con el **mismo código y base de datos**, re-apuntando el **FortiGate on-prem** a las **nuevas IPs públicas** — resultado: **AWS v3**, entorno activo del proyecto desde junio 2026.

---

## 10. Evolución post-migración (junio 2026)

Tras el corte a AWS v3, el producto siguió evolucionando en la misma cuenta sin recrear infraestructura:

| Fecha | Hito |
|-------|------|
| 2026-06-03 | SOC, RBAC, cautivo RADIUS depurado |
| 2026-06-06 | Bloqueos MAC FortiOS 6.2, comentarios SOC |
| 2026-06-11 | Panel Cisco online desde EC2 (jump SSH Forti); `lanClients` + `directLanClients`; deploy AWS |
| 2026-06-11 | **Sprint 7** §9: `security_alerts`, evaluador V2/V5, UI alertas, popup emergencia 24/7 con sirena |
| 2026-06-11 | Sirena popup validada en producción; Silenciar solo audio; `seed_test_security_alert.py` |

Las IPs públicas del mapa §7 se mantienen; ver `BITACORA.md` sesión 2026-06-11.

---

## 11. Referencias

- Operación diaria: `AWS_V3_OPERACION.md`  
- Inventario cuenta vieja: `deploy/aws-backup/INVENTARIO.md`  
- Guía recreación completa: `deploy/aws-backup/PROMPT_RECREACION.md`  
- Guía recreación mínima: `deploy/aws-backup/PROMPT_RECREACION_MINIMO.md`  
- Bitácora sesión: `BITACORA.md` § «AWS v3 (cuenta estudiante)»
