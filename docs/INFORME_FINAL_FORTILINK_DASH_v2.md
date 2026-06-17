# DUOC UC — Escuela de Informática y Telecomunicaciones

**Ingeniería en Conectividad y Redes**

# FortiLink Dash

Plataforma web de monitoreo, gestión y seguridad operativa para FortiGate

## INFORME FINAL DE PROYECTO (v2)

| Campo | Valor |
|-------|-------|
| Asignatura | Redes / SDN |
| Equipo | DreamTeam |
| Entorno activo | AWS v3 (cuenta estudiante `217722172106`) |
| Rama Git | `lab-v2` |
| Fecha | junio de 2026 (actualizado 2026-06-11) |
| Supersede | `INFORME_FINAL_FORTILINK_DASH (1).docx` (corte ~2026-06-06) |

---

## 1. Resumen ejecutivo

FortiLink Dash es una plataforma web que centraliza la operación de un laboratorio SDN/FortiGate, unificando en un solo panel tareas que antes exigían acceder a la consola del firewall o a varios servicios por separado. El sistema integra monitoreo de interfaces, analítica de tráfico, un módulo de seguridad operativa (SOC), gestión de identidades, integración con un switch Cisco Catalyst 2960 y **alertas automáticas de violación de seguridad (§9)** con respuesta en tiempo real (popup + sirena).

El proyecto se desarrolló con arquitectura desacoplada: backend FastAPI, frontend Next.js, base de datos MySQL en Amazon RDS y despliegue sobre instancias EC2. Durante junio de 2026 se ejecutó la migración completa hacia la cuenta estudiante (AWS v3). En la segunda quincena se cerraron Sprint 7 (alertas §9) y la administración del switch Cisco desde la nube vía salto SSH Forti.

**Compilación verificada (2026-06-11):** backend FastAPI con rutas SOC alertas; frontend `next build` con **17** páginas estáticas.

### 1.1 Estado de capacidades

| Capacidad | Estado |
|-----------|--------|
| Login JWT + RBAC (12 permisos, 3 roles) | Implementado |
| Panel FortiGate (interfaces, `directLanClients`, acciones admin) | Implementado |
| Analytics de tráfico (syslog → RDS → gráficos) | Implementado |
| SOC (baseline FortiGate, bloqueos IP/MAC/URL, auditoría) | Implementado |
| Bloqueo por mal uso desde Analytics | Implementado |
| Usuarios panel + usuarios red (cautivo/RADIUS) | Implementado |
| Portal cautivo + página éxito post-login | Implementado |
| Panel Cisco Catalyst 2960 (lan5) + `lanClients` | Implementado y validado AWS (jump Forti SSH) |
| Topología Data Center | Implementado |
| Deduplicación clientes lan5 (Forti vs Cisco) | Implementado |
| Automatización Eval 3 (Ansible, pyATS, scripts) | Implementado en repositorio |
| Alertas automáticas §9 (V2/V5) + popup emergencia + sirena | Implementado Sprint 7 — validado AWS |
| Timer evaluación alertas (systemd, cada 10 min) | Implementado en EC2 backend |

> **CAPTURA C-00 (opcional)** — *Portada del informe PDF*  
> **Tipo:** Composición con logo Duoc UC, título «FortiLink Dash», equipo DreamTeam, fecha junio 2026 y URL `http://32.192.129.186:3000`.  
> **Archivo sugerido:** `docs/evidencias/eval3/00-portada.png` (solo si la portada del Word no lleva imagen).

---

## 2. Descripción del software y gestión del proyecto

### 2.1 Nombre y propósito

FortiLink Dash es una plataforma web de monitoreo, gestión y seguridad operativa orientada a un FortiGate de laboratorio (modelo FGT-50E, firmware 6.2.x). El software no reemplaza al FortiGate: lo complementa mediante su API REST y servicios de red (RADIUS, syslog).

| Objetivo | Descripción |
|----------|-------------|
| Visibilidad | Estado de interfaces LAN, clientes conectados y capacidad de enlace |
| Operación | Activar/desactivar interfaces autorizadas desde el navegador |
| Analítica | Gráficos de tráfico a partir de syslog del FortiGate |
| Seguridad (SOC) | Cumplimiento de baseline, bloqueo IP/URL/MAC y alertas §9 |
| Identidad | Gestión de usuarios del panel y del portal cautivo (RADIUS) |

### 2.2 Público objetivo

| Perfil | Uso |
|--------|-----|
| Administrador del laboratorio | Configuración completa, usuarios del panel, SOC, FortiGate |
| Supervisor / operador | Monitoreo, analytics, bloqueos SOC, alertas, usuarios de red |
| Usuario de solo lectura | Consulta de interfaces y clientes LAN |
| Usuario final de la red | Portal cautivo del FortiGate (credenciales en tabla `users`) |

### 2.3 Funcionalidades principales

1. **Panel FortiGate** — interfaces físicas/lógicas; **Detalle clientes LAN** (`directLanClients`; en lan5 solo el switch, sin duplicar PCs del 2960).
2. **Panel Cisco** — puertos Catalyst 2960; **Detalle clientes LAN** (`lanClients` por puerto conectado).
3. **Data Center** — topología ISP → FortiGate → Cisco con enlaces a cada panel.
4. **Analytics** — resumen, servicios, destinos, banda ancha y ranking de sitios por usuario.
5. **SOC** — compliance de baseline Forti; bloqueo/desbloqueo IP, URL y MAC; **alertas §9** en `/dashboard/soc/alerts`.
6. **Popup emergencia 24/7** — `SecurityAlertWatchdog`: sirena + aviso a pantalla completa ante alertas nuevas; **Silenciar** solo corta audio; **Atender y bloquear** abre respuesta/enforce.
7. **Usuarios de red** — CRUD e importación CSV para RADIUS/portal cautivo.
8. **Usuarios del dashboard** — cuentas del panel con roles y permisos granulares (JWT).
9. **Autenticación** — login seguro con sesión y permisos por ruta.

> **CAPTURA C-01** — *Insertar aquí (después de §2.3, antes de §2.4)*  
> **Tipo:** Pantalla de login del panel (`/login`). Debe verse el formulario usuario/contraseña y la URL `32.192.129.186:3000/login` en la barra del navegador.  
> **Cómo obtenerla:** Navegador en modo incógnito → http://32.192.129.186:3000/login → captura de ventana completa.  
> **Archivo:** `docs/evidencias/eval3/01-login.png`

> **CAPTURA C-02** — *Insertar aquí (después de C-01 o junto a punto 1 Panel FortiGate)*  
> **Tipo:** Panel FortiGate (`/dashboard`) con tabla de interfaces **y** sección expandida **«Detalle clientes LAN»**. En **lan5** debe aparecer solo el switch Cisco (`192.168.50.10`), sin duplicar PCs del 2960.  
> **Cómo obtenerla:** Login como `admin` → Dashboard → desplazar hasta «Detalle clientes LAN» → captura que incluya al menos una fila de interfaz y la tabla de clientes.  
> **Archivo:** `docs/evidencias/eval3/02-fortigate-clientes-lan.png`

> **CAPTURA C-03** — *Insertar aquí (punto 3 Data Center)*  
> **Tipo:** Vista **Data Center** (`/dashboard/datacenter`): diagrama ISP → FortiGate → Cisco con los tres nodos visibles y enlaces clicables.  
> **Archivo:** `docs/evidencias/eval3/03-datacenter.png`

> **CAPTURA C-04** — *Insertar aquí (punto 2 Panel Cisco)*  
> **Tipo:** Panel Cisco (`/dashboard/cisco`): tabla de puertos (Puerto, Estado, Descripción, VLAN, Velocidad) **y** bloque **«Detalle clientes LAN»** con al menos un PC en un puerto Fa (hostname o IP visible).  
> **Archivo:** `docs/evidencias/eval3/04-cisco-lanclients.png`

> **CAPTURA C-05** — *Insertar aquí (punto 4 Analytics)*  
> **Tipo:** Pantalla Analytics (`/dashboard/analytics`) con KPIs superiores (sesiones, tráfico, usuarios) y al menos un gráfico con datos (no vacío).  
> **Archivo:** `docs/evidencias/eval3/05-analytics.png`

> **CAPTURA C-06** — *Insertar aquí (punto 5 SOC — compliance)*  
> **Tipo:** SOC Cumplimiento (`/dashboard/soc/compliance`): porcentaje de compliance, tarjetas de reglas y lista de hallazgos (aunque sea parcial).  
> **Archivo:** `docs/evidencias/eval3/06-soc-compliance.png`

> **CAPTURA C-07** — *Insertar aquí (punto 5 SOC — bloqueos, opcional recomendado)*  
> **Tipo:** SOC Bloqueos (`/dashboard/soc/blocks`): pestaña IP o MAC con al menos una entrada en la lista o formulario de bloqueo visible.  
> **Archivo:** `docs/evidencias/eval3/07-soc-blocks.png`

> **CAPTURA C-08** — *Insertar aquí (punto 5 SOC — alertas)*  
> **Tipo:** SOC Alertas (`/dashboard/soc/alerts`): listado con al menos una alerta (ideal: regla **V2** o **[PRUEBA E2E]**), badges de severidad y contadores «Abiertas».  
> **Cómo obtenerla:** Tras `seed_test_security_alert.py` en EC2 o alerta real → abrir la pestaña Alertas.  
> **Archivo:** `docs/evidencias/eval3/08-soc-alerts.png`

> **CAPTURA C-09** — *Insertar aquí (punto 6 Popup emergencia)*  
> **Tipo:** **Popup de emergencia** a pantalla completa (fondo oscurecido): título «ALERTA DE CIBERSEGURIDAD», badge severidad/regla (ej. MEDIUM · V2), mensaje con usuario/IP y botones **Silenciar** y **Atender y bloquear**. La sirena no se ve en captura; basta el modal.  
> **Cómo obtenerla:** Con sesión abierta en cualquier `/dashboard/*`, ejecutar `python3 scripts/seed_test_security_alert.py` en backend → esperar ~12 s → capturar antes de cerrar el popup.  
> **Archivo:** `docs/evidencias/eval3/09-popup-emergencia.png`

### 2.4 Ciclo de vida y mantenimiento

| Fase | Práctica en el proyecto |
|------|-------------------------|
| Análisis | Requerimientos de monitoreo Forti, cautivo, analytics y rúbrica académica |
| Diseño | Arquitectura separada frontend/backend; BD `logs_seguridad`; despliegue AWS |
| Implementación | Repositorio monorepo; ramas Git; despliegue en EC2 + RDS |
| Pruebas | `run_aws_smoke.py`, `run_aws_full_test.py`, `run_security_alerts_e2e.py` |
| Despliegue | Scripts en `deploy/aws-backup/`; servicios systemd en Linux |
| Operación | Runbook `AWS_V3_OPERACION.md`; bitácora continua |
| Mantenimiento | Correcciones en `BITACORA.md`; pendientes en `PENDIENTES.md` |

El mantenimiento se clasifica en **correctivo** (errores de sesión, portal cautivo, conectividad RDS), **evolutivo** (SOC, RBAC, Cisco AWS, alertas §9 Sprint 7, Ansible/pyATS) y **preventivo** (respaldos, snapshots AWS, tags Git).

### 2.5 Control de cambios y flujo de trabajo

El control de versiones usa Git en GitHub (equipo DreamTeam, rama `lab-v2`):

1. Desarrollo local o en Cursor → commit en `lab-v2`.
2. `git push origin lab-v2`.
3. Despliegue manual a AWS (`deploy-soc-aws.ps1`, `deploy-frontend-aws.ps1`).
4. Validación smoke / pruebas E2E en laboratorio y AWS.
5. Registro en `BITACORA.md` en espejo con el prompt maestro.

| Regla | Motivo |
|-------|--------|
| No commitear `.env.local`, llaves `.pem` ni `secrets.local.json` | Seguridad |
| Documentar cambios en bitácora y prompt maestro | Trazabilidad |
| Cambios pequeños y verificables | Rollback sencillo en EC2 |
| Producción histórica (`34.192.x`) congelada; operar en AWS v3 | Evitar mezclar entornos |

---

## 3. Entorno, herramientas, servicios e infraestructura

### 3.1 Entorno de trabajo

| Ámbito | Decisión |
|--------|----------|
| Unidad / curso | Laboratorio FortiGate físico y PCs en LAN |
| Desarrollo | Máquinas locales + IDE (VS Code / Cursor) |
| Integración | Repositorio GitHub monorepo |
| Producción académica | AWS cuenta `217722172106`, región `us-east-1` |
| Lab virtual histórico | VMs `192.168.1.109`–`.112` (apagadas; reemplazadas por AWS v3) |

> **CAPTURA C-10 (opcional)** — *Insertar aquí (§3.4 Infraestructura)*  
> **Tipo:** Consola AWS (EC2 o diagrama): las **3 instancias** `fortilink-backend`, `fortilink-frontend`, `fortilink-syslog` en estado **running** y RDS `bd-seguridad-proyecto`. Ocultar datos sensibles de cuenta.  
> **Archivo:** `docs/evidencias/eval3/10-aws-ec2-rds.png`

### 3.2 Stack tecnológico

**Backend:** FastAPI, Uvicorn, requests (Forti API v2), PyMySQL, JWT + bcrypt, Pydantic.

**Frontend:** Next.js 15 (App Router), TypeScript, Tailwind CSS, shadcn/ui, Recharts.

### 3.3 Base de datos

| Parámetro | Valor (AWS v3) |
|-----------|----------------|
| Motor | Amazon RDS MySQL 8.4.5 |
| Identificador | `bd-seguridad-proyecto` |
| Base de datos | `logs_seguridad` |
| Clase | db.t3.micro, 20 GB gp2, cifrado |
| Acceso | Solo desde VPC (SG EC2 → SG RDS :3306) |

**Tablas principales:** `dashboard_users`, `users`, `traffic_sessions`, `ingest_cursor`, `blocked_devices`, **`security_alerts`**, vista `radcheck` (RADIUS).

### 3.4 Infraestructura AWS v3

| Rol | IP / endpoint |
|-----|---------------|
| Backend + RADIUS | `34.231.132.86` |
| Frontend | `32.192.129.186:3000` |
| Syslog + ingesta | `32.192.27.94:514/udp` |
| RDS | endpoint privado en VPC |

Servicios AWS: EC2 (3× t3.micro), RDS MySQL, VPC, Elastic IP, Security Groups, KMS. Omitidos: NAT Gateway, VPN site-to-site.

### 3.5 Laboratorio físico

| Elemento | Detalle |
|----------|---------|
| FortiGate | FGT-50E, `fortidream.fortiddns.com` |
| LAN | Interfaces `lan` … `lan5` (cautivo RADIUS hacia AWS) |
| Switch Cisco | Catalyst 2960 en lan5 (`192.168.50.10/24`) |
| CPE | MitraStar reenvía 8443 (API) y 22 (SSH jump AWS→Forti) |
| Clientes | PCs en Fa* del switch; portal cautivo `@duocuc` |

### 3.6 Servicios systemd (EC2 Linux)

| Unidad | Host | Función |
|--------|------|---------|
| `fortilink-backend.service` | Backend | API FastAPI |
| `fortilink-frontend.service` | Frontend | Next.js producción |
| `fortilink-ingest.timer` + `.service` | Syslog | Ingesta cada 1 min → RDS |
| `fortilink-security-alerts.timer` + `.service` | Backend | Evalúa reglas §9 cada 10 min |
| `rsyslog` | Syslog | Recepción logs FortiGate |

> **CAPTURA C-11** — *Insertar aquí (§3.6, después de la tabla systemd)*  
> **Tipo:** Terminal SSH en EC2 backend: salida de `systemctl is-active fortilink-backend fortilink-security-alerts.timer` mostrando **active** (o `systemctl list-timers` con próxima ejecución del timer de alertas).  
> **Archivo:** `docs/evidencias/eval3/11-systemd-timer-alertas.png`

---

## 4. Arquitectura del software e integración

### 4.1 Componentes principales

| Componente | Ubicación | Descripción |
|------------|-----------|-------------|
| Frontend Next.js | `32.192.129.186:3000` | Interfaz web del operador |
| Backend FastAPI + FreeRADIUS | `34.231.132.86` | API REST + autenticación cautivo |
| Syslog + ingesta | `32.192.27.94` | Recepción y procesamiento de logs |
| RDS MySQL | VPC privado | Base de datos central |
| FortiGate FGT-50E | On-prem (DDNS) | Firewall y punto de autenticación |
| Cisco Catalyst 2960 | On-prem lan5 | Switch de acceso |

### 4.2 Flujos de red principales

| Origen | Destino | Protocolo | Propósito |
|--------|---------|-----------|-----------|
| Operador | Frontend EC2 | HTTP/HTTPS | Panel web |
| Frontend | Backend | JWT REST `/api/*` | Operaciones |
| Backend | FortiGate | HTTPS API v2 | Panel, SOC, health, jump SSH |
| Backend | RDS | MySQL 3306 | Usuarios, analytics, alertas |
| FortiGate | Syslog EC2 | UDP 514 | Logs de tráfico |
| FortiGate | Backend RADIUS | UDP 1812 | Portal cautivo |
| Backend | Cisco 2960 | SSH Forti → Telnet 23 | Panel Cisco |

### 4.3 Integración por flujo

**Panel web:** login JWT → `RouteGuard` por permisos → peticiones a `NEXT_PUBLIC_API_URL`.

**Portal cautivo:** Forti → RADIUS backend → vista `radcheck` → `users` en RDS → syslog con campo `user`.

**Analytics:** syslog UDP → rsyslog → ingesta cada minuto → `traffic_sessions` → `/api/analytics/*`.

**SOC bloqueos:** `/api/soc/blocks/*` → token API Dream → objetos Forti (`SOC_BLOCKLIST`) + auditoría `blocked_devices`.

**SOC alertas §9:**

```
Timer systemd (10 min) → evaluate_security_alerts.py → alert_evaluator (V2, V5) → security_alerts (RDS)
SecurityAlertWatchdog (poll 12 s) → popup + sirena → Silenciar / Atender y bloquear → PATCH / enforce
```

**Cisco lan5:** backend SSH a Forti → `execute telnet 192.168.50.10` → `GET /api/cisco/interfaces` con `lanClients`. En Forti, `directLanClients` no duplica PCs ya visibles en el panel Cisco.

> **CAPTURA C-12** — *Insertar aquí (§4.3, flujo Cisco lan5)*  
> **Tipo:** Terminal (PC o SSH): salida exitosa de `python3 scripts/test_cisco_forti_jump.py` **o** `probe_cisco_enriched.py` mostrando interfaces y `lanClients` (hostname del PC en Fa0/x).  
> **Archivo:** `docs/evidencias/eval3/12-cisco-jump-terminal.png`

> **CAPTURA C-13 (opcional)** — *Insertar aquí (§4.3, portal cautivo)*  
> **Tipo:** Navegador en PC del laboratorio: página **portal cautivo Forti** con login `@duocuc` **o** página de éxito `http://34.231.132.86:8000/conexion-exitosa` tras autenticación.  
> **Archivo:** `docs/evidencias/eval3/13-cautivo-o-exito.png`

### 4.4 Seguridad en la arquitectura

| Frontera | Mecanismo |
|----------|-----------|
| Panel ↔ Backend | JWT 12 h |
| Backend ↔ RDS | SG restringido, `.env.local` |
| Backend ↔ Forti | Token API Dream, trusthost IP AWS |
| Forti ↔ RADIUS | Secreto FreeRADIUS |

### 4.5 Endpoints expuestos (mapa rápido)

| Área | API base | Persistencia |
|------|----------|--------------|
| Auth | `/api/auth/*` | RDS `dashboard_users` |
| FortiGate | `/api/fortigate/*` | Forti + `directLanClients` |
| Usuarios red | `/api/users` | RDS `users` |
| Analytics | `/api/analytics/*` | RDS `traffic_sessions` |
| SOC | `/api/soc/*` | Forti CMDB + RDS `security_alerts` |
| Cisco | `/api/cisco/*` | Switch (tiempo real vía jump) |

---

## 5. Compilación y estado del proyecto

**Backend:** FastAPI con rutas SOC alertas. **Frontend:** 17 páginas estáticas.

### 5.1 Backend — API REST (grupos principales)

| Grupo | Endpoints | Permiso |
|-------|-----------|---------|
| Auth `/api/auth` | POST `/login`, GET `/me`, GET `/permissions` | — |
| Usuarios red `/api/users` | CRUD + POST `/import-csv` | `network_users:manage` |
| Usuarios panel `/api/dashboard-users` | CRUD + catálogo permisos | `dashboard_users:manage` |
| FortiGate `/api/fortigate` | health, status, interfaces, acciones | admin / operador |
| Analytics `/api/analytics` | summary, services, domains, bandwidth, ranking | `analytics:view` |
| SOC `/api/soc` | bloqueos, baseline/compliance, **alerts** (GET/summary/evaluate/PATCH/enforce) | `soc:view` / `soc:action` |
| Cisco `/api/cisco` | health, device, interfaces, PUT puerto | `cisco:view` / `cisco:action` |

### 5.2 Frontend — rutas (17 páginas)

| Ruta | Función |
|------|---------|
| `/login` | Autenticación JWT |
| `/dashboard` | Panel FortiGate + clientes LAN |
| `/dashboard/analytics` | KPIs, gráficos, bloqueo abuso |
| `/dashboard/soc/compliance` | Cumplimiento baseline |
| `/dashboard/soc/blocks` | Bloqueos IP/MAC/URL + auditoría |
| `/dashboard/soc/alerts` | Alertas violación seguridad |
| `/dashboard/cisco` | Switch Catalyst 2960 |
| `/dashboard/datacenter` | Topología ISP → Forti → Cisco |
| `/dashboard/configuracion/usuarios-dashboard` | CRUD panel + permisos |
| `/dashboard/configuracion/usuarios-red` | CRUD red + CSV |

Además: `SecurityAlertWatchdog` en layout dashboard (popup + sirena 24/7).

### 5.3 Base de datos (`logs_seguridad`)

| Tabla / vista | Uso |
|---------------|-----|
| `dashboard_users` | Login panel, RBAC |
| `users` + `radcheck` | Portal cautivo / FreeRADIUS |
| `traffic_sessions` | Analytics; fuente regla alerta V2 |
| `ingest_cursor` | Cursor ingesta syslog |
| `blocked_devices` | Auditoría bloqueos SOC |
| `security_alerts` | Alertas §9 (V2/V5) |
| `security_events` | Legado |

### 5.4 Automatización (Evaluación 3)

| Artefacto | Propósito |
|-----------|-----------|
| `ansible/playbooks/ios_facts.yml` | Facts IOS vía Ansible |
| `ansible/playbooks/apply_baseline.yml` | Baseline del switch |
| `scripts/apply_lan5_baseline.py` | Baseline Telnet Python |
| `pyats/test_connectivity.py` | Prueba pyATS |
| `docs/EVALUACION3_AUTOMATION.md` | Plan y limitaciones 2960 |

> **CAPTURA C-14 (opcional campus)** — *Insertar aquí (§5.4 Automatización)*  
> **Tipo:** Terminal con salida de `ansible-playbook -i inventory/hosts.yml playbooks/ios_facts.yml` (facts del 2960) **o**, si no hay Ansible en campus, reutilizar **C-12** como evidencia de automatización vía scripts Python.  
> **Archivo:** `docs/evidencias/eval3/14-ansible-ios-facts.png`

---

## 6. Migración de infraestructura a AWS v3

### 6.1 Motivo

La cuenta AWS original (`957266312578`) quedó sin créditos. Se documentó lo existente, se extrajo configuración y datos, y se recreó un stack mínimo en la cuenta estudiante (`217722172106`), denominado **AWS v3**.

### 6.2 Fases

1. **Extracción:** inventario AWS API, dump SQL `logs_seguridad`, respaldos FreeRADIUS y FortiGate.
2. **Estrategia:** recreación mínima (sin NAT, sin VPN IPsec).
3. **Recreación:** `create-network-minimal.ps1`, `create-compute-minimal.ps1`, restore RDS, `deploy-aws.ps1`, reconfiguración FortiGate.

### 6.3 Comparativa de entornos

| Elemento | Cuenta original | AWS v3 estudiante |
|----------|-----------------|-------------------|
| Backend | `34.192.212.126` | `34.231.132.86` |
| Frontend | `54.243.81.170` | `32.192.129.186` |
| Syslog | `52.4.87.6` | `32.192.27.94` |
| Key SSH | `llave.pem` | `fortilink-lab.pem` |
| Código | Rama `main` | Rama `lab-v2` |

### 6.4 Reconfiguración FortiGate

| Parámetro | Valor AWS v3 |
|-----------|--------------|
| RADIUS | `34.231.132.86:1812` UDP |
| Syslog | `32.192.27.94:514` UDP |
| Redirect cautivo | `http://34.231.132.86:8000/conexion-exitosa` |
| Trusted Host API Dream | `34.231.132.86/32` |

> **CAPTURA C-15 (opcional)** — *Insertar aquí (§6.4 Reconfiguración FortiGate)*  
> **Tipo:** GUI FortiGate: pantalla **RADIUS** con servidor `34.231.132.86:1812` y/o **Syslog** con destino `32.192.27.94:514` (recortar secretos).  
> **Archivo:** `docs/evidencias/eval3/15-forti-radius-syslog.png`

### 6.5 Validación post-migración

| Prueba | Resultado |
|--------|-----------|
| `GET /api/fortigate/health` | `reachable: true` |
| Login panel | JWT OK |
| `radtest` | Access-Accept |
| Syslog → RDS | Filas en `traffic_sessions` |
| `run_aws_smoke.py` | PASS |

> **CAPTURA C-16** — *Insertar aquí (§6.5 Validación)*  
> **Tipo:** Terminal local: salida de `python FortiLink-Dash-Backend/scripts/run_aws_smoke.py` con resultado **PASS** / sin errores críticos.  
> **Archivo:** `docs/evidencias/eval3/16-aws-smoke-pass.png`

---

## 7. Operación del entorno AWS v3

### 7.1 Flujo de cambios

Desde 2026-06-03 todo cambio se despliega en AWS v3: editar código → `deploy-soc-aws.ps1` / `deploy-frontend-aws.ps1` → validar con `run_aws_smoke.py` o E2E alertas.

### 7.2 URLs producción

| Servicio | URL |
|----------|-----|
| Panel | http://32.192.129.186:3000 |
| API | http://34.231.132.86:8000 |
| SOC alertas | http://32.192.129.186:3000/dashboard/soc/alerts |
| Cisco | http://32.192.129.186:3000/dashboard/cisco |

### 7.3 Credenciales (dos mundos)

| Uso | Dónde |
|-----|-------|
| Panel FortiLink | `dashboard_users` en RDS |
| API FortiGate | Usuario REST Dream (`FORTIGATE_API_KEY`) |

El JWT del dashboard no es el token del Forti.

### 7.4 Prueba demo alertas

En EC2 backend: `python3 scripts/seed_test_security_alert.py` (alerta `[PRUEBA E2E]`). Ver `docs/SECURITY_ALERTS_E2E_AWS.md`.

> **CAPTURA C-17** — *Insertar aquí (§7.4 Prueba demo alertas)*  
> **Tipo:** Terminal: salida de `python3 scripts/run_security_alerts_e2e.py` (desde PC con variables de entorno) mostrando pasos OK y mensaje final **PASS**. Complementa **C-08** y **C-09**.  
> **Archivo:** `docs/evidencias/eval3/17-e2e-alertas-pass.png`

---

## 8. Bitácora resumida de hitos

| Fecha | Hito |
|-------|------|
| 2026-05-17 | Creación bitácora del proyecto |
| 2026-05-22 | Cierre lab v2 VMs; `LAB_V2.md` |
| 2026-06-02 | Auth JWT, RBAC, `dashboard_users` |
| 2026-06-03 | AWS v3 recreada; release v3; Ansible/pyATS |
| 2026-06-04 | Panel Data Center y Cisco; recuperación GUI Forti |
| 2026-06-06 | SOC bloqueos MAC/IP FortiOS 6.2; compilación consolidada |
| 2026-06-11 | Cisco AWS vía jump Forti SSH; `lanClients` + dedup `directLanClients` |
| 2026-06-11 | Sprint 7 §9: `security_alerts`, API, UI, popup emergencia |
| 2026-06-11 | Timer systemd alertas; guías E2E y Eval 3 |
| 2026-06-11 | Sirena sincronizada con popup; Silenciar solo audio; deploy AWS validado |

### 8.1 Detalle sesión SOC MAC/IP (2026-06-06)

Fix bloqueo MAC HTTP 500 (FortiOS 6.2 `start-mac`/`end-mac`); API `GET /blocks/macs`; comentarios en listas IP/MAC; deploy AWS validado.

### 8.2 Detalle Sprint 7 alertas (2026-06-11)

Tabla `security_alerts`; evaluador V2 (pico tráfico en `traffic_sessions`) y V5 (regresión compliance); API `/api/soc/alerts/*`; UI `/dashboard/soc/alerts`; `SecurityAlertWatchdog` con sirena (`emergency-sound.ts`); timer `fortilink-security-alerts.timer`; commits `b27e709`, `7fec056`, `acce792`.

---

## 9. Pendientes y trabajo futuro

| Prioridad | Tarea |
|-----------|-------|
| Media | Reglas alertas V1, V3, V4, V6 |
| Media | Confirmar syslog para V1/V3 |
| Media | Prueba física portal cautivo en las 5 LANs |
| Baja | Capturas Eval 3 + exportar PDF (`docs/EVAL3_INFORME_EXPORT.md`) |
| Baja | Tono de alarma personalizado (evolutivo) |
| Baja | Tag remoto `v3.0.0` (aprobación equipo) |

**Cerrados desde informe v1:** alertas §9 MVP; panel Cisco online desde AWS; timer systemd E2E.

### 9.1 Evolución arquitectónica prevista

| Mejora | Impacto |
|--------|---------|
| Reglas §9 adicionales | Más fuentes syslog y RADIUS |
| CI/CD | Pipeline Git → deploy automático EC2 |
| Resumen SOC tipo dashboard ejecutivo | Capa UI sobre APIs existentes |

---

## 10. Conclusiones

FortiLink Dash cumple su objetivo de centralizar en una plataforma web la operación, la analítica y la seguridad de un laboratorio FortiGate, sustituyendo el acceso disperso a la consola del firewall por una vista unificada con control de acceso por roles.

La arquitectura desacoplada demostró ser portable: la migración AWS v3 se resolvió re-apuntando IPs y restaurando datos, sin reescribir la lógica del producto. Con **Sprint 7**, el sistema incorpora **detección automática de violaciones (V2/V5)** y **respuesta operativa en tiempo real** (popup + sirena validados en producción), cerrando el principal pendiente del informe anterior.

La integración Cisco desde la nube (salto SSH Forti → Telnet 2960) y la deduplicación de clientes en lan5 completan la visibilidad de extremo a extremo requerida en Evaluación 3. Los evolutivos restantes (reglas adicionales, PDF con capturas, personalización de alarma) no bloquean la evaluación del núcleo funcional desplegado.

La disciplina de documentación continua —bitácora, manuales, runbook y este informe— asegura trazabilidad para evaluadores y continuidad del equipo.

---

## 11. Referencias documentales

| Documento | Contenido |
|-----------|-----------|
| `docs/documentacion-tecnica/01-descripcion-y-gestion.md` | Parte I |
| `docs/documentacion-tecnica/02-entorno-servicios-e-infraestructura.md` | Parte II |
| `docs/documentacion-tecnica/03-arquitectura-e-integracion.md` | Parte III |
| `docs/COMPILACION_PROYECTO_FORTILINK_DASH.md` | Inventario código |
| `docs/INFORME_MIGRACION_AWS.md` | Detalle migración |
| `docs/NETWORK_SECURITY_ALERTS.md` | Diseño alertas §9 |
| `docs/SECURITY_ALERTS_E2E_AWS.md` | Prueba E2E alertas |
| `docs/CISCO_AWS_FORTI_JUMP.md` | Salto Forti → Cisco |
| `docs/EVAL3_INFORME_EXPORT.md` | Exportar PDF + capturas |
| `MANUAL_USUARIO_FORTILINK_DASH.md` v1.4 | Manual operador |
| `MANUAL_PROGRAMADOR_BD_FORTILINK_DASH.md` v1.3 | BD y APIs |
| `AWS_V3_OPERACION.md` | Runbook operación |
| `BITACORA.md` / `PENDIENTES.md` | Trazabilidad viva |

---

## 12. Anexo — Guía de capturas para el informe PDF/Word

Use esta sección como **índice maestro**. En el documento Word/PDF, inserte cada imagen **inmediatamente después** del bloque `CAPTURA C-XX` indicado en la sección correspondiente (o en este anexo si prefiere agrupar evidencias al final).

**Carpeta de trabajo:** `docs/evidencias/eval3/`  
**Formato:** PNG o JPG, ancho mínimo 1280 px, leyenda bajo la figura: «Figura N — descripción breve».

### 12.1 Capturas obligatorias (mínimo entrega Eval 3)

| ID | Sección del informe | Qué capturar | URL / comando | Archivo |
|----|---------------------|--------------|---------------|---------|
| **C-01** | §2.3 | Login panel | `http://32.192.129.186:3000/login` | `01-login.png` |
| **C-02** | §2.3 | FortiGate + Detalle clientes LAN (dedup lan5) | `/dashboard` | `02-fortigate-clientes-lan.png` |
| **C-03** | §2.3 | Topología Data Center | `/dashboard/datacenter` | `03-datacenter.png` |
| **C-04** | §2.3 | Cisco + `lanClients` en puerto Fa | `/dashboard/cisco` | `04-cisco-lanclients.png` |
| **C-05** | §2.3 | Analytics con gráficos | `/dashboard/analytics` | `05-analytics.png` |
| **C-06** | §2.3 | SOC compliance | `/dashboard/soc/compliance` | `06-soc-compliance.png` |
| **C-08** | §2.3 / §8.2 | Listado alertas §9 | `/dashboard/soc/alerts` | `08-soc-alerts.png` |
| **C-09** | §2.3 / §4.3 | Popup emergencia (modal rojo) | Tras `seed_test_security_alert.py` | `09-popup-emergencia.png` |
| **C-12** | §4.3 / §5.4 | Terminal salto Cisco OK | `test_cisco_forti_jump.py` o `probe_cisco_enriched.py` | `12-cisco-jump-terminal.png` |
| **C-17** | §7.4 | E2E alertas PASS | `run_security_alerts_e2e.py` | `17-e2e-alertas-pass.png` |

### 12.2 Capturas recomendadas (refuerzan el informe)

| ID | Sección | Qué capturar | Archivo |
|----|---------|--------------|---------|
| **C-07** | §2.3 | SOC bloqueos IP/MAC | `07-soc-blocks.png` |
| **C-11** | §3.6 | Timer systemd alertas activo | `11-systemd-timer-alertas.png` |
| **C-16** | §6.5 | Smoke test AWS PASS | `16-aws-smoke-pass.png` |

### 12.3 Capturas opcionales

| ID | Sección | Qué capturar | Archivo |
|----|---------|--------------|---------|
| **C-00** | Portada | Imagen de portada compuesta | `00-portada.png` |
| **C-10** | §3.4 | Consola AWS EC2 + RDS | `10-aws-ec2-rds.png` |
| **C-13** | §4.3 | Portal cautivo o `/conexion-exitosa` | `13-cautivo-o-exito.png` |
| **C-14** | §5.4 | Ansible `ios_facts.yml` (campus) | `14-ansible-ios-facts.png` |
| **C-15** | §6.4 | Forti GUI RADIUS/syslog | `15-forti-radius-syslog.png` |

### 12.4 Orden sugerido al armar el Word/PDF

1. Portada (texto; imagen C-00 opcional).  
2. §1 Resumen → sin captura (o miniatura C-03 Data Center).  
3. §2.3 Funcionalidades → **C-01 a C-09** en el orden listado en los bloques del informe.  
4. §3.6 → **C-11**.  
5. §4.3 → **C-12**, **C-13** (opcional).  
6. §5.4 → **C-14** (opcional si ya está C-12).  
7. §6.4–6.5 → **C-15** (opcional), **C-16**.  
8. §7.4 → **C-17**.  
9. §12 (este anexo) → tabla resumen o repetir miniaturas si el evaluador pide anexo de evidencias.

### 12.5 Inserción en Microsoft Word

1. Abrir `INFORME_FINAL_FORTILINK_DASH_v2.docx` del escritorio.  
2. Buscar el texto `CAPTURA C-01` (Ctrl+F) e insertar la imagen **debajo** de ese párrafo.  
3. Repetir para C-02 … C-17.  
4. Añadir pie de figura: *Figura 1 — Login FortiLink Dash (AWS v3)*, etc.  
5. Opcional: eliminar los párrafos guía `CAPTURA C-XX` del documento final entregado, dejando solo figura + leyenda.

---

*Informe final v2 — DreamTeam — FortiLink Dash — junio 2026*
