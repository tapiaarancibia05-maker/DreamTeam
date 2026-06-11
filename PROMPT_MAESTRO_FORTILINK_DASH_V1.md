# PROMPT MAESTRO — FORTILINK DASH v1
# Proyecto: FortiLink Dash (Backend FastAPI + Frontend Next.js)
# Carrera: Ingeniería en Conectividad y Redes — Duoc UC
# Última actualización: 2026-06-11 (Sprint 7 alertas §9 + popup emergencia 24/7)

═══════════════════════════════════════════════════════════════
## INSTRUCCIONES PARA EL LLM
═══════════════════════════════════════════════════════════════

Lee este documento completo antes de proponer cambios.
Este archivo representa el estado OPERATIVO actual del proyecto.

Reglas obligatorias:
- Responder siempre en español claro y técnico.
- No exponer ni volver a escribir credenciales reales en texto plano.
- No commitear `.env.local`, llaves SSH ni secretos.
- Antes de tocar despliegues productivos, validar salud backend y conectividad Forti.
- Priorizar cambios pequeños, verificables y con rollback.
- **Desde 2026-06-03:** desplegar y validar siempre en **AWS v3** (no lab VMs ni runtime local como destino). Ver flujo en `AWS_V3_OPERACION.md`.
- **Pendientes:** si el usuario pregunta qué falta por hacer (global o por área), leer `PENDIENTES.md` y responder por sección (§1–§7).

═══════════════════════════════════════════════════════════════
## DESCRIPCIÓN DEL PROYECTO
═══════════════════════════════════════════════════════════════

FortiLink Dash es un dashboard de monitoreo/gestión FortiGate con arquitectura separada:
- `FortiLink-Dash-Backend/`: API FastAPI (Python) que integra contra FortiGate API v2.
- `FortiLink-Dash-Frontend/`: UI Next.js (TypeScript) que consume el backend.

Flujo funcional:
`Navegador -> Frontend -> Backend -> FortiGate API`

═══════════════════════════════════════════════════════════════
## HISTÓRICO CONSOLIDADO (DESDE EL INICIO)
═══════════════════════════════════════════════════════════════

Evolución real del proyecto:
1. Inicio con revisión completa del monorepo y ejecución local.
2. Pruebas iniciales de conectividad Forti con múltiples hosts/puertos.
3. Ajustes iterativos de `.env.local` en backend/frontend para host, token, CORS y URL API.
4. Migración de ejecución local a despliegue separado en servidores Linux:
   - Backend en servidor dedicado.
   - Frontend en servidor dedicado.
5. Automatización operativa con `systemd` para arranque automático de servicios.
6. Estandarización de despliegue/rollback en `PRODUCTION_RELEASE_PLAYBOOK.md`.
7. Preparación de versionado centralizado (monorepo y flujo GitHub).
8. Incorporación de instancia AWS para recepción de logs syslog (incluyendo enfoque TLS).
9. Incidente principal: dashboard "sin conexión" en AWS.
10. Diagnóstico profundo de red:
    - Se verificó backend, token, API y rutas.
    - Se confirmó reachability por `443` y falla por `8443`.
11. Ajustes directos en FortiGate:
    - `trusthost` para IP pública backend AWS.
    - `local-in-policy` permitiendo origen AWS.
12. Validación de perímetro doméstico:
    - No CGNAT (WAN = IP pública externa).
    - NAT correcto en apariencia, pero tráfico `8443` desde AWS no llega al Forti.
13. Mitigación aplicada y estable:
    - Backend operando contra Forti por `fortidream.fortiddns.com:443`.
    - API `health/status` validada en producción de pruebas.
14. Revisión de red AWS VPC y corrección de acceso a RDS:
    - Se identificó timeout backend->RDS en `3306`.
    - Se agregó ingress en SG RDS para SG backend.
    - Se agregó egress en SG backend hacia SG RDS.
    - Conectividad y autenticación MySQL validadas con `SELECT 1`.
15. Ajuste de esquema en RDS para validación de usuarios:
    - Tabla `logs_seguridad.security_events` actualizada.
    - Nuevos campos: `User` (`varchar(100)`) y `Password` (`varchar(255)`).
    - Cambio aplicado y verificado desde backend EC2.
16. Carga de dato de validación de usuario en RDS:
    - Inserción manual en `logs_seguridad.security_events` para `User=cri.tapiaa@duocuc.cl`.
    - `Password` asociado cargado según requerimiento operativo.
    - Inserción validada por consulta directa (`id=10894`).
17. **Lab v2 local** (2026-05-22 / 2026-06-02): stack en VMs `.109`–`.112`, auth JWT/RBAC en panel, syslog, RADIUS, analytics.
18. **AWS cuenta estudiante (v3 operativo):** recreación mínima VPC + EC2 + RDS (`217722172106`); mismo código que lab v2 desplegado en IPs nuevas.
19. **Portal cautivo depurado (2026-06-03):** RADIUS hacia backend AWS validado (`diagnose test authserver` OK); corrección `auth-http-basic=disable`; fix interfaz `lan` (hard-switch).
20. **Release propuesto v3.0:** lab v2 + scripts `deploy/aws-backup/*` + depuración cautivo; pendiente commit/tag en GitHub.
21. **Módulo SOC backend (2026-06-01/03):** baseline FortiGate v3 en `app/soc/`, API `/api/soc/*`, compliance 100% (L1 syslog → `32.192.27.94`), bloqueos IP/URL.
22. **Frontend SOC (2026-06-03):** `/dashboard/soc/compliance`, `/dashboard/soc/blocks`; permisos `soc:view` / `soc:action`; menú lateral SOC.
23. **Git `lab-v2`:** commits SOC + frontend pusheados (`5e315fb`, `d6ef054`, `2f4cb0d`, etc.).
24. **Fix sesión frontend AWS:** llamadas directas a `NEXT_PUBLIC_API_URL` (rewrites Next colgaban); `deploy-frontend-aws.ps1` con build local + `.next`.
25. **Switch Cisco en lan5 (2026-06-01):** Catalyst 2960 Series cableado al puerto físico **lan5** del FortiGate (`192.168.50.99/24`); MAC gestión `00:22:91:d8:83:89`, IP `192.168.50.10` (SW-LAN5).
26. **RDS AWS v3 (2026-06-03):** instancia `bd-seguridad-proyecto` (MySQL 8.4.5, `logs_seguridad`) puede quedar **stopped**; no borrada. Arranque: `aws rds start-db-instance` + EC2 `fortilink-*`. Endpoint: `bd-seguridad-proyecto.cw1ou600cpu7.us-east-1.rds.amazonaws.com`. Ver `AWS_V3_OPERACION.md`.
27. **SOC bloqueos MAC/IP (2026-06-06):** fix FortiOS 6.2 (`start-mac`/`end-mac`); API `GET /api/soc/blocks/macs`; listas IP/MAC separadas; comentarios en tablas; baseline **FP4-LAN** política 98; §9 alertas borrador `docs/NETWORK_SECURITY_ALERTS.md`. Manual usuario v1.2.
28. **Cisco desde AWS v3 (2026-06-11):** salto `EC2 → SSH Forti :22 → execute telnet → Cisco 192.168.50.10:23` (`CISCO_TRANSPORT=forti_ssh`); requiere port-forward **22** en CPE MitraStar hacia Forti. API `/api/cisco/interfaces` + panel `/dashboard/cisco` con `lanClients` (puertos físicos up con MAC).
29. **Detalle clientes LAN Forti (2026-06-11):** campo `directLanClients` en `GET /api/fortigate/interfaces`; UI en `/dashboard`. Regla anti-duplicación: si Cisco responde, **lan5** muestra solo el switch downstream; PCs en puertos Fa del 2960 **solo** en panel Cisco.
30. **Sprint 7 — Alertas §9 (2026-06-11):** tabla RDS `security_alerts`; evaluador **V2** (pico tráfico) y **V5** (compliance); API `/api/soc/alerts/*`; UI `/dashboard/soc/alerts`; `SecurityAlertWatchdog` en layout dashboard — popup emergencia + sirena + notificación navegador; botones **Silenciar** / **Atender y bloquear**.
31. **Sirena popup validada AWS (2026-06-11):** `emergency-sound.ts` — bucle WAV muteado al cargar dashboard (`initEmergencySirenChannel`); unmute al alertar; **Silenciar** solo corta audio (popup activo); `seed_test_security_alert.py` para demos. Evolutivo: tono personalizado.

═══════════════════════════════════════════════════════════════
## LAB FÍSICO — CISCO CATALYST 2960 (LAN5)
═══════════════════════════════════════════════════════════════

| Campo | Valor |
|-------|--------|
| Modelo | **Cisco Catalyst 2960 Series** |
| Conexión Forti | Puerto físico **`lan5`** (1 Gbps cuando enlace activo) |
| Subred Forti lan5 | `192.168.50.99/24` |
| Política salida | `LAN5-TO-ISP` (portal cautivo, grupo `FL_RADIUS_CP`) |
| IP gestión switch | `192.168.50.10` (usuario `fortilink`, Telnet/SSH según baseline) |
| Detección en dash Forti | `/dashboard` → **Detalle clientes LAN** → solo **Switch Cisco Catalyst (SW-LAN5)** en `lan5` cuando Cisco API responde |
| Detección en dash Cisco | `/dashboard/cisco` → tabla puertos + **Detalle clientes LAN** (PCs en Fa*, uplink Gi0/1 al Forti) |
| Acceso backend AWS → switch | Salto SSH Forti (`app/cisco_forti_jump.py`); ver `docs/CISCO_AWS_FORTI_JUMP.md` |

Limitaciones para Evaluación 3 (Redes virtualizadas):
- IOS 12.2 en 2960: **Ansible por SSH** viable desde PC en LAN; **NETCONF/RESTCONF** no nativos en este hardware.
- Backend AWS no enruta directo a `192.168.50.0/24`; depende de Forti como jump host y CPE con forward **22** y **8443**.
- `automation/ansible/` con inventario `cisco_lan5` para playbooks desde campus; panel web ya consulta switch en producción.

Evidencia fotográfica (respaldo local, no en Git): `_respaldos/20260601_rest_session/cisco_catalyst_2960_lan5.png`

═══════════════════════════════════════════════════════════════
## ESTRUCTURA DEL WORKSPACE
═══════════════════════════════════════════════════════════════

Ruta base:
`c:\Users\tapia\Documentos\Duoc Uc\4 año\7 Semestre\SDN\FortiLink Dash`

Archivos clave:
- `README.md` (arquitectura general y despliegue)
- `PRODUCTION_RELEASE_PLAYBOOK.md` (flujo de release y rollback)
- `BITACORA.md` (historial técnico y registro de sesiones)
- `PENDIENTES.md` (recordatorio de tareas abiertas por sección; consultar al preguntar por pendientes)
- `LAB_V2.md` (lab local VMs; referencia v2)
- `deploy/aws-backup/PROMPT_RECREACION_MINIMO.md` (recrear AWS mínimo)
- `deploy/aws-backup/CAPTIVE_RADIUS_MAP.md` (mapeo portal cautivo + RADIUS AWS)
- `deploy/aws-backup/FORTIGATE_TRUSTHOST_AWS.md` (trusthost API desde backend nuevo)
- `AWS_V3_OPERACION.md` (runbook operación solo AWS; VMs lab apagadas)
- `MANUAL_USUARIO_FORTILINK_DASH.md` (manual operador del panel web)
- `_respaldos/20260601_rest_session/` (respaldo local 2026-06-01; ver `MANIFEST.md`; carpeta en `.gitignore`)
- `FortiLink-Dash-Backend/docs/SOC_BASELINE.md` (motor SOC + permisos API)
- `deploy/aws-backup/deploy-soc-aws.ps1` (parche SOC backend en EC2)
- `deploy/aws-backup/deploy-frontend-aws.ps1` (frontend EC2 con build local)
- `FortiLink-Dash-Backend/scripts/run_aws_smoke.py`, `run_aws_full_test.py`
- `FortiLink-Dash-Backend/.env.local` (solo local, no versionar)
- `FortiLink-Dash-Frontend/.env.local` (solo local, no versionar)
- `docker-compose.yml` (desarrollo local)

═══════════════════════════════════════════════════════════════
## ESTADO ACTUAL (RESUMEN EJECUTIVO)
═══════════════════════════════════════════════════════════════

Estado a la fecha (2026-06-03):
- **Entorno activo:** solo **AWS estudiante v3** (`AWS_V3_OPERACION.md`); VMs lab `.109`–`.112` **apagadas**.
- AWS v3: backend `34.231.132.86:8000`, frontend `32.192.129.186:3000`, syslog `32.192.27.94:514`, RDS `logs_seguridad`.
- Panel: auth JWT/RBAC; login dashboard `admin` (tabla `dashboard_users`, no token Forti **Dream**).
- **SOC:** compliance baseline **100%** (logging L1 → syslog v3); API y UI bloqueos IP/URL operativos.
- Forti API desde backend v3: `fortidream.fortiddns.com:8443` + `trusthost` `34.231.132.86/32`; health `reachable=true`.
- Portal cautivo: RADIUS `34.231.132.86:1812`; `auth-http-basic=disable`; grupo `FL_RADIUS_CP`.
- Analytics: ingest syslog v3 → RDS → `/dashboard/analytics`.
- Frontend AWS: `NEXT_PUBLIC_API_URL=http://34.231.132.86:8000`; **no usar rewrites `/api` en producción** (colgaban sesión).
- Git: rama `lab-v2` en GitHub con SOC + frontend; **tag `v3.0.0` opcional** pendiente.

Decisión operativa vigente:
- **Desarrollo/validación:** priorizar AWS estudiante v3 + lab local; no tocar EC2 `34.192.x` salvo emergencia.
- Forti API desde nube: `FORTIGATE_HOST=fortidream.fortiddns.com:8443` (verificar reachability desde cada EC2).
- Portal cautivo: grupo `FL_RADIUS_CP`, servidor `RDS_RADIUS` → IP pública backend; `auth-http-basic=disable`.
- No commitear PEM, `secrets.local.json`, dumps `snapshot/` ni `.env.local` con claves.

═══════════════════════════════════════════════════════════════
## TOPOLOGÍA Y ENTORNOS
═══════════════════════════════════════════════════════════════

Entorno de pruebas/homelab:
- FortiGate WAN pública: `186.78.98.200`
- DDNS FortiGate: `fortidream.fortiddns.com`
- Gestión FortiGate observada por GUI: `https://fortidream.fortiddns.com:8443`
- LAN FortiGate: `192.168.1.101`

Entorno AWS producción histórica (congelado — tag `backup-prod-20260521`):
- Backend: `34.192.212.126`
- Frontend: `54.243.81.170`
- Syslog: `52.4.87.6` / `13.222.143.195` (según fase)
- Cuenta/proyecto anterior; **no es el despliegue activo de estudio 2026-06.**

Entorno AWS estudiante v3 (operación actual — cuenta `217722172106`):
- VPC `10.0.0.0/16`, subnet pública `10.0.100.0/24`
- Backend EC2: `34.231.132.86` (priv `10.0.100.120`) — API `:8000`, FreeRADIUS `:1812/udp`
- Frontend EC2: `32.192.129.186` — Next.js `:3000`
- Syslog EC2: `32.192.27.94` — UDP `:514`, ingesta timer
- RDS: `bd-seguridad-proyecto.cw1ou600cpu7.us-east-1.rds.amazonaws.com` / BD `logs_seguridad`
- Scripts: `deploy/aws-backup/create-network-minimal.ps1`, `create-compute-minimal.ps1`, `deploy-aws.ps1`
- Estado JSON: `deploy/aws-backup/created/network-us-east-1.json`, `compute-us-east-1.json`
- PEM lab (no versionar): `deploy/aws-backup/created/fortilink-lab.pem`

Infra lab v2 local (laboratorio interno — referencia v2):
- Backend: `192.168.1.110`
- Frontend: `192.168.1.109`
- Syslog: `192.168.1.111`
- MariaDB (RDS lab): `192.168.1.112`
- FortiGate lab: `192.168.1.101`

Lab v2 — autenticación panel (2026-06-02, desplegado):
- Tabla `dashboard_users` en `logs_seguridad` (MariaDB `.112`).
- JWT 12 h; seed admin vía `scripts/seed_dashboard_admin.py`.
- Permisos granulares: `permissions_json` + roles `administrador|supervisor|usuario`.
- Endpoints: `/api/auth/login`, `/api/auth/me`, `/api/dashboard-users` (CRUD admin).
- Frontend: `/login`, middleware, `AuthProvider`, RBAC en menú y rutas.
- UI usuarios dashboard: clic en nombre → atribuciones marcadas; editar con lápiz.
- WAN protegida: no permitir bajar interfaz que coincide con `FORTIGATE_HOST`.
- **SOC UI (AWS v3):** `/dashboard/soc/compliance`, `/dashboard/soc/blocks`; nav **SOC** + **FortiGate** (antes “Dashboard”).
- Permisos panel: `soc:view`, `soc:action` (admin/supervisor); API SOC acepta legacy `dashboard:view`/`dashboard:action`.
- Cliente API: `src/lib/auth/api-base.ts` → `resolveApiUrl()` + timeout 25 s (`apiFetch`).

Relación lab v2 ↔ AWS v3:
- **Misma aplicación** (backend/frontend/scripts Forti); cambia solo infra (IPs, RDS vs MariaDB `.112`).
- v3.0 en Git = cierre formal de lab v2 + despliegue AWS mínimo documentado + scripts cautivo/RADIUS.

═══════════════════════════════════════════════════════════════
## PORTAL CAUTIVO + RADIUS (AWS v3, 2026-06-03)
═══════════════════════════════════════════════════════════════

FortiGate (Forti_Dream v6.2.3):
- Servidor RADIUS CMDB: `RDS_RADIUS` → `34.231.132.86:1812`
- `source-ip` / `nas-ip`: `192.168.1.101` (Forti en LAN del router; salida RADIUS NAT a ISP)
- Grupo cautivo: `FL_RADIUS_CP` (member `RDS_RADIUS`, match `group-name=*`)
- Políticas salida cautivas: IDs `4`–`8` (`auth-path=enable`, grupo `FL_RADIUS_CP`)
- Interfaz problemática histórica: **`lan`** (hard-switch `192.168.10.99/24`) — tenía HTTP/HTTPS en `allowaccess` → popup navegador; corregido a `ping ssh` only

Backend AWS FreeRADIUS:
- Servicio en EC2 backend; SQL → RDS (`users`, vista/tabla `radcheck`)
- Clientes: `186.78.0.0/16`, `192.168.0.0/16`, WAN Forti (ver `deploy/local/patch-freeradius-aws-clients.sh`)
- Post-auth: `Fortinet-Group-Name := "*"`; `Session-Timeout`/`Idle-Timeout` en `radreply`

`user/setting` crítico:
- `auth-http-basic=disable` (obligatorio para página cautiva Forti, no popup HTTP)
- `redirect-url`: `http://www.google.com` o `http://34.231.132.86:8000/conexion-exitosa`

Validación CLI:
```
diagnose test authserver radius RDS_RADIUS pap cri.tapiaa@duocuc Duoc.2026
```
Esperado: `succeeded`, `Group membership(s) - *`

Scripts operativos (backend repo):
- `scripts/map_captive_radius_full.py` — mapeo + hallazgos
- `scripts/depurate_captive_portal_radius.py` — depuración estándar
- `scripts/fix_lan_captive_hard_switch_lab.py` — solo interfaz `lan`
- Doc: `deploy/aws-backup/CAPTIVE_RADIUS_MAP.md`

Usuarios de prueba red: `cri.tapiaa@duocuc`, `gi.borzone@duocuc` / `Duoc.2026`  
Dashboard: `dashboard_users` (tabla distinta); seed admin lab documentado en scripts.

═══════════════════════════════════════════════════════════════
## PENDIENTES LAB V2 (ver PENDIENTES.md §1–§4)
═══════════════════════════════════════════════════════════════

Prioridad inmediata (registrado 2026-06-02):
1. Activo / inactivo por usuario (dashboard + usuarios de red).
2. Ordenar pantalla de inicio post-login.
3. Reglas de navegación (matriz ruta ↔ permiso, URL directa bloqueada).
4. Bloqueo de equipos en red por mal uso (FortiGate + BD + UI).

Detalle y estado por sección: **`PENDIENTES.md`**.

═══════════════════════════════════════════════════════════════
## CONFIGURACIÓN EFECTIVA DEL BACKEND (PROBADA)
═══════════════════════════════════════════════════════════════

Parámetros efectivos en backend AWS v3 (EC2 `34.231.132.86`):
- `FORTIGATE_HOST=fortidream.fortiddns.com:8443`
- `FORTIGATE_TOKEN_IN_QUERY=true` (según despliegue)
- `FORTIGATE_VERIFY_SSL=false`
- `FORTIGATE_API_USER=Dream`
- `FORTIGATE_PROTECTED_INTERFACES=wan1`
- `SOC_SYSLOG_HOST=32.192.27.94`, `SOC_BASELINE_ENABLE_WEB_FILTER=false`
- `FORTILINK_RADIUS_NAME=RDS_RADIUS`, `FORTILINK_RADIUS_GROUP=FL_RADIUS_CP`
- `CORS_ALLOWED_ORIGINS` incluye `http://32.192.129.186:3000`
- `DB_*` → RDS `logs_seguridad`

Frontend AWS v3 (EC2 `32.192.129.186`):
- Build con `NEXT_PUBLIC_API_URL=http://34.231.132.86:8000` embebido en bundle.
- Despliegue: `deploy/aws-backup/deploy-frontend-aws.ps1` (build local + `setup-frontend-aws-prebuilt.sh`).
- Swap 2G en EC2 si `npm ci` OOM.

Parámetros históricos producción antigua (`34.192.212.126`):
- `FORTIGATE_HOST=fortidream.fortiddns.com:443`
- `FORTIGATE_VDOM=root`
- `FORTIGATE_VERIFY_SSL=false`
- `FORTIGATE_TOKEN_IN_QUERY=false`
- `FORTIGATE_MIN_TLS=1.2`
- `FORTIGATE_TLS_PIN_SHA256` configurado

Servicio backend:
- Unit: `fortilink-backend.service`
- Puerto local: `8000` con HTTPS (uvicorn con cert/key)
- Verificación exitosa:
  - `GET /api/fortigate/health` -> `reachable=true`, `httpStatus=200`
  - `GET /api/fortigate/status` -> responde datos del equipo Forti

═══════════════════════════════════════════════════════════════
## CONFIGURACIÓN FORTIGATE APLICADA
═══════════════════════════════════════════════════════════════

Ajustes realizados para acceso API desde AWS backend:
- API user `Dream` con `trusthost` para `34.192.212.126/32` (producción histórica).
- **AWS v3:** agregar `34.231.132.86/32` en `trusthost` del usuario API (ver `FORTIGATE_TRUSTHOST_AWS.md`).
- Objetos address / `local-in-policy` en `wan1` según IP backend activa.

Resultado:
- No hay bloqueo por trusthost para la IP AWS.
- Persisten diferencias de reachability por puerto externo (`443 OK`, `8443 timeout`).

═══════════════════════════════════════════════════════════════
## DIAGNÓSTICO DE RED (HECHOS CONFIRMADOS)
═══════════════════════════════════════════════════════════════

Pruebas confirmadas:
- Desde EC2 AWS -> `fortidream.fortiddns.com:443` = OK
- Desde EC2 AWS -> `fortidream.fortiddns.com:8443` = timeout
- En Forti sniffer con filtro `host 34.192.212.126 and port 8443` = `0 packets`

Conclusión técnica:
- El tráfico a `8443` no alcanza Forti desde AWS.
- El problema no es la app, token ni backend; es trayecto/perímetro para ese puerto.

═══════════════════════════════════════════════════════════════
## ROUTER DOMÉSTICO (SITUACIÓN ACTUAL)
═══════════════════════════════════════════════════════════════

Se validó:
- WAN del router = `186.78.98.200`
- `whatismyip` = `186.78.98.200`
- No hay CGNAT.

NAT/Port Forward observados:
- Regla `443 externo -> 8443 interno (192.168.1.101)` funcional.
- Regla `8443 externo -> 8443 interno` configurada, pero sin llegada desde AWS.

Hipótesis residual:
- Filtrado/interferencia de puerto externo `8443` en ruta o política del CPE/ISP.

═══════════════════════════════════════════════════════════════
## SYSLOG (ESTADO)
═══════════════════════════════════════════════════════════════

Objetivo:
- Recibir logs Forti en instancia AWS dedicada (`13.222.143.195`) con cifrado.

Estado:
- Se trabajó configuración `rsyslog` (UDP/TCP/TLS) con iteraciones y corrección de sintaxis.
- Queda sujeto a validación end-to-end final con envío real desde Forti.

═══════════════════════════════════════════════════════════════
## SERVICIOS Y OPERACIÓN
═══════════════════════════════════════════════════════════════

Servicios systemd esperados:
- Backend: `fortilink-backend.service`
- Frontend: `fortilink-frontend.service`

Comandos de control recomendados:
- `sudo systemctl status fortilink-backend --no-pager`
- `sudo systemctl status fortilink-frontend --no-pager`
- `sudo journalctl -u fortilink-backend -n 200 --no-pager`
- `sudo journalctl -u fortilink-frontend -n 200 --no-pager`

Health checks mínimos:
- Backend: `https://127.0.0.1:8000/api/fortigate/health`
- Frontend local: `http://127.0.0.1:9002`

═══════════════════════════════════════════════════════════════
## MÓDULO SOC (BASELINE + BLOQUEOS, 2026-06)
═══════════════════════════════════════════════════════════════

Backend (`FortiLink-Dash-Backend/app/soc/`):
- `fortigate_baseline_core.py` — políticas baseline v3 (FortiLink parches: Dream, syslog AWS, sin web filter 300).
- `client.py` — `FortiLinkBaselineClient` (VDOM + token en query).
- `routers/soc.py` — REST bajo `/api/soc`.

API (JWT):
| Método | Ruta | Permiso |
|--------|------|---------|
| GET | `/api/soc/baseline/compliance` | `soc:view` (o `dashboard:view` legacy) |
| GET/POST/DELETE | `/api/soc/blocks/ips` | view / `soc:action` |
| GET/POST/DELETE | `/api/soc/blocks/urls` | view / action |
| POST | `/api/soc/blocks/ports` | action |

CLI (en EC2 backend):
```bash
python scripts/fortigate_baseline.py --status
python scripts/fortigate_baseline.py --apply-policy L1
```

Compliance AWS v3 (validado): **overall 100%**, logging **100%** (L1 syslogd2 → `32.192.27.94:514`).

Frontend:
- `/dashboard/soc/compliance` — barras por categoría + normativas.
- `/dashboard/soc/blocks` — tabs IP/URL/MAC/Auditoría; comentarios en IP/MAC; bloqueo/desbloqueo si `soc:action`.

Pruebas desde PC:
```powershell
$env:FORTILINK_API_BASE="http://34.231.132.86:8000"
$env:SOC_SMOKE_USER="admin"; $env:SOC_SMOKE_PASSWORD="<dashboard_password>"
python FortiLink-Dash-Backend/scripts/run_aws_smoke.py --try-block
python FortiLink-Dash-Backend/scripts/run_aws_full_test.py
```

═══════════════════════════════════════════════════════════════
## MÓDULO ANALYTICS (TRÁFICO FORTIGATE → RDS)
═══════════════════════════════════════════════════════════════

Arquitectura (AWS v3):
`FortiGate syslog (UDP :514) -> EC2 syslog 32.192.27.94 -> fortigate.log -> ingest (timer) -> RDS traffic_sessions -> API /api/analytics/* -> /dashboard/analytics`

Arquitectura histórica producción antigua:
`FortiGate syslog -> EC2 52.4.87.6 -> ...` (misma lógica, IP distinta)

Tablas RDS (`logs_seguridad`):
- `traffic_sessions` — sesiones parseadas (dominio en `domain` desde `dstname` del log).
- `services_catalog`, `domains_catalog`, `ingest_cursor`.
- **No usar** `security_events` para analytics nuevos.

Parser: `FortiLink-Dash-Backend/app/fortigate_syslog_parser.py`
- Tráfico: `parse_traffic_line` — dominio = `dstname` > `dsthostname` > `hostname` > `url`.
- Auth portal: `parse_user_auth_line` → `service=AUTH` (solo treemap / conteos, no ranking de sitios).

Endpoints analytics (`app/routers/analytics.py`):
| Ruta | Uso UI |
|------|--------|
| `GET /api/analytics/summary` | KPIs |
| `GET /api/analytics/services` | Dona servicios |
| `GET /api/analytics/domains` | Barras destinos globales |
| `GET /api/analytics/bandwidth` | Línea banda ancha |
| `GET /api/analytics/users-sites` | Treemap usuarios |
| `GET /api/analytics/sites-ranking` | **Tarjetas sitios por usuario** (`per_user`, sin DNS/IP) |
| `POST /api/analytics/ingest/run` | Solo si `SYSLOG_FORTIGATE_PATH` en backend |

Backfill dominios (una vez o tras migrar parser):
```bash
cd FortiLink-Dash-Backend && .venv/bin/activate
python scripts/backfill_domain_from_raw.py
```

Normalización usuario en SQL: `@duocuc.cl` → `@duocuc` para unificar RADIUS vs FortiGate.

Documentación detallada: `MANUAL_PROGRAMADOR_BD_FORTILINK_DASH.md` (v1.3), `MANUAL_USUARIO_FORTILINK_DASH.md` (v1.4), `docs/COMPILACION_PROYECTO_FORTILINK_DASH.md`, `docs/documentacion-tecnica/`, `docs/CISCO_AWS_FORTI_JUMP.md`, `docs/NETWORK_SECURITY_ALERTS.md`.

Infra producción analytics:
- Syslog: `52.4.87.6`, log `/var/log/fortigate/fortigate.log`, `fortilink-ingest.timer`.
- Backend API: `34.192.212.126:8000`.
- Frontend: `54.243.81.170` (proxy `/api/analytics` vía `next.config.ts`).

═══════════════════════════════════════════════════════════════
## REGLAS DE SEGURIDAD Y GOBIERNO
═══════════════════════════════════════════════════════════════

Obligatorio:
- Rotar tokens/credenciales después de sesiones de troubleshooting.
- No guardar secretos en repo ni en prompts compartibles.
- Mantener `trusthost` del API user restringido a IP(s) backend autorizadas.
- Preferir ruta privada/VPN backend<->Forti en producción final.
- Para acciones críticas (reboot/shutdown), validar autorización adicional.

═══════════════════════════════════════════════════════════════
## RUNBOOK RÁPIDO (NUEVA SESIÓN)
═══════════════════════════════════════════════════════════════

1. Verificar backend activo:
   - `systemctl is-active fortilink-backend`
2. Verificar salud API Forti:
   - `curl -sk https://127.0.0.1:8000/api/fortigate/health`
3. Si `reachable=false`, probar puertos desde backend:
   - `443` y `8443` a `fortidream.fortiddns.com`
4. Si falla solo `8443`, mantener operación en `443`.
5. Validar frontend y dashboard.
6. Revisar logs `journalctl` para errores recurrentes.

═══════════════════════════════════════════════════════════════
## PENDIENTES PRIORIZADOS
═══════════════════════════════════════════════════════════════

P0:
- Mantener estabilidad operativa del dashboard sobre `443` (completado).
- Portal cautivo Forti + validación contra RDS (`User`/`Password`) (completado y validado).

P1:
- Probar publicación alternativa `9443 -> 8443` en router y validar desde AWS.
- Confirmar si el bloqueo es específico de `8443` externo.
- Validar experiencia final de usuario en portal cautivo (flujo completo login -> pantalla de éxito -> navegación).
- Ajustar timeout del portal cautivo si 1 minuto resulta demasiado agresivo para operación diaria.

P2:
- Cerrar validación TLS syslog end-to-end hacia instancia AWS de logs.

P3:
- Endurecimiento de seguridad:
  - Rotación de token API Forti
  - Revisión de CORS en backend para dominios definitivos
  - Eventual activación de `FORTIGATE_VERIFY_SSL=true` con cadena/certificados válidos

═══════════════════════════════════════════════════════════════
## NOTAS PARA CUALQUIER FUTURO AGENTE
═══════════════════════════════════════════════════════════════

- No reabrir hipótesis de token inválido si `health` marca `reachable=true` y `httpStatus=200`.
- Si Forti sniffer en `8443` muestra `0 packets`, el incidente es de red/perímetro.
- Evitar cambios simultáneos en app + red; aplicar uno por vez y validar.
- Este documento debe actualizarse cada vez que cambie:
  - host/puerto Forti efectivo
  - topología
  - servicios systemd
  - estrategia de despliegue/rollback

═══════════════════════════════════════════════════════════════
## POLÍTICA DE ACTUALIZACIÓN CONTINUA (OBLIGATORIA)
═══════════════════════════════════════════════════════════════

Objetivo:
- Mantener este prompt como "fuente de verdad" del estado real del proyecto.

Regla principal:
- Cada cambio técnico relevante debe incluir actualización de este archivo en la misma sesión.
- Cada cambio técnico relevante debe reflejarse en espejo en `BITACORA.md` durante la misma sesión (sin diferir al final del día).

Qué se considera "cambio relevante":
- Cambio de IP/host/puerto.
- Cambio en `.env.local` (sin exponer secretos).
- Cambio de servicio `systemd`, proceso o comando operativo.
- Cambio de conectividad (pasa/falla) o de diagnóstico de red.
- Cambio de arquitectura o flujo de despliegue.
- Cierre/apertura de pendientes P1/P2/P3.

Checklist de actualización obligatoria (al cerrar cada sesión):
1. Actualizar sección "Estado actual".
2. Actualizar "Configuración efectiva" (sin credenciales reales).
3. Actualizar "Diagnóstico de red" con pruebas y resultado.
4. Actualizar "Pendientes priorizados" (mover completados).
5. Agregar una línea en "Bitácora de cambios".
6. Cambiar "Última actualización" en cabecera.

Protocolo en tiempo real (obligatorio):
1. Ejecutar cambio técnico.
2. Registrar inmediatamente en `BITACORA.md` (sección de sesión activa).
3. Reflejar impacto en `PROMPT_MAESTRO...` (estado/configuración/pendientes).
4. Solo entonces continuar al siguiente cambio.

Formato mínimo por cambio (en ambos documentos):
- `Cambio:` qué se hizo.
- `Evidencia:` comando/salida/resultados observables.
- `Impacto:` efecto en operación o riesgo.
- `Estado:` `aplicado`, `validado`, `pendiente` o `descartado`.

═══════════════════════════════════════════════════════════════
## BITÁCORA DE CAMBIOS DEL PROMPT
═══════════════════════════════════════════════════════════════

Formato:
- `YYYY-MM-DD HH:MM | autor | cambio | impacto`

Entradas:
- `2026-05-17 17:49 | Codex | Creación de PROMPT_MAESTRO_FORTILINK_DASH_V1 | Se consolidó estado operativo y diagnóstico de conectividad Forti`
- `2026-05-17 17:50 | Codex | Se agregó política de actualización continua + checklist + bitácora | El prompt queda formalmente como documento vivo`
- `2026-05-17 17:52 | Codex | Se creó BITACORA.md del proyecto | Queda registro operativo estructurado por sesiones`
- `2026-05-17 17:58 | Codex | Se amplió histórico consolidado desde inicio del proyecto | El prompt ahora incluye la evolución completa y no solo el estado reciente`
- `2026-05-17 17:59 | Codex | Se reescribió BITACORA.md con línea de tiempo integral | Ambos documentos ahora contienen trazabilidad desde el inicio hasta el último cambio`
- `2026-05-17 18:00 | Codex | Se estableció actualización en espejo y en tiempo real con BITACORA | Prompt y bitácora deben avanzar sincronizados cambio a cambio`
- `2026-05-17 18:53 | Codex | Se registró diagnóstico y remediación de acceso RDS en AWS | Backend ya conecta y autentica en RDS con éxito`
- `2026-05-17 19:13 | Codex | Se agregaron columnas User y Password en RDS | La tabla de logs ya soporta campos para validación de usuarios`
- `2026-05-17 19:21 | Codex | Se insertó usuario solicitado en tabla de logs | Dato operativo validado con consulta SQL`
- `2026-05-17 19:49 | Codex | Se activó portal cautivo en Forti (lan/lan2/lan3) con grupo RADIUS hacia backend AWS | La autenticación del portal ahora consulta credenciales originadas desde RDS`
- `2026-05-17 20:07 | Codex | Se endureció autenticación del portal (secret RADIUS rotado, auth HTTPS TLS1.2, keepalive) y se configuró pantalla de conexión exitosa | Mejor postura de seguridad y mejor UX post-login`
- `2026-05-17 20:19 | Codex | Se forzó reautenticación al reconectar (auth-keepalive disable, auth-src-mac disable, auth-timeout=1 hard-timeout) | El usuario debe volver a autenticarse al salir y volver a entrar a red`
- `2026-05-17 20:28 | Codex | Se generó respaldo integral local+remoto antes de iniciar cambios de frontend | Queda punto de restauración operativo del estado actual`
- `2026-05-17 20:36 | Codex | Se corrigió persistencia de autenticación entre interfaces (auto-auth-extension-device disable, fsso/wsso/rsso disable en políticas cautivas) y se incluyeron lan4/lan5 en esquema cautivo | Se evita bypass al cambiar de puerto/interfaz`
- `2026-05-17 20:54 | Codex | Se corrigió visualización de interfaz de cliente para evitar datos stale (filtro de last_seen > 90s en backend + deduplicación robusta en frontend) | El dashboard deja de fijar clientes en puertos antiguos`
- `2026-05-17 21:15 | Codex | Se corrigió consolidación DHCP multi-interfaz para un mismo cliente (selección global de lease más reciente por identidad) | El cliente conectado en lan5 ahora aparece en lan5 y no duplicado en interfaces previas`
- `2026-05-17 21:25 | Codex | Se implementó menú lateral en frontend con Configuración y submenús (Usuarios Dashboard / Usuarios de red) | Nueva navegación base para ampliar módulos administrativos`
- `2026-05-17 21:34 | Codex | Se desplegaron cambios de frontend en servidor de producción (54.243.81.170) y se reinició fortilink-frontend.service | Menú lateral nuevo activo en producción`
- `2026-05-17 21:39 | Codex | Se ajustó navegación según criterio final: Dashboard mantiene estructura original (Interfaces de Red + Configuración Activa) y subrutas de Configuración quedan en blanco | Base lista para futuras configuraciones de usuarios sin alterar el dashboard operativo`
- `2026-05-17 21:44 | Codex | Se cambió menú Configuración a formato plegable tipo combo (details/summary) en sidebar y se desplegó a producción | Navegación más limpia con submenús ocultables`
- `2026-05-17 21:47 | Codex | Se implementó colapso completo del sidebar de izquierda a derecha controlado por botón/etiqueta "Menu" y se desplegó a producción | Menú lateral ahora se expande/contrae completo según solicitud UX`
- `2026-05-17 22:20 | Codex | Se modernizó el sidebar colapsable con iconografía significativa en modo contraído (Menu, Dashboard, Configuración) y tooltips | Mejor UX visual y navegación compacta más intuitiva`
- `2026-05-17 22:25 | Codex | Se reemplazó texto de host/puerto en cabecera por estado simple Online/Offline y se desplegó a producción | Se simplifica indicador operativo según requerimiento`
- `2026-05-17 22:29 | Codex | Se cambió estado inicial del sidebar a contraído al ingresar a /dashboard (desde Acceder al Panel) y se desplegó a producción | Mejora de entrada UX conforme requerimiento`
- `2026-05-17 22:39 | Codex | Se creó tabla nueva de usuarios en RDS (logs_seguridad.users) con campos ID/Username/Password/Departamento/Cargo | Base de datos preparada para alta y gestión de usuarios separados de tabla de eventos`
- `2026-05-17 22:48 | Codex | Se insertó usuario solicitado en logs_seguridad.users (ID=1, Username=cri.tapiaa@duocuc) | Registro de usuario operativo disponible para pruebas de autenticación`
- `2026-05-17 22:56 | Codex | Se enlazó autenticación RADIUS a la nueva tabla logs_seguridad.users (vía vista radcheck) y se ajustó validación de realm para permitir @duocuc | Portal cautivo ya autentica usuarios creados en users`
- `2026-05-17 23:37 | Codex | Se implementó API backend para usuarios de red (CRUD + importación CSV) sobre logs_seguridad.users con configuración DB por variables DB_* | El frontend ya dispone de operaciones completas para altas, cambios y bajas persistidas en RDS`
- `2026-05-17 23:38 | Codex | Se construyó la pantalla Usuarios de red con estilo moderno: alta manual, búsqueda por username, edición, eliminación e importación CSV | Queda habilitado el flujo operativo de gestión de accesos desde panel web`
- `2026-05-17 23:39 | Codex | Se desplegó backend y frontend en AWS EC2 y se validaron endpoints de usuarios desde ambos servicios | Funcionalidad activa en producción con lectura real de RDS`
- `2026-05-17 23:50 | Codex | Se agregó botón Descargar formato junto a Importar CSV en Usuarios de red; la descarga genera plantilla Excel (formato_usuarios_red.xls) con columnas username/password/departamento/cargo y ejemplo | Se agiliza y estandariza la creación masiva`
- `2026-05-17 23:50 | Codex | Se enmascaró Password en la tabla de usuarios (visualización como ********) manteniendo edición funcional | Mejora de seguridad visual y privacidad de credenciales`
- `2026-05-18 00:00 | Codex | Se actualizó Descargar formato para usar la plantilla oficial entregada por el usuario (formato_usuarios_red.xlt), publicada en el frontend como archivo estático | El formato masivo queda alineado exactamente al template institucional`
- `2026-05-18 00:10 | Codex | Se depuró código en nube removiendo artefactos no esenciales y duplicados en EC2 backend/frontend (backups .bak, logs y tarballs antiguos) | Entorno productivo queda más limpio y mantenible sin afectar servicios`
- `2026-05-18 00:10 | Codex | Se verificó salud operativa post-depuración (backend/frontend activos, /api/users y /formato_usuarios_red.xlt operativos) | Se confirma continuidad de servicio tras limpieza`
- `2026-05-18 00:10 | Codex | Se creó respaldo de versión en GitHub mediante commit consolidado en main y tag backup-prod-20260518-0010 | Queda punto formal de restauración y trazabilidad de estado productivo`
- `2026-05-18 20:22 | Codex | Se ejecutó validación SQL directa de esquema de ingreso y vista de validación (`DESCRIBE users` + `SHOW CREATE VIEW radcheck`) desde backend EC2 contra RDS | Se confirma oficialmente que el login del portal usa users.Username/users.Password mapeados a RADIUS como Cleartext-Password`
- `2026-05-18 23:05 | Codex | Analytics en producción: tablas RDS, ingest syslog timer, API /api/analytics/*, página /dashboard/analytics | Dashboard con gráficos de tráfico FortiGate`
- `2026-05-19 03:37 | Codex | Remediación auditoría: EnvironmentFile backend, NGINX HTTPS frontend, syslog UDP 514, guías IPsec (fuera de alcance) y tráfico forward | Producción alineada a auditoría excepto VPN`
- `2026-05-19 | Codex | Ranking sitios por usuario: parser dstname, backfill domain, sites-ranking API, UI tarjetas; exclusión DNS en ranking | Nombres de sitio legibles en analytics`
- `2026-05-22 | Codex | Lab v2 stack local (.109-.112) | Réplica operativa del entorno AWS`
- `2026-06-02 | Cursor | Auth JWT + RBAC dashboard + permisos granulares + UI atribuciones | Lab desplegado; ver PENDIENTES.md §1–§4`
- `2026-06-03 | Cursor | AWS estudiante v3 recreado (EC2+RDS); RADIUS/cautivo depurado; fix lan hard-switch; mapa CAPTIVE_RADIUS_MAP | Nube = lab v2 desplegado; release v3.0 pendiente Git`
- `2026-06-03 | Cursor | Módulo SOC backend + API compliance/bloqueos; L1 syslog 100%; deploy-soc-aws.ps1 | Baseline operativo en Forti AWS v3`
- `2026-06-03 | Cursor | UI SOC frontend (compliance/bloqueos); permisos soc:view/action; deploy-frontend-aws.ps1 | Panel SOC en 32.192.129.186:3000`
- `2026-06-03 | Cursor | Fix "Cargando sesion" infinito: apiFetch directo a NEXT_PUBLIC_API_URL + timeout; CORS OK | Sesión y analytics operativos en AWS`
- `2026-06-01 | Cursor | Cisco Catalyst 2960 en lan5 inventariado; respaldo _respaldos/20260601_rest_session; PENDIENTES §8 | Retomar automation/ Ansible+SSH`
- `2026-06-03 | Cursor | RDS bd-seguridad-proyecto + EC2 v3 estaban stopped; start sin recrear; smoke PASS | Ver AWS_V3_OPERACION sección RDS detenido`
- `2026-06-04 | Cursor | §9 PENDIENTES alertas violación red; NETWORK_SECURITY_ALERTS.md; Cisco/Forti recovery docs | Diseño alertas; Cisco AWS pendiente CPE`
- `2026-06-06 | Cursor | SOC MAC 6.2 fix; /blocks/macs; comentarios IP/MAC; desbloqueo validado; FP4-LAN; manual v1.2; deploy AWS | BITACORA sesión 2026-06-06`
- `2026-06-11 | Cursor | Cisco AWS vía Forti SSH jump; paneles lanClients + directLanClients; dedup lan5; CPE port-forward 22; deploy AWS v3 | BITACORA sesión 2026-06-11`
- `2026-06-11 | Cursor | Sprint 7 §9 alertas MVP + SecurityAlertWatchdog popup/sirena 24/7; deploy AWS | BITACORA + NETWORK_SECURITY_ALERTS`
- `2026-06-11 | Cursor | Fix sirena sincronizada popup; Silenciar solo audio; seed_test_security_alert; validado AWS #15-#19 | BITACORA sesión sirena`

