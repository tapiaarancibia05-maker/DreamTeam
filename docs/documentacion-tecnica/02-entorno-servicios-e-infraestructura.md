# Parte II — Entorno, herramientas, servicios e infraestructura

Esta sección documenta **todo lo que se utilizó** para construir y operar FortiLink Dash: acuerdos del equipo, stack tecnológico, servicios cloud y laboratorio físico.

---

## 2.1 Entorno de trabajo acordado

| Ámbito | Decisión del equipo |
|--------|---------------------|
| **Unidad / curso** | Laboratorio de conectividad con FortiGate físico y PCs en LAN |
| **Desarrollo** | Máquinas locales (Windows/Linux) + IDE (VS Code / Cursor) |
| **Integración** | Repositorio GitHub monorepo |
| **Producción académica** | AWS cuenta estudiante `217722172106`, región **us-east-1** |
| **Lab virtual histórico** | VMs `192.168.1.109`–`.112` (referencia v2; **apagadas**; reemplazadas por AWS v3) |

El entorno **activo** para pruebas y demo es **AWS v3** (ver [`AWS_V3_OPERACION.md`](../../AWS_V3_OPERACION.md)).

---

## 2.2 Herramientas de desarrollo

| Herramienta | Uso |
|-------------|-----|
| **Git / GitHub** | Control de versiones; rama `lab-v2` |
| **Python 3.11+** | Backend, scripts Forti, ingesta syslog |
| **Node.js 20+ / npm** | Frontend Next.js |
| **Docker / Docker Compose** | Desarrollo local opcional |
| **AWS CLI** (perfil `cristian`) | EC2, RDS, VPC, despliegue |
| **OpenSSH** | Acceso a EC2 con key `fortilink-lab.pem` |
| **PowerShell / Bash** | Scripts de despliegue en `deploy/` |

---

## 2.3 Stack de aplicación

### Backend

| Componente | Tecnología |
|------------|------------|
| Framework API | **FastAPI** (Python) |
| Servidor ASGI | **Uvicorn** |
| Cliente FortiGate | **requests** (API REST v2) |
| Base de datos | **PyMySQL** |
| Autenticación panel | **JWT** (PyJWT) + **bcrypt** |
| Validación | **Pydantic** |

### Frontend

| Componente | Tecnología |
|------------|------------|
| Framework UI | **Next.js 15** (App Router) |
| Lenguaje | **TypeScript** |
| Estilos | **Tailwind CSS** |
| Componentes | **shadcn/ui** (Radix) |
| Gráficos | **Recharts** |

### Servicios en EC2 backend (mismo host)

| Servicio | Puerto | Función |
|----------|--------|---------|
| `fortilink-backend` | 8000 (HTTP/S) | API REST + documentación OpenAPI |
| **FreeRADIUS** | 1812/udp | Autenticación portal cautivo → RDS |

---

## 2.4 Base de datos

| Parámetro | Valor (AWS v3) |
|-----------|----------------|
| Motor | **Amazon RDS MySQL 8.4.5** |
| Identificador | `bd-seguridad-proyecto` |
| Base de datos | `logs_seguridad` |
| Clase | `db.t3.micro`, 20 GB gp2, cifrado |
| Acceso | Solo desde VPC (SG EC2 → SG RDS :3306) |
| Usuario aplicación | `admin` (credencial en `.env.local`, no en Git) |

**Tablas principales:** `dashboard_users`, `users`, `traffic_sessions`, `ingest_cursor`, catálogos, vista `radcheck` (RADIUS).

Detalle de esquema: [`MANUAL_PROGRAMADOR_BD_FORTILINK_DASH.md`](../../MANUAL_PROGRAMADOR_BD_FORTILINK_DASH.md).

---

## 2.5 Infraestructura AWS v3 (mapa de servicios)

| Rol | Recurso | IP / endpoint pública |
|-----|---------|------------------------|
| Backend + RADIUS | EC2 `fortilink-backend` | `34.231.132.86` |
| Frontend | EC2 `fortilink-frontend` | `32.192.129.186` :3000 |
| Syslog + ingesta | EC2 `fortilink-syslog` | `32.192.27.94` :514/udp |
| Base de datos | RDS `bd-seguridad-proyecto` | endpoint privado en VPC |
| Red | VPC `10.0.0.0/16`, subnet pública `10.0.100.0/24`, subnets RDS en 2 AZ | — |

Scripts de creación: `deploy/aws-backup/create-network-minimal.ps1`, `create-compute-minimal.ps1`, `deploy-aws.ps1`.  
Estado JSON: `deploy/aws-backup/created/*.json`.

### Servicios AWS utilizados (lista)

- Amazon **EC2** (3 instancias t3.micro)
- Amazon **RDS** (MySQL)
- Amazon **VPC** (subnets, route tables, Internet Gateway)
- **Elastic IP** asociadas a EC2
- **Security Groups** (bastion + RDS)
- **KMS** (cifrado RDS)

**No utilizados** en v3 (por costo/alcance): NAT Gateway, VPN site-to-site AWS↔Forti (documentado como fuera de alcance en `docs/GUIA_IPSEC_FORTIGATE_AWS.md`).

---

## 2.6 Laboratorio físico y red on-prem

| Elemento | Detalle |
|----------|---------|
| **FortiGate** | FGT-50E, hostname Forti_Dream, DDNS `fortidream.fortiddns.com` |
| **WAN** | Conexión a ISP; API accesible desde AWS por HTTPS |
| **LAN** | Interfaces `lan` … `lan5` (cautivo RADIUS hacia AWS) |
| **Switch Cisco** | **Catalyst 2960** SW-LAN5 en **lan5** — gestión `192.168.50.10/24`, uplink **Gi0/1** al Forti |
| **CPE / perímetro** | MitraStar reenvía **8443** (API/GUI Forti) y **22** (SSH jump AWS→Forti) |
| **Clientes** | PCs en Fa* del switch (ej. `192.168.50.11`); portal cautivo `@duocuc` |

Integración Forti → nube:

| Servicio | Destino AWS v3 |
|----------|----------------|
| Syslog | `32.192.27.94:514` UDP |
| RADIUS | `34.231.132.86:1812` UDP |
| API (trusthost) | IP backend `34.231.132.86/32` |

---

## 2.7 Librerías y dependencias (referencia)

### Backend (`requirements.txt` — principales)

- `fastapi`, `uvicorn`, `pydantic`
- `pymysql`, `python-dotenv`
- `requests`, `PyJWT`, `bcrypt`
- `python-multipart` (CSV usuarios)

### Frontend (`package.json` — principales)

- `next`, `react`, `react-dom`
- `tailwindcss`, `lucide-react`
- `recharts`
- Herramientas dev: `typescript`, `eslint`

Listado exacto y versiones: archivos en cada subproyecto del repositorio.

---

## 2.8 Servicios systemd (Linux en EC2)

| Unidad | Host | Función |
|--------|------|---------|
| `fortilink-backend.service` | Backend | API FastAPI |
| `fortilink-frontend.service` | Frontend | Next.js producción |
| `fortilink-ingest.timer` + `.service` | Syslog | Ingesta cada 1 min → RDS |
| `fortilink-security-alerts.timer` + `.service` | Backend | Evalúa reglas §9 cada 10 min |
| `rsyslog` | Syslog | Recepción logs FortiGate |

---

## 2.9 Automatización (Evaluación 3) y panel Cisco

| Artefacto | Estado |
|-----------|--------|
| `automation/ansible/` — `ios_facts.yml`, inventario `cisco_lan5` | En repo; ejecución desde PC campus |
| `automation/pyats/` | En repo |
| Panel `/dashboard/cisco` desde AWS | **Operativo** (salto SSH Forti + Telnet switch) |
| Alertas §9 + popup emergencia | **Operativo** (Sprint 7; poll 12 s, sirena WAV bucle muteado/unmute; validado AWS) |
| NETCONF en IOS 12.2 | No viable; documentado en `docs/EVALUACION3_AUTOMATION.md` |

Backend AWS alcanza el 2960 vía `CISCO_TRANSPORT=forti_ssh` (`docs/CISCO_AWS_FORTI_JUMP.md`).

---

## 2.10 Matriz resumen: qué servicio usa qué

| Servicio externo | Lo usa |
|------------------|--------|
| FortiGate API | Backend (panel, SOC, health, jump SSH a Cisco) |
| Cisco 2960 (Telnet) | Backend vía salto Forti (panel Cisco) |
| RDS MySQL | Backend, FreeRADIUS, ingesta syslog |
| FreeRADIUS | FortiGate (cautivo) |
| Syslog Forti | EC2 syslog → archivo → script → RDS |
| GitHub | Código y documentación |
| Navegador del operador | Frontend |

---

*Parte II — entorno completo para “imaginar el terreno” sin estar en el aula. Continuar con [Parte III](./03-arquitectura-e-integracion.md).*
