# Compilación del proyecto FortiLink Dash

> **Versión:** 2026-06-11  
> **Stack:** FastAPI + Next.js 15 + MariaDB/RDS + FortiGate API + FreeRADIUS + syslog  
> **Entorno activo:** AWS v3 (`AWS_V3_OPERACION.md`)  
> **Compilación verificada:** backend FastAPI + rutas SOC alertas; frontend `next build` **17** páginas OK.

---

## 1. Resumen ejecutivo

**FortiLink Dash** es una plataforma web que centraliza operación de un laboratorio SDN/FortiGate:

| Capacidad | Estado |
|-----------|--------|
| Login JWT + RBAC (12 permisos, 3 roles) | Implementado |
| Panel FortiGate (interfaces, DHCP, acciones admin) | Implementado |
| Analytics de tráfico (syslog → RDS → gráficos) | Implementado |
| SOC (baseline FortiGate, bloqueos IP/MAC/URL) | Implementado |
| Bloqueo por mal uso desde Analytics | Implementado |
| Usuarios panel + usuarios red (cautivo/RADIUS) | Implementado |
| Portal cautivo + página éxito post-login | Implementado |
| Panel Cisco Catalyst 2960 (lan5) + `lanClients` | Implementado y validado AWS (jump Forti SSH) |
| Detalle clientes LAN Forti (`directLanClients`) | Implementado — dedup lan5 vs Cisco |
| Topología Data Center | Implementado |
| Automatización Eval 3 (Ansible, pyATS, scripts) | Implementado en repo |
| Alertas §9 (V2/V5) + popup emergencia 24/7 | Implementado Sprint 7 (AWS) |

---

## 2. Arquitectura

```
[Navegador] → Next.js :3000 (32.192.129.186)
                 ↓ JWT
            FastAPI :8000 (34.231.132.86)
                 ├── RDS MySQL logs_seguridad
                 ├── FortiGate API (fortidream.fortiddns.com:8443)
                 └── Cisco 2960 (192.168.50.10) vía Telnet/jump/relay

[FortiGate] ──syslog UDP──→ EC2 syslog :514 (32.192.27.94) → ingest → RDS
[FortiGate] ──RADIUS──────→ FreeRADIUS → RDS (users/radcheck)
```

---

## 3. Backend (`FortiLink-Dash-Backend`)

### 3.1 Núcleo

| Módulo | Función |
|--------|---------|
| `app/main.py` | App FastAPI, CORS, routers, `/conexion-exitosa` |
| `app/auth.py` | JWT, bcrypt, guards permisos |
| `app/permissions.py` | Catálogo RBAC |
| `app/db.py` | PyMySQL → RDS |
| `app/config.py` | `.env.local`, FortiGateConfig |

### 3.2 API REST (53 rutas)

#### Autenticación — `/api/auth`
- `POST /login`, `GET /me`, `GET /permissions`

#### Usuarios de red (cautivo) — `/api/users`
- CRUD + `POST /users/import-csv` — permiso `network_users:manage`

#### Usuarios del panel — `/api/dashboard-users`
- CRUD + catálogo permisos — permiso `dashboard_users:manage`

#### FortiGate — `/api/fortigate`
- `GET /health`, `/status`, `/interfaces`
- `PUT /interfaces/{name}` — up/down
- `POST /config/session`, `GET /config` — config con sesión 30s
- `POST /actions/reboot|save-config|shutdown`, `GET /actions/diagnostics`

#### Analytics — `/api/analytics`
- `GET /summary`, `/services`, `/domains`, `/bandwidth`, `/users-sites`, `/sites-ranking`
- `POST /ingest/run` — disparo manual ingest

#### SOC — `/api/soc`
- `GET /baseline/compliance`
- `GET /blocks/ips` — `items[{ip, comment}]`
- `GET /blocks/macs` — `items[{mac, comment}]`
- `GET /blocks/urls`, `GET /blocks/audit`
- `POST/DELETE` bloqueos IP, MAC, URL
- `POST /blocks/enforce` — bloqueo unificado (ip/mac/url/user)
- `POST /blocks/ports`
- `GET /alerts`, `GET /alerts/summary`, `POST /alerts/evaluate`
- `PATCH /alerts/{id}`, `POST /alerts/{id}/enforce`

#### Cisco — `/api/cisco`
- `GET /health`, `/device`, `/interfaces`
- `PUT /interfaces/{port}` — shutdown/descripción

### 3.3 Módulos de dominio

| Módulo | Función |
|--------|---------|
| `fortigate_client.py` + `fortigate_mappers.py` | Cliente REST FortiGate |
| `fortigate_syslog_parser.py` + `ingest_fortigate_syslog.py` | Parser e ingesta syslog → `traffic_sessions` |
| `blocked_devices_store.py` | Auditoría `blocked_devices` |
| `cisco_config.py`, `cisco_client.py`, `cisco_forti_jump.py`, `cisco_identity.py`, `cisco_relay_client.py` | Acceso switch lan5 + enriquecimiento MAC |
| `forti_lan_clients.py` | `directLanClients` sin duplicar PCs del 2960 |
| `app/soc/fortigate_baseline_core.py` | Motor baseline v3 (~3200 líneas): compliance, bloqueos |
| `app/soc/block_registry.py` | Orquestación Forti + RDS + usuario cautivo |
| `app/security_alerts_store.py`, `app/soc/alert_evaluator.py` | Alertas §9 (V2, V5) |

### 3.4 Scripts operativos (91 en `scripts/`)

| Área | Ejemplos |
|------|----------|
| Auth/RDS | `seed_dashboard_admin.py`, `migrate_permissions_column.py` |
| RADIUS/cautivo | `configure_fortigate_captive_aws.py`, `verify_captive_all_lans.py`, `map_captive_radius_full.py` |
| Syslog/analytics | `ingest_fortigate_syslog.py`, `run_analytics_migration.py` |
| SOC | `fortigate_baseline.py`, `smoke_soc_blocks.py`, `migrate_blocked_devices.py` |
| Forti admin | `restore_forti_admin_access.py`, `enable_aws_ssh_for_cisco_jump.py` |
| Cisco | `test_cisco_forti_jump.py`, `diagnose_cisco_forti_path.py`, `probe_cisco_enriched.py`, `probe_forti_direct_clients.py` |
| Alertas §9 | `migrate_security_alerts.py`, `evaluate_security_alerts.py` |
| AWS tests | `run_aws_smoke.py`, `run_aws_full_test.py` |

---

## 4. Frontend (`FortiLink-Dash-Frontend`)

### 4.1 Rutas (17 páginas estáticas)

| Ruta | Función |
|------|---------|
| `/login` | Autenticación JWT |
| `/dashboard` | Panel FortiGate |
| `/dashboard/analytics` | KPIs, gráficos, ranking sitios, bloqueo abuso |
| `/dashboard/soc/compliance` | Cumplimiento baseline |
| `/dashboard/soc/blocks` | Bloqueos IP/MAC/URL + auditoría |
| `/dashboard/soc/alerts` | Alertas violación seguridad + historial |
| `/dashboard/cisco` | Switch Catalyst 2960 |
| `/dashboard/datacenter` | Topología ISP→Forti→Cisco |
| `/dashboard/configuracion/usuarios-dashboard` | CRUD panel + permisos |
| `/dashboard/configuracion/usuarios-red` | CRUD red + CSV |

### 4.2 Seguridad UI

- `middleware.ts` — cookie JWT en `/dashboard/*`
- `route-permissions.ts` — matriz ruta↔permiso, menú, landing post-login
- `RouteGuard`, `DashboardAccessGuard`, `PermissionEditor`

### 4.3 Clientes API

- `lib/auth/api.ts` — `apiFetch` con Bearer
- `lib/soc/api.ts` — compliance, bloqueos, alertas, enforce
- `security-alert-watchdog.tsx` — popup emergencia + sirena (poll 12 s, `soc:view`; Silenciar solo audio)
- `emergency-sound.ts` — bucle WAV muteado / unmute al alertar
- `seed_test_security_alert.py` — alerta de prueba §9 en EC2
- `lib/fortigate/types.ts`, `lib/cisco/types.ts`

---

## 5. Base de datos (`logs_seguridad`)

| Tabla / vista | Uso |
|---------------|-----|
| `dashboard_users` | Login panel, RBAC, `permissions_json` |
| `users` + vista `radcheck` | Portal cautivo / FreeRADIUS |
| `traffic_sessions` | Analytics (ingesta syslog) |
| `ingest_cursor` | Cursor ingesta incremental |
| `blocked_devices` | Auditoría bloqueos SOC |
| `security_alerts` | Alertas violación seguridad §9 |
| `security_events` | Legado (no usar para analytics nuevos) |
| Tablas FreeRADIUS | `radcheck`, `radreply`, etc. |

---

## 6. Integraciones externas

### FortiGate (FGT-50E, FortiOS 6.2)
- API REST usuario **Dream** desde backend AWS
- Syslog L1 → `32.192.27.94:514`
- Baseline SOC: políticas 98 (LAN), 99 (WAN), threat feeds, URL filter
- Bloqueo MAC: objetos `start-mac`/`end-mac` (no `macaddr` solo)

### Portal cautivo
- Grupo `FL_RADIUS_CP` / `RDS_RADIUS`
- Redirect post-auth → `/conexion-exitosa`
- Scripts lab + AWS para políticas lan–lan5

### Cisco Catalyst 2960 (lan5)
- IP `192.168.50.10`, usuario `fortilink`, Telnet
- Transporte AWS: `CISCO_TRANSPORT=forti_ssh` (jump) o `relay` (campus)

---

## 7. Automatización (`automation/`)

| Artefacto | Propósito |
|-----------|-----------|
| `ansible/playbooks/ios_facts.yml` | Facts IOS vía Ansible |
| `ansible/playbooks/apply_baseline.yml` | Baseline switch |
| `scripts/apply_lan5_baseline.py` | Baseline Telnet Python |
| `pyats/test_connectivity.py` | Prueba pyATS |
| `docs/EVALUACION3_AUTOMATION.md` | Plan NETCONF / limitaciones 2960 |

---

## 8. Despliegue

| Entorno | Herramientas |
|---------|--------------|
| Lab histórico (.109–.112) | `deploy/local/*`, `LAB_STACK.md` |
| AWS v3 (activo) | `deploy/aws-backup/deploy-aws.ps1`, `deploy-soc-aws.ps1`, `deploy-frontend-aws.ps1` |

**IPs producción estudiante (2026-06):**

| Servicio | IP |
|----------|-----|
| Backend | `34.231.132.86:8000` |
| Frontend | `32.192.129.186:3000` |
| Syslog | `32.192.27.94:514` |
| RDS | `bd-seguridad-proyecto.cw1ou600cpu7.us-east-1.rds.amazonaws.com` |
| FortiGate | `fortidream.fortiddns.com:8443` |

---

## 9. Sprints y hitos programados

| Sprint / hito | Entregable código |
|---------------|-------------------|
| Sprint 1 | Activo/inactivo usuarios panel y red |
| Sprint 2 | Navegación RBAC unificada (`route-permissions.ts`) |
| Sprint 3 | Bloqueo mal uso: `blocked_devices`, MAC, enforce, analytics |
| Release v3.0.0 | Tag `f0da289`, SOC en AWS |
| Eval 3 | Ansible + pyATS + Cisco panel |
| 2026-06-04 | Data Center, Cisco AWS, recovery Forti GUI |
| 2026-06-06 | SOC MAC/IP comentarios, fix FortiOS 6.2, FP4-LAN |
| 2026-06-11 | Cisco AWS jump Forti; `lanClients` + `directLanClients`; dedup lan5; deploy AWS |
| 2026-06-11 | Sprint 7 §9 alertas + `SecurityAlertWatchdog` popup/sirena |
| 2026-06-11 | Sirena sincronizada popup; Silenciar solo audio; validado AWS |

---

## 10. Pendientes principales (código por hacer)

Ver `PENDIENTES.md` completo. Resumen:

| Prioridad | Tarea |
|-----------|-------|
| Media | §9 evolutivo: timer systemd, reglas V1/V3/V4/V6, prueba E2E documentada |
| Media | Reglas automáticas mal uso (umbrales RADIUS, bandwidth) |
| Media | Prueba física portal cautivo 5 LANs |
| Baja | Informe técnico PDF final |

---

## 11. Documentación asociada

| Documento | Contenido |
|-----------|-----------|
| `MANUAL_USUARIO_FORTILINK_DASH.md` v1.4 | Manual operador (§7.3 alertas + popup) |
| `docs/NETWORK_SECURITY_ALERTS.md` | Diseño e implementación alertas §9 |
| `docs/CISCO_AWS_FORTI_JUMP.md` | Salto EC2→Forti→Cisco |
| `MANUAL_PROGRAMADOR_BD_FORTILINK_DASH.md` | BD, APIs, ingest |
| `AWS_V3_OPERACION.md` | Operación nube |
| `BITACORA.md` | Historial técnico cronológico |
| `PENDIENTES.md` | Tareas abiertas §1–§9 |
| `PROMPT_MAESTRO_FORTILINK_DASH_V1.md` | Especificación maestra |
| `docs/MISUSE_BLOCKING.md` | Criterios bloqueo mal uso |
| `docs/NETWORK_SECURITY_ALERTS.md` | Diseño alertas §9 |

---

*Documento generado como inventario consolidado del código en repositorio. Actualizar al cerrar hitos mayores.*
