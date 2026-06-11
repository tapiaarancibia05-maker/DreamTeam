# Operación AWS v3 — entorno activo (VMs apagadas)

> **Cuenta:** `217722172106` (estudiante)  
> **Política desde 2026-06-03:** todo cambio de producto se **despliega y prueba en AWS v3** (nube). No usar VMs lab `.109`–`.112` ni entorno local como destino de ejecución.  
> **Fuente de verdad operativa:** este documento + `deploy/aws-backup/CAPTIVE_RADIUS_MAP.md`  
> **Release:** [`RELEASE_v3.0.0.md`](RELEASE_v3.0.0.md) · **Eval 3 (Cisco):** [`automation/README.md`](automation/README.md)

### Flujo de cambios (solo nube)

| Paso | Dónde |
|------|--------|
| 1. Editar código | Repo en PC → commit/push `lab-v2` (opcional) |
| 2. Backend | `deploy/aws-backup/deploy-soc-aws.ps1` o SCP a EC2 `34.231.132.86` + `systemctl restart fortilink-backend` |
| 3. Frontend | `deploy/aws-backup/deploy-frontend-aws.ps1` (build en PC, artefacto a EC2 `32.192.129.186`) |
| 4. BD / RADIUS | Scripts en EC2 backend: `migrate_*.py`, etc. |
| 5. Validar | `run_aws_smoke.py` desde PC o curl a URLs AWS |

---

## Mapa de servicios

| Rol | IP pública | Puerto | URL |
|-----|------------|--------|-----|
| Backend API + RADIUS | `34.231.132.86` | 8000, 1812/udp | http://34.231.132.86:8000 |
| Frontend dashboard | `32.192.129.186` | 3000 | http://32.192.129.186:3000 |
| Syslog + ingesta | `32.192.27.94` | 514/udp | — |
| RDS MySQL | endpoint en `.env` del backend | 3306 | solo desde VPC/SG |
| FortiGate | `fortidream.fortiddns.com` | 8443 (API/GUI) | DDNS on-prem |

---

## Credenciales (dos mundos)

| Uso | Dónde | Ejemplo |
|-----|--------|---------|
| **Panel FortiLink** | `dashboard_users` en RDS | `admin` / `FortiLink_Admin_2026!` |
| **API FortiGate** | Usuario REST **Dream** | `FORTIGATE_API_KEY` en backend AWS `.env.local` |

No mezclar: el JWT del dashboard no es el token del Forti.

---

## Backend AWS — variables mínimas (`.env.local` en EC2)

```env
FORTIGATE_HOST=fortidream.fortiddns.com:8443
FORTIGATE_API_KEY=<token Dream>
FORTIGATE_TOKEN_IN_QUERY=true
FORTIGATE_VERIFY_SSL=false
FORTIGATE_API_USER=Dream
FORTILINK_BACKEND_PUBLIC_IP=34.231.132.86

DB_HOST=<RDS endpoint>
DB_PORT=3306
DB_USER=admin
DB_PASSWORD=<secret>
DB_NAME=logs_seguridad

SOC_SYSLOG_HOST=32.192.27.94
SOC_BASELINE_ENABLE_WEB_FILTER=false
FORTILINK_RADIUS_NAME=RDS_RADIUS
FORTILINK_RADIUS_GROUP=FL_RADIUS_CP

CORS_ALLOWED_ORIGINS=http://32.192.129.186:3000,http://34.231.132.86:8000

# Cisco 2960 (salto Forti; ver docs/CISCO_AWS_FORTI_JUMP.md)
CISCO_TRANSPORT=forti_ssh
CISCO_LAN5_HOST=192.168.50.10
CISCO_SSH_USER=fortilink
CISCO_SSH_PASSWORD=
FORTIGATE_SSH_HOST=fortidream.fortiddns.com
FORTIGATE_USERNAME=
FORTIGATE_PASSWORD=
```

FortiGate **obligatorio** tras recrear AWS:

1. RADIUS → `34.231.132.86:1812`
2. Syslog → `32.192.27.94:514`
3. Trusted Host API Dream → `34.231.132.86/32` — ver `deploy/aws-backup/FORTIGATE_TRUSTHOST_AWS.md`

---

## Pruebas desde tu PC (sin VMs)

Desde la carpeta `FortiLink-Dash-Backend` (solo necesitas Python + red a Internet):

```powershell
$env:FORTILINK_API_BASE = "http://34.231.132.86:8000"
$env:SOC_SMOKE_USER = "admin"
$env:SOC_SMOKE_PASSWORD = "FortiLink_Admin_2026!"

python scripts/run_aws_smoke.py
python scripts/run_aws_full_test.py   # suite completa (frontend, dashboard, SOC IP/URL)
```

Qué valida `run_aws_smoke.py`:

1. Backend `/` y `/api/fortigate/health`
2. Login JWT en RDS vía AWS
3. `/api/soc/baseline/compliance` y listado de bloqueos
4. (Opcional) bloqueo IP de prueba RFC5737

`run_aws_full_test.py` añade OpenAPI SOC, frontend `/login`, dashboard-users, analytics, compliance 100% y bloqueo/desbloqueo IP + URL.

---

## Despliegue SOC en AWS (parche rápido)

Desde `deploy/aws-backup/` en PowerShell:

```powershell
.\deploy-soc-aws.ps1
```

Sube `app/soc/*`, `app/routers/soc.py`, `app/main.py` y reinicia `fortilink-backend`. Verifica OpenAPI con `soc/baseline`.

## Despliegue completo de cambios de código a AWS

1. Commit en Git (rama acordada, sin `.env.local` ni `.pem`).
2. SSH al backend (`34.231.132.86`):
   ```bash
   cd /ruta/FortiLink-Dash-Backend   # donde vive fortilink-backend.service
   git pull
   pip install -r requirements.txt   # requests, colorama si faltan
   sudo systemctl restart fortilink-backend
   curl -s http://127.0.0.1:8000/openapi.json | grep soc/baseline
   ```
3. Confirmar `.env.local` en la EC2 (plantilla `.env.aws.example`).
4. Desde tu PC: `python scripts/run_aws_smoke.py`

Scripts Forti (cautivo/RADIUS) se ejecutan **en el backend EC2** con el mismo `.env.local` del servidor:

```bash
cd FortiLink-Dash-Backend
python scripts/depurate_captive_portal_radius.py
python scripts/fortigate_baseline.py --status
```

---

## SOC baseline en AWS

| Acción | Cómo |
|--------|------|
| Solo lectura compliance | `python scripts/fortigate_baseline.py --status` en EC2 |
| API | `GET http://34.231.132.86:8000/api/soc/baseline/compliance` + JWT |
| UI (dashboard) | `http://32.192.129.186:3000/dashboard/soc/compliance` y `/blocks` (permisos `soc:view` / `soc:action`) |
| Bloqueo IP | `POST /api/soc/blocks/ips` — listado `GET …/ips` con comentario |
| Bloqueo MAC | `POST /api/soc/blocks/mac` — listado `GET …/macs` (FortiOS 6.2: `start-mac`/`end-mac`) |
| Política LAN MAC | Baseline **FP4-LAN** (política 98) — aplicar en Forti si el equipo campus sigue navegando |
| Parche SOC + UI | `deploy-soc-aws.ps1` + `deploy-frontend-aws.ps1` (2026-06-06: comentarios IP/MAC) |

---

## RDS y EC2 detenidos (consola “no aparece” / sin login)

La instancia **sí existe**; suele estar en estado **Stopped** (ahorro de créditos o parada manual).

| Recurso | Identificador | Región | Endpoint / IP |
|---------|---------------|--------|----------------|
| RDS MySQL | `bd-seguridad-proyecto` | `us-east-1` | `bd-seguridad-proyecto.cw1ou600cpu7.us-east-1.rds.amazonaws.com` |
| EC2 backend | `fortilink-backend` | `us-east-1` | `34.231.132.86` |
| EC2 frontend | `fortilink-frontend` | `us-east-1` | `32.192.129.186` |
| EC2 syslog | `fortilink-syslog` | `us-east-1` | `32.192.27.94` |

En consola AWS: cuenta **`217722172106`**, región **N. Virginia (us-east-1)** → RDS → Databases.

Arranque rápido (perfil CLI `cristian`):

```powershell
aws rds start-db-instance --db-instance-identifier bd-seguridad-proyecto --profile cristian --region us-east-1
aws rds wait db-instance-available --db-instance-identifier bd-seguridad-proyecto --profile cristian --region us-east-1
aws ec2 start-instances --instance-ids i-0e72e50da02c0a2da i-0b088ee58c12e8a44 i-0373246caeb59ae08 --profile cristian --region us-east-1
```

Credenciales RDS locales (no commitear): `deploy/aws-backup/created/secrets.local.json`.

**2026-06-03:** RDS + 3 EC2 estaban `stopped`; se iniciaron; `mysql SELECT 1` OK; `run_aws_smoke.py` PASS.

### RDS y usuarios del dashboard

| Verificación | Comando / resultado esperado |
|--------------|------------------------------|
| Conexión desde EC2 | `python scripts/diagnose_rds_dashboard_users.py` → `OK RDS dashboard_users` |
| Login panel | `admin` / `FortiLink_Admin_2026!` (tabla `dashboard_users`, no usuario Forti **Dream**) |
| API CRUD | `GET/PUT http://34.231.132.86:8000/api/dashboard-users` con JWT |

**Quién puede editar usuarios del panel:** solo cuentas con permiso `dashboard_users:manage` (en RDS: típicamente `admin` y `ctapiaa`).

Errores que **no** son fallo de RDS:

| Mensaje API | Causa |
|-------------|--------|
| 403 / No autorizado | Sesión sin `dashboard_users:manage` |
| 400 último administrador | Quitar el único admin activo con gestión de usuarios |
| 503 Base de datos no configurada | Faltan `DB_*` en `.env.local` del EC2 |

### Panel Cisco y Data Center (frontend AWS) — validado 2026-06-11

| Ruta | Notas |
|------|--------|
| http://32.192.129.186:3000/dashboard/datacenter | Topología ISP → Forti → Cisco |
| http://32.192.129.186:3000/dashboard/cisco | Puertos + **Detalle clientes LAN** (`lanClients`) |
| http://32.192.129.186:3000/dashboard | Forti + **Detalle clientes LAN** (`directLanClients`, sin duplicar PCs lan5) |

**Requisitos operativos:** `CISCO_TRANSPORT=forti_ssh` en EC2; CPE MitraStar con forward **22** → Forti; credenciales Forti SSH + Telnet switch en `.env.local`.

Scripts EC2:

| Script | Función |
|--------|---------|
| `test_cisco_forti_jump.py` | Prueba salto SSH → Telnet SW-LAN5 |
| `diagnose_cisco_forti_path.py` | Diagnóstico completo de ruta |
| `probe_cisco_enriched.py` | Interfaces + lanClients en consola |
| `probe_forti_direct_clients.py` | directLanClients y dedup lan5 |
| `enable_aws_ssh_for_cisco_jump.py` | Ajustes Forti (**riesgo GUI**) |
| `patch_cisco_env_remote.py` | Parche variables `CISCO_*` en EC2 |

**Forti:** no ejecutar scripts Cisco sin leer `docs/FORTI_ADMIN_RECOVERY.md` (riesgo quitar **https** en `wan1`).

### Sprint 7 — Alertas §9 y popup emergencia (2026-06-11)

| Ruta / recurso | Notas |
|----------------|--------|
| http://32.192.129.186:3000/dashboard/soc/alerts | Lista, filtros, evaluar reglas, bloquear |
| Cualquier `/dashboard/*` | `SecurityAlertWatchdog`: popup + sirena sincronizados; **Silenciar** solo corta audio |
| `migrate_security_alerts.py` | Ejecutar una vez en EC2 backend tras deploy |
| `evaluate_security_alerts.py` | Job manual; reglas **V2**, **V5** |
| `fortilink-security-alerts.timer` | Evaluación automática cada **10 min** (`setup-security-alerts-timer.sh`) |
| `run_security_alerts_e2e.py` | Prueba E2E API desde PC — ver `docs/SECURITY_ALERTS_E2E_AWS.md` |

Variables opcionales en `.env.local` backend: `ALERT_TRAFFIC_BYTES_THRESHOLD`, `ALERT_TRAFFIC_WINDOW_MINUTES`, `ALERT_COMPLIANCE_MIN_PCT`, `ALERT_DEDUP_MINUTES` (ver `.env.aws.example`).

---

## Qué no usar mientras VMs estén off

- `192.168.1.101` / `.109`–`.112` en `FORTIGATE_HOST` o `DB_HOST`
- `deploy/local/*.sh` salvo referencia histórica (`deploy/local/README.md`)
- `LAB_V2.md` como entorno de ejecución (solo documentación)

---

## Documentos relacionados

- `MANUAL_USUARIO_FORTILINK_DASH.md` — manual operador (v1.4, §7.3 alertas + popup)
- `MANUAL_PROGRAMADOR_BD_FORTILINK_DASH.md` — manual técnico (BD, API, v1.3, §8.10 alertas)
- `docs/NETWORK_SECURITY_ALERTS.md` — diseño e implementación alertas §9
- `docs/CISCO_AWS_FORTI_JUMP.md` — Cisco desde AWS vía Forti
- `docs/CISCO_2960_LAN5_SETUP.md` — switch lan5
- `docs/FORTI_ADMIN_RECOVERY.md` — recuperar GUI Forti tras scripts AWS
- `deploy/aws-backup/PROMPT_RECREACION_MINIMO.md` — recrear stack
- `deploy/aws-backup/CAPTIVE_RADIUS_MAP.md` — cautivo + RADIUS
- `FortiLink-Dash-Backend/docs/SOC_BASELINE.md` — motor SOC
- `PENDIENTES.md` — tareas abiertas
