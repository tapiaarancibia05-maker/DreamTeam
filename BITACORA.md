# Bitácora del Proyecto FortiLink Dash

> **Proyecto:** FortiLink Dash  
> **Carrera:** Ingeniería en Conectividad y Redes — Duoc UC  
> **Arquitectura:** Backend FastAPI + Frontend Next.js  
> **Modalidad:** Desarrollo local + servidores Linux + AWS EC2  
> **Documento maestro asociado:** `PROMPT_MAESTRO_FORTILINK_DASH_V1.md`

---

## Objetivo de esta bitácora

Este documento conserva el historial técnico completo del proyecto, desde las primeras pruebas hasta el estado actual, incluyendo decisiones, errores, correcciones y pendientes.

Regla operativa:
- La bitácora se actualiza en tiempo real, en espejo con `PROMPT_MAESTRO_FORTILINK_DASH_V1.md`, cada vez que se aplique un cambio técnico.
- Los **pendientes abiertos** se registran y consultan en `PENDIENTES.md` (por sección §1–§7).
- No se permite acumular cambios para documentarlos "después".

Protocolo de registro en tiempo real:
1. Aplicar cambio.
2. Registrar entrada inmediata en la sesión activa.
3. Reflejar el mismo cambio en el prompt maestro.
4. Continuar con el siguiente cambio.

Formato mínimo por entrada:
- `Cambio:` qué se modificó.
- `Evidencia:` pruebas/comandos/salidas observadas.
- `Impacto:` efecto técnico u operacional.
- `Estado:` `aplicado`, `validado`, `pendiente` o `descartado`.

---

## Sesión 2026-06-11 — Informe final v2 (contraste Word escritorio)

| Cambio | Evidencia | Impacto | Estado |
|--------|-----------|---------|--------|
| Informe consolidado v2 | `docs/INFORME_FINAL_FORTILINK_DASH_v2.md` | Supersede Word `(1).docx`; Sprint 7, Cisco AWS, 17 páginas | aplicado |
| Export Word | `Desktop/SDN Informes/.../INFORME_FINAL_FORTILINK_DASH_v2.docx` | Entregable académico actualizado | aplicado |
| Guía export | `docs/EVAL3_INFORME_EXPORT.md` | Referencia informe v2 + pandoc/docx | aplicado |

---

## Sesión 2026-06-11 — Sprint 7: sirena popup validada en AWS

| Cambio | Evidencia | Impacto | Estado |
|--------|-----------|---------|--------|
| Canal audio muteado al cargar dashboard | `initEmergencySirenChannel()` en `SecurityAlertWatchdog`; `emergency-sound.ts` WAV bucle + `<audio loop muted>` | Sirena suena al mismo tiempo que el popup (sin botón extra) | validado |
| **Silenciar** solo corta sonido | `soundSilencedForIdRef`; popup permanece hasta Atender | Operador lee la alerta sin presión sonora continua | validado |
| **Atender y bloquear** corta sirena | `handleAttend` orden stop → response modal | Sin sirena en segundo diálogo | validado |
| Script demo alertas | `seed_test_security_alert.py` en EC2 | Pruebas E2E popup (#15–#19) | validado |
| Deploy frontend AWS | `deploy-frontend-aws.ps1` múltiples iteraciones | `32.192.129.186:3000` producción | validado |

**Evolutivo:** reemplazar tono WAV generado por archivo de alarma personalizado (`public/` o URL).

---

## Sesión 2026-06-11 — Sprint 7: alertas §9 (MVP)

| Cambio | Evidencia | Impacto | Estado |
|--------|-----------|---------|--------|
| Tabla `security_alerts` | `migrate_security_alerts.py` | Persistencia alertas en RDS | aplicado |
| Evaluador V2 + V5 | `alert_evaluator.py`, `evaluate_security_alerts.py` | Pico tráfico y regresión compliance | aplicado |
| API SOC alertas | `GET/PATCH/POST /api/soc/alerts/*` | Panel + enforce usuario/IP | aplicado |
| UI `/dashboard/soc/alerts` | `alerts-panel.tsx`, badge en `soc-subnav` | Operador SOC ve y actúa alertas | aplicado |

**Pendiente Sprint 7:** reglas V1/V3/V4/V6; ejecutar timer en EC2 tras próximo deploy.

## Sesión 2026-06-11 — Sprint 7 evolutivo: timer + E2E + guía Eval 3

| Cambio | Evidencia | Impacto | Estado |
|--------|-----------|---------|--------|
| Timer `fortilink-security-alerts.timer` | `deploy-soc-aws.ps1` → EC2 `34.231.132.86`; `systemctl is-active` OK, próxima ejecución ~10 min | Evaluación §9 cada 10 min en backend EC2 | validado |
| Script `run_security_alerts_e2e.py` | `docs/SECURITY_ALERTS_E2E_AWS.md` | Prueba API reproducible desde PC | aplicado |
| Guía PDF Eval 3 | `docs/EVAL3_INFORME_EXPORT.md` | Checklist capturas + pandoc/VS Code | aplicado |
| Commit Sprint 7 | `b27e709` push `origin/lab-v2` | Código alertas + popup en GitHub | validado |

- **Cambio:** `SecurityAlertWatchdog` — popup emergencia + sirena Web Audio, notificación navegador, flujo Silenciar / Atender y bloquear.
- **Evidencia:** build OK; deploy frontend AWS; informes sincronizados (PROMPT_MAESTRO, COMPILACION, Partes I–III, manuales v1.3/v1.4).
- **Estado:** validado.

---

## Sesión 2026-06-11 — Cisco AWS vía Forti, paneles clientes LAN, deduplicación

| Cambio | Evidencia | Impacto | Estado |
|--------|-----------|---------|--------|
| Salto SSH EC2→Forti→Telnet Cisco (`CISCO_TRANSPORT=forti_ssh`) | `test_cisco_forti_jump.py` OK SW-LAN5; port-forward **22** en CPE MitraStar hacia Forti `192.168.1.101` | Backend AWS alcanza Catalyst `192.168.50.10` sin VPN | validado |
| Módulos backend Cisco | `cisco_forti_jump.py`, `cisco_client.py`, `cisco_identity.py`, `routers/cisco.py` | API `GET /api/cisco/interfaces` con `lanClients` | validado |
| Panel Cisco `/dashboard/cisco` | Tabla puertos (Puerto, Estado, Descripción, VLAN, Velocidad, Acción); sección **Detalle clientes LAN** con buscador | Gi0/1 Forti uplink 1 Gbps; Fa0/3 NOTDELL190875 100 Mbps | validado |
| `directLanClients` en Forti | `forti_lan_clients.py` + `GET /api/fortigate/interfaces` | Tabla **Detalle clientes LAN** en `/dashboard` alineada con Cisco | validado |
| Anti-duplicación lan5 | Si Cisco responde: lan5 muestra solo **Switch Cisco Catalyst (SW-LAN5)** `192.168.50.10`; PCs en Fa* solo en panel Cisco | NOTDELL190875 ya no aparece duplicado en Forti | validado |
| Documentación salto | `docs/CISCO_AWS_FORTI_JUMP.md` | Runbook CPE + Forti SSH + execute telnet | aplicado |
| Deploy producción AWS v3 | `deploy-soc-aws.ps1` (backend) + `deploy-frontend-aws.ps1`; `systemctl restart fortilink-backend` | `34.231.132.86:8000` / `32.192.129.186:3000` | validado |

**Pruebas API (2026-06-11):**

- `probe_cisco_enriched.py` → interfaces + `lanClients` con hostname NOTDELL190875 en Fa0/3.
- `probe_forti_direct_clients.py` → solo fila lan5 Switch Cisco; sin PC duplicado.
- `diagnose_cisco_forti_path.py` → SSH Forti + telnet Cisco OK.

**Archivos tocados:** `cisco_*.py`, `forti_lan_clients.py`, `routers/cisco.py`, `routers/fortigate.py`, `cisco-dashboard-content.tsx`, `dashboard-content.tsx`, `lib/cisco/types.ts`, `lib/fortigate/types.ts`, `deploy-soc-aws.ps1`, `docs/CISCO_AWS_FORTI_JUMP.md`, `PROMPT_MAESTRO`, `PENDIENTES.md`.

- **Cambio (docs):** Sincronización de informes y manuales del proyecto (usuario v1.3 en esta sesión; programador v1.2; Partes I–III, `COMPILACION`, `INFORME_MIGRACION_AWS`, `RELEASE_v3.0.0`, `EVALUACION3`, READMEs). Superseded por sync Sprint 7 → usuario v1.4, programador v1.3.
- **Evidencia:** Actualización en espejo con estado producción AWS 2026-06-11.
- **Impacto:** Entrega académica e onboarding alineados al código desplegado.
- **Estado:** aplicado.

---

## Sesión 2026-06-06 — Informe migración AWS

- **Cambio:** `docs/INFORME_MIGRACION_AWS.md` — extracción cuenta `957266312578`, recreación mínima cuenta `217722172106` (AWS v3).
- **Evidencia:** INVENTARIO.md, dump-vpc, create-network/compute-minimal, deploy-aws, comparativa IPs.
- **Impacto:** Documento para informe académico y onboarding migración.
- **Estado:** aplicado.

## Sesión 2026-06-06 — Compilación proyecto + SOC MAC/IP

- **Cambio:** Documento `docs/COMPILACION_PROYECTO_FORTILINK_DASH.md` — inventario consolidado backend (53 rutas), frontend (16 páginas), BD, integraciones, deploy, pendientes.
- **Evidencia:** `next build` OK; `from app.main import app` → 53 rutas; exploración repo routers/scripts/automation.
- **Impacto:** Referencia única para informe académico y onboarding técnico.
- **Estado:** validado.

## Sesión 2026-06-06 — SOC bloqueos MAC/IP (FortiOS 6.2) + §9 alertas (diseño)

| Cambio | Evidencia | Impacto | Estado |
|--------|-----------|---------|--------|
| §9 alertas violación seguridad en `PENDIENTES.md` | Nueva §9 + criterio MVP | Hoja de ruta alertas automáticas | aplicado |
| Borrador `docs/NETWORK_SECURITY_ALERTS.md` | Catálogo V1–V6, modelo `security_alerts` | Alcance §9 documentado | aplicado |
| Fix bloqueo MAC HTTP 500 (FortiOS 6.2) | `start-mac`/`end-mac` en `block_mac`; payloads fallback 7.x | Panel SOC bloquea MAC desde AWS | validado |
| Baseline **FP4-LAN** política 98 | `SOC-Auto-Block-LAN-Sources` antes de cautivas 4–8 | MAC campus efectiva en LAN | aplicado (requiere aplicar baseline en Forti) |
| API `GET /api/soc/blocks/macs` | Lista separada de IPs; objetos `BLOCK-MAC-*` excluidos de `/blocks/ips` | Fin mezcla MAC en pestaña IP | validado |
| Fix desbloqueo MAC (422) | `normalize_mac` acepta `MAC-…` / `BLOCK-MAC-…`; UI usa `DELETE /blocks/mac` | Desbloqueo desde pestaña MAC | validado |
| Comentarios en listas IP y MAC | `items[{ip\|mac, comment}]` + merge auditoría `blocked_devices` | Comentario del panel visible en tabla | validado |
| Frontend `blocks-panel.tsx` | Tabs IP/MAC con columnas Comentario; contadores; textos políticas 98/99 | UX SOC bloqueos | validado |
| Deploy AWS | `deploy-soc-aws.ps1` + `deploy-frontend-aws.ps1` | `34.231.132.86` / `32.192.129.186` | validado |

**Pruebas API (2026-06-06):**

- Bloqueo MAC `e4:b9:7a:65:16:55` → 200 (tras fix 6.2).
- Listado MAC con comentario (`68:da:73:ad:42:42` / «mal uso de internet»).
- Roundtrip IP `203.0.113.50` bloqueo/desbloqueo + comentario en listado.
- `DELETE /blocks/ips/MAC-…` → 422 esperado (no confundir pestañas).

**Archivos tocados:** `fortigate_baseline_core.py`, `block_registry.py`, `routers/soc.py`, `blocks-panel.tsx`, `lib/soc/api.ts`, `types.ts`, `docs/MISUSE_BLOCKING.md`, `PENDIENTES.md`, `docs/NETWORK_SECURITY_ALERTS.md`.

---

## Sesión 2026-06-04 — Cisco AWS, Forti GUI recovery, docs

- **Cambio:** Panel Data Center/Cisco en frontend AWS; backend `cisco_forti_jump.py`, relay campus, scripts Forti (`enable_aws_ssh_for_cisco_jump`, revert/restore); variables `CISCO_*` en EC2.
- **Evidencia:** Despliegue frontend/backend AWS; RDS OK (`diagnose_rds_dashboard_users.py`); PUT `/api/dashboard-users` 200; Forti console: `wan1` quedó solo `ssh` → GUI caída; recuperado con `allowaccess ping https ssh…` y local-in `srcaddr all`.
- **Impacto:** Acceso Forti por DDNS restaurable por consola; Cisco desde nube bloqueado por CPE (SSH dropbear); documentación `FORTI_ADMIN_RECOVERY.md`, `AWS_V3_OPERACION.md`, manuales v1.1.
- **Estado:** docs `validado`; Cisco salto AWS `pendiente` (CPE o relay).

## Sesión 2026-06-03 — §6 lab, §7 release v3, §8 Eval 3

| Cambio | Evidencia | Impacto | Estado |
|--------|-----------|---------|--------|
| `automation/ansible` + `pyats` | `ios_facts.yml`, `test_connectivity.py` | Rúbrica SSH/Ansible | aplicado |
| Plan NETCONF + doc Eval 3 | `docs/EVALUACION3_AUTOMATION.md` | Justificación 2960 | aplicado |
| LAB_STACK auth + MariaDB autostart | `setup-mariadb-autostart.sh`, FREERADIUS notes | §6 documentado | aplicado |
| Release v3 + LAB_V2 superseded | `RELEASE_v3.0.0.md`, banner LAB_V2 | §7 documentado | aplicado |
| Tag `v3.0.0` remoto | Comandos en RELEASE — pendiente aprobación equipo | GitHub | pendiente |
| Ejecución Ansible en campus | Requiere IP SSH 2960 + PC en lan5 | Evidencia informe | pendiente |

---

## Sesión 2026-06-03 — Sprint 3 (§4) y §5 portal cautivo

| Cambio | Evidencia | Impacto | Estado |
|--------|-----------|---------|--------|
| Tabla `blocked_devices` + API audit/MAC/enforce | `migrate_blocked_devices.py`, `block_registry.py`, `soc.py` | Auditoría y bloqueo usuario cautivo | aplicado |
| Bloqueo MAC en Forti | `block_mac` en baseline_core | Política 99 aplica a MAC | aplicado |
| Analytics → bloquear sitio/usuario | `sites-ranking-panel`, `enforceBlock` | Mal uso desde ranking | aplicado |
| Doc criterios mal uso | `docs/MISUSE_BLOCKING.md` | Diseño §4 | aplicado |
| Checklist cautivo todas LANs | `CAPTIVE_LAN_CHECKLIST.md`, `verify_captive_all_lans.py` | §5 verificación API | aplicado |
| Deploy AWS + migración RDS | deploy-soc, migrate_blocked_devices, verify LANs OK | Nube v3 | validado |
| Prueba física cautivo 5 LANs | Checklist §5 — requiere PC en cada VLAN | §5 cierre | pendiente |

---

## Sesión 2026-06-03 — Sprint 2: navegación RBAC unificada

| Cambio | Evidencia | Impacto | Estado |
|--------|-----------|---------|--------|
| `route-permissions.ts` como fuente única | `ROUTE_ACCESS_RULES`, `NAV_MENU_ITEMS`, cookies middleware | Matriz ruta↔permiso y menú ordenado | aplicado |
| Layout dashboard + `DashboardAccessGuard` | `layout.tsx`, `dashboard-access-guard.tsx` | URL directa redirige a home permitido | aplicado |
| Login `?next=` + `refreshMe` cookies | `auth-context.tsx`, `login/page.tsx` | Permisos en cookie tras `/me` | aplicado |
| `RouteGuard` en `/dashboard` | `dashboard/page.tsx` | FortiGate exige `dashboard:view` | aplicado |
| Doc matriz | `docs/NAVIGATION_PERMISSIONS.md` | Referencia §3 PENDIENTES | aplicado |
| Deploy frontend AWS | `deploy-frontend-aws.ps1` → `32.192.129.186`, build OK | Sprint 2 en nube | validado |

---

## Sesión 2026-06-03 — Sprint 1: activo/inactivo panel y red

| Cambio | Evidencia | Impacto | Estado |
|--------|-----------|---------|--------|
| Toggle estado en listado dashboard | `usuarios-dashboard/page.tsx` → `PUT { is_active }` | Un clic activa/desactiva sin editar | aplicado |
| Protección último admin con `dashboard_users:manage` | `dashboard_users.py` `_guard_last_dashboard_manager` | No quedar sin administrador del panel | validado |
| `users.is_active` + `radcheck` solo activos | `migrate_users_is_active.py` en RDS AWS | Inactivos no autentican en cautivo | validado |
| Toggle estado usuarios de red | `usuarios-red/page.tsx` + `users.py` | Misma UX que panel dashboard | aplicado |
| Deploy backend AWS | EC2 `34.231.132.86`; `systemctl` active | API `/api/users` devuelve `isActive` | validado |
| Frontend AWS | `deploy-frontend-aws.ps1` OK; servicio active | Toggles Sprint 1 en `32.192.129.186:3000` | validado |
| Política solo nube | `AWS_V3_OPERACION.md` flujo despliegue | Sin lab local como destino | aplicado |

---

## Sesión 2026-06-03 — Manuales programador v1.1 y usuario v1.0

| Cambio | Evidencia | Impacto | Estado |
|--------|-----------|---------|--------|
| Manual programador v1.1 | `MANUAL_PROGRAMADOR_BD_FORTILINK_DASH.md` | AWS v3, `dashboard_users`, SOC, RBAC, §14 entornos | aplicado |
| Manual usuario v1.0 | `MANUAL_USUARIO_FORTILINK_DASH.md` | Guía operador: login, menú, FortiGate, Analytics, SOC, usuarios | aplicado |
| Referencias cruzadas | `PROMPT_MAESTRO`, `AWS_V3_OPERACION.md` | Documentación alineada | aplicado |

---

## Sesión 2026-06-03 — RDS AWS detenido (recuperación sin recrear)

| Cambio | Evidencia | Impacto | Estado |
|--------|-----------|---------|--------|
| Diagnóstico RDS | `describe-db-instances`: `bd-seguridad-proyecto` existía, estado **stopped** (no eliminado) | Explica por qué no se veía operativo en consola/búsqueda activa | validado |
| Arranque RDS | `start-db-instance` + `wait db-instance-available` → **available** | BD `logs_seguridad` accesible de nuevo | validado |
| Arranque EC2 v3 | `start-instances` backend/frontend/syslog → **running** | Stack AWS v3 completo | validado |
| Conectividad BD | Desde backend: `SELECT 1`, `users=2`, `dashboard_users=5` | Datos de última sesión intactos | validado |
| Smoke end-to-end | `run_aws_smoke.py` 6/6 PASS (`34.231.132.86`, Forti reachable) | Login JWT + SOC OK | validado |
| Doc operación | `AWS_V3_OPERACION.md` sección RDS detenido + comandos arranque | Evita recrear RDS innecesariamente | aplicado |

**No se recreó RDS** (misma config: MySQL 8.4.5, `db.t3.micro`, 20 GB, `logs_seguridad`, SG `sg-013cd63523c44eea8`).

---

## Sesión 2026-06-01 — Inventario Cisco lan5, Evaluación 3 y respaldo descanso

| Cambio | Evidencia | Impacto | Estado |
|--------|-----------|---------|--------|
| Confirmación hardware **lan5** | Foto `Catalyst 2960 Series` cableado a puerto Forti **lan5**; subnet `192.168.50.99/24` | Topología física documentada para informe académico | validado |
| Detección previa en dash | Tabla «Detalle Clientes LAN»: hostname `Switch`, IOS `12.2(35)SE5`, MAC `00:22:91:d8:83:89`, fuente `device-monitor` | FortiLink ya identifica el switch como cliente Cisco (vista FortiGate, no NETCONF) | validado |
| Análisis rúbrica Eval 3 | Sin Ansible/pyATS/NETCONF formal en repo; 2960 + IOS 12.2 sin NETCONF nativo | Plan: `automation/` SSH/Ansible; NETCONF vía recurso alterno o acuerdo docente | pendiente |
| Respaldo local timestampado | `_respaldos/20260601_rest_session/` (`repo_git_tracked.zip`, `codigo_sin_build.zip`, docs, foto) | Punto de restauración antes de módulo automatización Cisco | validado |
| Docs espejo | `PROMPT_MAESTRO`, `PENDIENTES` §8, esta bitácora | Trazabilidad para retomar tras descanso | aplicado |

**Topología lan5 (laboratorio físico):**

```text
FortiGate 50E — interfaz lan5 (192.168.50.99/24, 1 Gbps, cautivo FL_RADIUS_CP)
        └── Catalyst 2960 Series (IOS 12.2.x) — gestión/clientes en 192.168.50.0/24
                └── PCs / endpoints detrás del switch
```

**Notas técnicas Cisco:**
- Administración desde el dash hoy = solo **monitoreo** vía API Forti (`/api/fortigate/interfaces`).
- Configuración del switch (VLANs, puertos) requiere **SSH desde LAN**; backend AWS no alcanza `192.168.50.x` sin VPN/agente local.
- Histórico: el mismo equipo apareció en **lan3** antes de mover cable a **lan5** (etapa 19 bitácora).

**Pendiente próxima sesión:** IP gestión SSH del 2960, carpeta `automation/ansible` + inventario host `cisco-lan5`.

---

## Sesión 2026-06-01 — Operación solo AWS (VMs apagadas)

| Cambio | Evidencia | Impacto | Estado |
|--------|-----------|---------|--------|
| Runbook AWS v3 | `AWS_V3_OPERACION.md`, `.env.aws.example`, `run_aws_smoke.py` | Pruebas reales sin lab local | aplicado |
| Smoke AWS desde PC | Backend/Frontend/Forti health/login OK en `34.231.132.86` | Stack v3 operativo | validado |
| Rutas `/api/soc/*` en EC2 | `deploy-soc-aws.ps1`; smoke AWS 7/7 PASS | SOC en produccion AWS v3 | validado |
| Fix compliance WB1 KeyError | `_pct()` con web_blocking vacio | GET `/api/soc/baseline/compliance` HTTP 200 | validado |
| Logging L1 syslogd2 → `32.192.27.94` | `--apply-policy L1` en EC2 | Compliance logging/overall **100%** | validado |
| Módulo SOC backend en repo | `app/soc/*`, `routers/soc.py`, `fortigate_baseline.py` | Baseline + bloqueos vía API | aplicado |
| Git push `lab-v2` | Commits `5e315fb`, `d1e993a`, tests | Código SOC versionado | validado |

---

## Sesión 2026-06-03 — UI SOC, despliegue frontend AWS y fix sesión

| Cambio | Evidencia | Impacto | Estado |
|--------|-----------|---------|--------|
| Permisos `soc:view` / `soc:action` | `permissions.py` + editor frontend | RBAC SOC separado de panel Forti | validado |
| Páginas `/dashboard/soc/compliance` y `/blocks` | Build Next OK; HTTP 200 en EC2 | Operador ve compliance y bloqueos | validado |
| Nav lateral SOC + renombre FortiGate | `layout.tsx` | Navegación alineada a diseño SOC | validado |
| `deploy-frontend-aws.ps1` | Build local `.next` + swap EC2; service active | Evita OOM de `npm ci` en t3.micro | validado |
| Fix "Cargando sesion…" | Rewrite `/api/auth/me` timeout; `resolveApiUrl()` + CORS | Frontend usable tras login | validado |
| Pruebas integrales | `run_aws_full_test.py` TODAS OK; usuario confirma | Stack v3 end-to-end | validado |
| Git `lab-v2` | `d6ef054`, `b39dcbd`, `2f4cb0d` push DreamTeam | Frontend SOC en remoto | validado |
| Docs SOC | `SOC_BASELINE.md`, prompt maestro, bitácora | Trazabilidad para LLM | aplicado |

**URLs operativas:**
- Dashboard: http://32.192.129.186:3000
- SOC: `/dashboard/soc/compliance`, `/dashboard/soc/blocks`
- API: http://34.231.132.86:8000

**Pendiente diseño fase 2:** pantalla Inicio con KPIs (ver conversación diseño UX).

---

## Sesión 2026-06-03 — AWS v3 (cuenta estudiante), portal cautivo y release 3.0

| Cambio | Evidencia | Impacto | Estado |
|--------|-----------|---------|--------|
| Recreación AWS mínima | `deploy/aws-backup/create-network-minimal.ps1`, `deploy-aws.ps1`; cuenta `217722172106` | Stack operativo sin clonar VPC antigua | validado |
| Backend v3 + FreeRADIUS + RDS | EC2 `34.231.132.86`, RDS `logs_seguridad`, `radtest` Access-Accept | Misma lógica que lab `.110` en nube | validado |
| Forti API desde backend v3 | `trusthost` `34.231.132.86`; `FORTIGATE_HOST=fortidream.fortiddns.com:8443` | Dashboard consulta Forti desde AWS nueva | validado |
| Analytics / syslog v3 | Syslog `32.192.27.94`; ingest → `traffic_sessions` | Gráficos con datos reales | validado |
| Auth dashboard en RDS | `dashboard_users`; login `test` / admin seed | Panel protegido en AWS | validado |
| Depuración portal cautivo | `auth-http-basic=disable`; scripts `depurate_captive_portal_radius.py` | Deja de usar popup HTTP del navegador | validado |
| RADIUS Forti → AWS | `diagnose test authserver` succeeded; grupo `*` | Autenticación red contra RDS vía RADIUS | validado |
| Fix solo interfaz `lan` | `fix_lan_captive_hard_switch_lab.py`; `allowaccess` ping ssh | Cautivo en `192.168.10.x` alineado a lan3/lan4 | validado |
| Documentación | `CAPTIVE_RADIUS_MAP.md`, prompt maestro, bitácora | Trazabilidad v3 y mapeo cautivo | aplicado |
| Release Git **v3.0** | Rama `lab-v2` pusheada (SOC + frontend); tag `v3.0.0` opcional | Código en GitHub | validado |

**Definición v3.0:** lab v2 (código + auth) + despliegue AWS estudiante documentado + depuración cautivo/RADIUS. **No** es réplica 1:1 de la cuenta AWS `34.192.x`.

**Credenciales:** no registrar en bitácora; usar `secrets.local.json` / `.env.local` (gitignore).

---

## Sesión 2026-06-02 — Auth dashboard, RBAC y permisos granulares (lab v2)

| Cambio | Evidencia | Impacto | Estado |
|--------|-----------|---------|--------|
| Login JWT + tabla `dashboard_users` | `POST /api/auth/login` OK; seed admin | Acceso al panel protegido | validado |
| RBAC roles + `permissions_json` | `/api/auth/me` devuelve 7 permisos admin | Control fino por usuario | validado |
| CRUD usuarios dashboard | `/api/dashboard-users` | Admin gestiona cuentas | validado |
| UI atribuciones (clic en nombre) | Frontend `.109` build OK | Ver permisos sin referencia estática | validado |
| WAN protegida en dashboard | PUT interface down → 403 | Evita apagar enlace Forti | validado |
| Deploy lab | `deploy-lab-from-github.ps1` + migrate column | Código en `.109`/`.110` | validado |
| Documentación | `PENDIENTES.md`, prompt y bitácora | Trazabilidad pendientes | aplicado |

**Pendientes registrados** (ver `PENDIENTES.md`):
1. Activo / inactivo por usuario.
2. Ordenar inicio del programa.
3. Reglas de navegación.
4. Bloqueo de equipos por mal uso de red.

---

## Estado actual — tres entornos (2026-06-03)

| Entorno | Documento | Nota |
|---|---|---|
| **Lab v2 (local)** | `LAB_V2.md`, `deploy/local/LAB_STACK.md` | VMs `.109`–`.112`; referencia y pruebas LAN |
| **AWS v3 (estudiante, activo)** | `PROMPT_RECREACION_MINIMO.md`, `CAPTIVE_RADIUS_MAP.md` | `34.231.132.86` backend, RDS, syslog, frontend `:3000` |
| **Producción AWS histórica** | tag `backup-prod-20260521` | `34.192.x` / `54.243.x`; **congelado** |

### AWS v3 — resumen

| Componente | Estado | Nota |
|---|---|---|
| Backend | ✅ | `34.231.132.86:8000` + FreeRADIUS `:1812` |
| Frontend | ✅ | `32.192.129.186:3000` |
| RDS | ✅ | `logs_seguridad` — `users`, `traffic_sessions`, `dashboard_users` |
| Syslog + ingesta | ✅ | `32.192.27.94` |
| Forti API | ✅ | DDNS `:8443`, trusthost backend v3 |
| Portal cautivo + RADIUS | ✅ | `diagnose test authserver` OK; depuración HTTP Basic; fix `lan` |
| Git release 3.0 | ⏳ | Commit/tag pendiente en `lab-v2` |

### Lab v2 — resumen

| Componente | Estado | Nota |
|---|---|---|
| Frontend | ✅ | `192.168.1.109:9002` |
| Backend | ✅ | `192.168.1.110:8000` |
| MariaDB (réplica RDS) | ✅ | `192.168.1.112` — `logs_seguridad` |
| Syslog + ingesta | ✅ | `192.168.1.111` → BD `.112` |
| FreeRADIUS | ✅ | `.110:1812` → `radcheck` en `.112`; `radtest` Access-Accept |
| Auth panel (JWT + RBAC) | ✅ | Login `/login`; permisos granulares; UI usuarios dashboard |
| FortiGate lab | ✅ | Syslog `.111`, RADIUS `.110`, API `.101` |

---

## Estado producción AWS (2026-05-19)

| Componente | Estado | Nota |
|---|---|---|
| Backend | ✅ Operativo | EC2 `34.192.212.126` — `fortilink-backend.service` |
| Frontend | ✅ Operativo | EC2 `54.243.81.170` — NGINX :443 → Next.js :3000 |
| Forti API por 443 | ✅ Operativo | `health` con `reachable=true` |
| Forti API por 8443 desde AWS | ❌ No operativo | Timeout y `0 packets` en sniffer Forti |
| Acceso Backend -> RDS | ✅ Operativo | `logs_seguridad` — `users`, `traffic_sessions`, analytics |
| Analytics / syslog | ✅ Operativo | EC2 syslog `52.4.87.6` — UDP :514, timer ingesta 1 min |
| Ranking sitios por usuario | ✅ Operativo | API `/api/analytics/sites-ranking` + UI tarjetas con % |
| VPN/IPsec Forti↔AWS | ⛔ Fuera de alcance | Sin IP pública estable / sin licencia VPN en FGT50E |

Decisión vigente:
- Operar backend contra `fortidream.fortiddns.com:443`.
- Mantener `8443` fuera del camino crítico hasta resolver bloqueo de red/perímetro.

---

## Línea de tiempo completa (desde inicio)

### Etapa 1 — Arranque del proyecto y revisión general

1. Se realizó revisión completa del monorepo (`backend` + `frontend` + composición general).
2. Se validó stack tecnológico:
   - Backend: FastAPI, `httpx`, `python-dotenv`.
   - Frontend: Next.js, TypeScript.
3. Se detectaron riesgos tempranos:
   - Manejo de secretos.
   - Endpoints sensibles sin capa de autenticación robusta.
   - Falta de pruebas automáticas consistentes.

---

### Etapa 2 — Puesta en marcha local y primeras incidencias

1. Se intentó ejecución local con y sin Docker.
2. Incidencias encontradas:
   - Docker no disponible en el entorno.
   - `npm run build` con sintaxis no portable en Windows (`NODE_ENV=...`).
   - `npm run lint` pedía setup interactivo de ESLint.
   - `pytest` faltante en entorno.
3. Ajustes:
   - Se trabajó ejecución sin Docker para avanzar.
   - Se fue corrigiendo configuración por entorno (Windows/Linux).

---

### Etapa 3 — Ajustes de conectividad Forti y variables de entorno

1. Se probaron múltiples combinaciones de host/puerto Forti:
   - IP pública, IP local y DDNS.
2. Se actualizaron iterativamente `.env.local` en backend/frontend.
3. Problemas observados:
   - Timeouts de red.
   - Respuestas 429 en algunos intentos.
4. Aprendizajes:
   - No todos los fallos eran de API/token; varios eran de red/perímetro.
   - La resolución correcta exige pruebas por capas (DNS, TCP, HTTPS, API).

---

### Etapa 4 — Despliegue en servidores separados

1. Se ejecutó despliegue en dos hosts Linux:
   - Backend en `192.168.1.110`.
   - Frontend en `192.168.1.109`.
2. Se habilitó operación persistente con `systemd`:
   - `fortilink-backend.service`.
   - `fortilink-frontend.service`.
3. Se dejó validado comportamiento esperado tras reinicio de equipos.

---

### Etapa 5 — Estandarización operativa y control de cambios

1. Se preparó estrategia de repositorio central (monorepo).
2. Se creó `.gitignore` raíz para evitar fuga de secretos y artefactos locales.
3. Se creó `PRODUCTION_RELEASE_PLAYBOOK.md` con:
   - precondiciones de release,
   - pasos de despliegue por componente,
   - validación E2E,
   - rollback.

---

### Etapa 6 — Nueva línea de trabajo: Syslog en AWS

1. Se incorporó instancia EC2 para recibir logs Forti (`13.222.143.195`).
2. Se trabajó `rsyslog` en UDP/TCP/TLS con varias iteraciones.
3. Errores típicos corregidos:
   - Sintaxis legacy vs moderna en `rsyslog`.
   - Problemas de parseo/escape de configuración.
4. Estado:
   - Base de configuración establecida.
   - Falta cierre de validación TLS end-to-end con envío real.

---

### Etapa 7 — Incidente principal: dashboard "sin conexión" en AWS

Contexto:
- Backend AWS no lograba consumir correctamente Forti en ruta prevista.

Acciones clave:
1. Pruebas directas desde backend EC2:
   - `443`: reachability OK.
   - `8443`: timeout.
2. Ajustes aplicados directamente en Forti:
   - `trusthost` para `34.192.212.126/32` en API user `Dream`.
   - Address object `AWS_BACKEND_34.192.212.126`.
   - `local-in-policy` en `wan1` para ese origen.
3. Validación final de backend:
   - Se fijó `FORTIGATE_HOST=fortidream.fortiddns.com:443`.
   - `GET /api/fortigate/health` y `status` operativos.

Resultado:
- Dashboard recupera conectividad usando `443`.
- Se aísla `8443` como problema de camino de red, no de aplicación.

---

### Etapa 8 — Validación de router doméstico y perímetro

1. Se revisó NAT/port forwarding:
   - `443 externo -> 8443 interno`.
   - `8443 externo -> 8443 interno`.
2. Se descartó CGNAT:
   - WAN router = `186.78.98.200`.
   - `whatismyip` = `186.78.98.200`.
3. Evidencia concluyente:
   - Sniffer Forti para tráfico AWS a 8443: `0 packets`.

Conclusión:
- El bloqueo de `8443` está antes del Forti (trayecto/perímetro o política del CPE/ISP).
- Operación estable recomendada por `443`.

---

### Etapa 9 — Gobernanza documental

1. Se creó `PROMPT_MAESTRO_FORTILINK_DASH_V1.md`.
2. Se estableció política de actualización continua:
   - Todo cambio técnico relevante debe reflejarse en la misma sesión.
3. Se creó esta `BITACORA.md` como historial integral.

---

### Etapa 10 — Acceso a RDS desde backend AWS (validado)

Cambio:
- Se revisó VPC/SG y se detectó timeout backend -> RDS en `3306`.
- Se aplicaron reglas SG faltantes:
  - Ingress en SG de RDS (`sg-07da407c2747de3c9`) permitiendo desde SG backend (`sg-00976522df138d1b4`) en `3306/tcp`.
  - Egress en SG backend (`sg-00976522df138d1b4`) hacia SG RDS (`sg-07da407c2747de3c9`) en `3306/tcp`.
- Se instaló `mysql-client` en backend EC2 para prueba funcional.

Evidencia:
- Antes del cambio: `tcp3306_fail timed out`.
- Después del cambio: `tcp3306_ok`.
- Prueba SQL real:
  - `SELECT 1 AS ok, NOW() AS server_time;`
  - Resultado: `ok=1`.

Impacto:
- Backend ya tiene conectividad y autenticación real contra RDS.
- Se elimina bloqueo crítico para funcionalidades dependientes de base de datos.

Estado:
- `validado`.

---

### Etapa 11 — Nuevos campos de validación de usuarios en logs RDS

Cambio:
- Se agregaron dos columnas nuevas en `logs_seguridad.security_events`:
  - `User` (`varchar(100)`)
  - `Password` (`varchar(255)`)

Evidencia:
- Verificación de esquema post-cambio:
  - `User	varchar(100)	YES`
  - `Password	varchar(255)	YES`
- Comando aplicado desde backend EC2 vía conexión administrativa a RDS.

Impacto:
- El almacenamiento de logs ahora puede guardar datos de validación de usuario en los campos solicitados.
- Se mantiene compatibilidad con columnas existentes del esquema.

Estado:
- `validado`.

---

### Etapa 12 — Inserción de usuario solicitado en tabla de logs

Cambio:
- Se insertó un registro en `logs_seguridad.security_events` con:
  - `User = cri.tapiaa@duocuc.cl`
  - `Password = Duoc.2026`
  - `event_type = user_validation`
  - `action = manual_insert`

Evidencia:
- Consulta de verificación devolvió:
  - `id=10894`
  - `event_type=user_validation`
  - `action=manual_insert`
  - `User=cri.tapiaa@duocuc.cl`
  - `Password=Duoc.2026`

Impacto:
- El dato solicitado quedó almacenado y verificable en RDS.
- Se habilita validación/manual test sobre las nuevas columnas.

Estado:
- `validado`.

---

### Etapa 13 — Activación portal cautivo Forti con validación RDS

Cambio:
- Se instaló y configuró `FreeRADIUS` en backend EC2 (`34.192.212.126`) como puente de autenticación.
- Se configuró `FreeRADIUS` para consultar MySQL RDS (`logs_seguridad`) y validar usuarios desde datos derivados de `security_events.User` y `security_events.Password`.
- Se creó `VIEW radcheck` y tablas auxiliares requeridas (`radreply`, `radpostauth`, `radusergroup`, `radgroupcheck`, `radgroupreply`) para compatibilidad con el esquema RADIUS.
- Se creó en Forti:
  - Servidor RADIUS: `RDS_RADIUS` (hacia `34.192.212.126`).
  - Grupo de usuarios: `RDS_CAPTIVE_GROUP`.
- Se habilitó portal cautivo en interfaces:
  - `lan`
  - `lan2`
  - `lan3`
- Se actualizaron políticas de salida a `wan1` (`policyid` `5`, `6`, `7`) para usar el grupo `RDS_CAPTIVE_GROUP`.

Evidencia:
- Prueba local RADIUS desde backend:
  - `radtest cri.tapiaa@duocuc.cl Duoc.2026 127.0.0.1 0 testing123`
  - Resultado: `Access-Accept`.
- Validación API Forti:
  - `user/radius/RDS_RADIUS` creado y activo.
  - `user/group/RDS_CAPTIVE_GROUP` creado con miembro `RDS_RADIUS`.
  - Interfaces `lan/lan2/lan3` con `security-mode=captive-portal` y `security-groups=[RDS_CAPTIVE_GROUP]`.
  - Políticas `5/6/7` con grupo `RDS_CAPTIVE_GROUP`.

Impacto:
- El portal cautivo quedó operativo en redes LAN definidas.
- La validación de credenciales del portal ahora se resuelve contra la base RDS mediante el puente RADIUS.

Estado:
- `aplicado`.
- `validado` (backend RADIUS + configuración Forti confirmada por API).

---

### Etapa 14 — Endurecimiento del portal y pantalla de conexión exitosa

Cambio:
- Se endureció el flujo de autenticación:
  - Rotación del secreto compartido RADIUS entre Forti y `FreeRADIUS`.
  - `auth-secure-http=enable` en Forti.
  - `auth-ssl-min-proto-version=TLSv1-2`.
  - `auth-timeout=30` (idle-timeout).
  - `auth-keepalive=enable`.
- Se agregó endpoint visual en backend:
  - `GET /conexion-exitosa`
  - Renderiza una pantalla completa de “Conexión exitosa”.
- Se configuró en políticas cautivas (`5`, `6`, `7`) la redirección:
  - `auth-redirect-addr=34.192.212.126`
  - `redirect-url=https://34.192.212.126:8000/conexion-exitosa`

Evidencia:
- Forti API respondió `status=success` en:
  - actualización de `user/radius/RDS_RADIUS` (secret rotado),
  - actualización de `user/setting`,
  - actualización de políticas `5/6/7`.
- Verificación de valores:
  - `auth-secure-http=enable`
  - `auth-ssl-min-proto-version=TLSv1-2`
  - `auth-timeout=30`
  - `policy 5 auth-redirect-addr/redirect-url` aplicados.
- Backend:
  - `https://127.0.0.1:8000/conexion-exitosa` -> `200`.
  - `https://34.192.212.126:8000/conexion-exitosa` -> `200`.
- RADIUS post-endurecimiento:
  - `radtest ...` -> `Access-Accept`.

Impacto:
- Mejora de seguridad en autenticación cautiva.
- El usuario final recibe una pantalla explícita de éxito al completar login.
- Se mantiene autenticación contra RDS sin regresión funcional.

Estado:
- `validado`.

---

### Etapa 15 — Reautenticación obligatoria al reconectar a la red

Cambio:
- Se ajustó Forti para no conservar autenticación al reconectar:
  - `user/setting.auth-keepalive = disable`
  - `user/setting.auth-src-mac = disable`
  - `user/setting.auth-timeout = 1`
  - `user/setting.auth-timeout-type = hard-timeout`
- Se reforzó además en global:
  - `system/global.auth-keepalive = disable`

Evidencia:
- API Forti `PUT /cmdb/user/setting` -> `status=success`.
- API Forti `PUT /cmdb/system/global` -> `status=success`.
- Verificación de lectura posterior:
  - `auth-src-mac=disable`
  - `auth-timeout=1`
  - `auth-timeout-type=hard-timeout`
  - `auth-keepalive=disable` (global).

Impacto:
- Cuando un usuario se desconecta y vuelve a conectarse, el portal solicita autenticación nuevamente.
- Se elimina persistencia cómoda de sesión; comportamiento más estricto de seguridad.

Estado:
- `aplicado`.
- `validado` por confirmación de parámetros en Forti API.

---

### Etapa 16 — Respaldo integral previo a trabajo de frontend

Cambio:
- Se creó respaldo timestampado en:
  - `_respaldos/20260517_202637/`
- Respaldo local comprimido:
  - `_respaldos/20260517_202637/proyecto_local.zip`
  - Incluye backend, frontend y documentos maestros (`BITACORA` + `PROMPT_MAESTRO`), excluyendo artefactos pesados de build (`node_modules`, `.next`, `.venv`).
- Respaldo remoto descargado:
  - `_respaldos/20260517_202637/remote_backend_forti.tgz`
  - Incluye snapshot de backend `.env.local`, configuración `FreeRADIUS` (`clients.conf`, `sql`, `queries.conf`, `sites-enabled/default`) y snapshot JSON del estado Forti (user setting/global, RADIUS/group, interfaces cautivas, policies 5/6/7).

Evidencia:
- Artefactos creados con tamaño no cero:
  - `proyecto_local.zip` (134136 bytes)
  - `remote_backend_forti.tgz` (33854 bytes)

Impacto:
- Se dispone de punto de restauración antes de iniciar cambios de frontend.
- Permite rollback rápido de estado funcional de portal cautivo + RADIUS + backend.

Estado:
- `validado`.

---

### Etapa 17 — Corrección de bypass al cambiar de interfaz/puerto

Cambio:
- Se detectó causa de persistencia no deseada: en Forti estaba activo `auto-auth-extension-device`, lo que puede extender autenticación al moverse de interfaz.
- Se aplicó hardening adicional:
  - `system/global.auto-auth-extension-device = disable`
  - `system/global.auth-keepalive = disable` (reforzado)
  - `system/global.device-idle-timeout = 60`
- Se endurecieron políticas cautivas existentes (`policyid` `5`, `6`, `7`):
  - `fsso = disable`
  - `wsso = disable`
  - `rsso = disable`
  - `captive-portal-exempt = disable`
  - `radius-mac-auth-bypass = disable`
- Se cerró vector de bypass por puertos fuera de alcance anterior:
  - `lan4` y `lan5` pasaron a `security-mode = captive-portal` con grupo `RDS_CAPTIVE_GROUP`.
  - Se crearon políticas de salida cautivas:
    - `LAN4-TO-ISP`
    - `LAN5-TO-ISP`
  - Ambas con redirección de éxito a `https://34.192.212.126:8000/conexion-exitosa`.

Evidencia:
- Todas las operaciones API Forti devolvieron `status=success` y `http_status=200`.
- Verificación posterior muestra:
  - `auto-auth-extension-device=disable`
  - políticas cautivas con `fsso/wsso/rsso=disable`
  - `lan4/lan5` en modo cautivo
  - presencia de nuevas políticas `LAN4-TO-ISP` y `LAN5-TO-ISP`.

Impacto:
- Se elimina el comportamiento donde un equipo mantenía internet al cambiar de interfaz sin nuevo portal.
- Cobertura cautiva consistente en `lan`, `lan2`, `lan3`, `lan4`, `lan5`.

Estado:
- `aplicado`.
- `validado` por lectura de estado vía API.

---

### Etapa 18 — Corrección de reporte de interfaz stale en dashboard

Cambio:
- Se identificó que el dashboard podía mostrar una interfaz antigua para un mismo cliente por combinación de:
  - registros `device-monitor` stale (`last_seen` alto),
  - deduplicación en frontend que conservaba la primera coincidencia (`IP|MAC`) en lugar de la más reciente.
- Corrección en backend:
  - Se filtran entradas `device-monitor` con `last_seen > 90s`.
  - Se expone `lastSeenSeconds` en `connectedClientDetails`.
- Corrección en frontend:
  - Se ajustó deduplicación para elegir el mejor registro por identidad:
    - prioriza `Device Monitor` fresco,
    - luego mayor `expiresAt` DHCP,
    - evita fijar interfaz antigua por orden de render.
- Se desplegó fix backend a EC2 y se reinició `fortilink-backend`.

Evidencia:
- Backend `GET /api/fortigate/interfaces` tras despliegue:
  - `status 200`.
  - ya no devuelve host Windows stale en `lan2`; solo dispositivos con `lastSeenSeconds` reciente.
- Servicio backend reiniciado y activo:
  - `systemctl is-active fortilink-backend` -> `active`.

Impacto:
- La vista “Detalle de Clientes LAN” refleja mejor la interfaz real actual.
- Se reduce significativamente el falso positivo de “cliente pegado” a interfaz antigua.

Estado:
- `aplicado`.
- `validado` (backend en producción actualizado).

---

### Etapa 19 — Corrección de cliente en LAN5 no reflejado en tabla detalle

Cambio:
- Se detectó que un mismo cliente con leases DHCP en múltiples interfaces (por cambios de puerto recientes) podía quedar mal consolidado.
- Ajuste en backend (`/api/fortigate/interfaces`):
  - cuando existe `device-monitor`, ahora se agrega DHCP faltante sin ocultar interfaces,
  - y se elige **globalmente** la lease DHCP más reciente por identidad (host o `mac|ip`) para evitar duplicados cruzados.
- Resultado: el cliente se asigna a la interfaz más reciente (ejemplo: `lan5`) y no queda repetido en `lan2/lan4`.

Evidencia:
- Verificación en backend tras despliegue:
  - `lan5 clients = 1` con `NOTDELL190875` (`192.168.50.11`, `leased`).
  - `lan2 clients = 0`, `lan4 clients = 0`.
  - `lan3` mantiene su cliente real (`Switch`).
- Servicio backend reiniciado correctamente:
  - `fortilink-backend` en estado `active`.

Impacto:
- La segunda tabla (“Detalle de Clientes LAN”) ya refleja correctamente al equipo conectado en `lan5`.
- Se elimina ruido de clientes duplicados por leases antiguas.

Estado:
- `aplicado`.
- `validado`.

---

### Etapa 20 — Ranking de sitios por usuario (nombres reales + UI legible)

Cambio:
- Parser syslog: campo FortiGate `dstname` (prioridad sobre `hostname`/`url`) → columna `traffic_sessions.domain`.
- Script `scripts/backfill_domain_from_raw.py` para rellenar dominios históricos desde `raw_log` (~13.5k filas).
- API `GET /api/analytics/sites-ranking?days=&limit=&per_user=` — agrupa por usuario y sitio; excluye `AUTH`, DNS (`service` DNS / puerto 53) e IPs.
- Frontend: panel **Sitios más visitados por usuario** (tarjetas + barras de % por sitio, sin gráfico de IPs).
- Depuración producción: eliminar copias erróneas en `app/routers/` y scripts de diagnóstico temporales en EC2 backend.

Evidencia:
- Muestra HTTPS en log: `dstname="beacons.gcp.gvt2.com"` con `user="cri.tapiaa@duocuc"`.
- API 7 días (post-filtro DNS): sitios `th.bing.com`, `chromewebstore.googleapis.com`, `assets.msn.com`, etc.
- Backfill: `Listo. Filas actualizadas: 13490`.

Impacto:
- El dashboard muestra **nombres de sitio** interpretables, no `ip:x.x.x.x`.
- Tráfico DNS/resolver ya no domina el ranking del usuario.

Estado:
- `aplicado`.
- `validado` (API y UI en producción).

Limpieza EC2 backend (ejecutar por SSH cuando haya conectividad):

```bash
rm -f ~/FortiLink-Dash/FortiLink-Dash-Backend/app/routers/fortigate_syslog_parser.py
rm -f ~/FortiLink-Dash/FortiLink-Dash-Backend/scripts/{quick_domain_count,debug_dstname,check_domains_sample}.py
sudo systemctl restart fortilink-backend
```

Respaldo GitHub:
- Commit `63dc565` en `main` — https://github.com/critapiaa-beep/DreamTeam
- Tag `backup-prod-20260519-analytics`

---

## Errores/incidencias relevantes y resolución

| Incidencia | Diagnóstico | Estado | Resolución |
|---|---|---|---|
| `sin conexión` en dashboard AWS | Ruta Forti no operativa por puerto usado | ✅ | Migración de backend a `443` |
| API trusthost insuficiente | Origen backend AWS no autorizado | ✅ | `trusthost` + `local-in-policy` |
| Timeout a `8443` desde AWS | Tráfico no llega al Forti (`0 packets`) | 🟡 | Mantener `443`; probar `9443->8443` |
| Dudas de CGNAT | WAN e IP pública iguales | ✅ | CGNAT descartado |
| Configuración rsyslog inestable | Mezcla de sintaxis/directivas | 🟡 | Base corregida; pendiente validación TLS final |

---

## Configuración operativa de referencia (vigente)

### Forti / red
- WAN pública: `186.78.98.200`
- DDNS: `fortidream.fortiddns.com`
- LAN Forti: `192.168.1.101`

### AWS
- Backend EC2: `34.192.212.126`
- Frontend EC2: `54.243.81.170`
- Syslog EC2: `52.4.87.6` (`/var/log/fortigate/fortigate.log`, `fortilink-ingest.timer`)

### Backend (efectivo)
- `FORTIGATE_HOST=fortidream.fortiddns.com:443`
- `FORTIGATE_VDOM=root`
- `FORTIGATE_VERIFY_SSL=false`
- `FORTIGATE_TOKEN_IN_QUERY=false`
- `FORTIGATE_MIN_TLS=1.2`
- `FORTIGATE_TLS_PIN_SHA256` configurado

---

## Próximos pasos priorizados

1. Mantener operación estable por `443` (ya en producción de pruebas).
2. Validar si `8443` está filtrado probando publicación `9443->8443`.
3. Cerrar validación de syslog TLS end-to-end.
4. Rotar tokens/credenciales usados durante troubleshooting.
5. Ajustar endurecimiento final:
   - CORS definitivo.
   - Política de acceso a endpoints críticos.
   - Revisión de SSL verify para producción final.

---

## Historial de actualización de esta bitácora

- `2026-05-17 17:52` — Creación inicial de la bitácora.
- `2026-05-17 17:58` — Reestructuración completa para cubrir el historial desde inicio del proyecto hasta el estado actual.
- `2026-05-17 18:00` — Se definió política de actualización en tiempo real y sincronización obligatoria con el prompt maestro.
- `2026-05-17 18:53` — Se agregó remediación completa de acceso RDS (SG ingress/egress) y validación SQL desde backend.
- `2026-05-17 19:13` — Se añadieron columnas `User` y `Password` en `security_events` y se validó el nuevo esquema.
- `2026-05-17 19:21` — Se insertó el usuario solicitado en `security_events` y se verificó por consulta SQL.
- `2026-05-17 19:49` — Se activó portal cautivo Forti y autenticación RADIUS enlazada a RDS (`User`/`Password`) con validación `Access-Accept`.
- `2026-05-17 20:07` — Se aplicó hardening del portal cautivo y se habilitó pantalla de conexión exitosa post-login.
- `2026-05-17 20:19` — Se forzó reautenticación al reconectar (sin keepalive, sin persistencia por MAC, timeout duro de 1 min).
- `2026-05-17 20:28` — Se generó respaldo integral local+remoto previo al inicio de cambios de frontend.
- `2026-05-17 20:36` — Se corrigió bypass por cambio de interfaz: auto-auth extension desactivado, SSO desactivado en políticas cautivas y `lan4/lan5` incorporadas al portal.
- `2026-05-17 20:54` — Se corrigió reporte stale de interfaz en dashboard (filtro `last_seen` + deduplicación mejorada por identidad).
- `2026-05-17 21:15` — Se corrigió consolidación DHCP multi-interfaz; cliente activo queda reflejado en `lan5` sin duplicados en puertos anteriores.
- `2026-05-17 21:25` — Se implementó menú lateral en frontend con `Dashboard` y `Configuración` + submenús `Usuarios Dashboard` y `Usuarios de red`.
- `2026-05-17 21:34` — Se publicaron cambios frontend en producción (`54.243.81.170`), build OK y reinicio de `fortilink-frontend.service` exitoso.
- `2026-05-17 21:39` — Se ajustó frontend a criterio final: dashboard con estructura anterior intacta y subrutas de configuración en blanco (`usuarios-dashboard`, `usuarios-red`), desplegado en producción.
- `2026-05-17 21:44` — Se dejó `Configuración` como menú plegable tipo combobox en sidebar y se desplegó en producción.
- `2026-05-17 21:47` — Se habilitó colapso completo del sidebar (izquierda↔derecha) controlado por botón "Menu"; desplegado en producción.
- `2026-05-17 22:20` — Se modernizó sidebar colapsado con iconos significativos (Menu/Dashboard/Configuración) + tooltips, desplegado en producción.
- `2026-05-17 22:25` — Se eliminó host/puerto en cabecera del dashboard y se dejó solo indicador `Online/Offline`; desplegado en producción.
- `2026-05-17 22:29` — Se configuró sidebar contraído por defecto al entrar al dashboard desde "Acceder al Panel"; desplegado en producción.
- `2026-05-17 22:48` — Se insertó usuario en `logs_seguridad.users`: `ID=1`, `Username=cri.tapiaa@duocuc`, `Password=Duoc.2026`, `Departamento=Desarrollo`, `Cargo=Devops` (validado con `SELECT`).
- `2026-05-17 22:39` — Se creó tabla `logs_seguridad.users` en RDS con campos `ID`, `Username`, `Password`, `Departamento`, `Cargo` y validación de esquema (`DESCRIBE`).
- `2026-05-17 22:56` — Se vinculó RADIUS a `logs_seguridad.users` (vista `radcheck`) y se ajustó política de realm para aceptar `@duocuc`; validación final `radtest` con `Access-Accept`.
- `2026-05-17 23:37` — Se implementó backend para gestión de usuarios de red: endpoints `GET/POST/PUT/DELETE /api/users` y `POST /api/users/import-csv`, conectados a `logs_seguridad.users` vía variables `DB_*`.
- `2026-05-17 23:38` — Se implementó frontend en `Usuarios de red` con UI moderna para alta manual, búsqueda por `username`, edición inline, eliminación e importación CSV masiva.
- `2026-05-17 23:39` — Despliegue a producción completado: backend (`34.192.212.126`) y frontend (`54.243.81.170`) reiniciados; validación OK de `https://127.0.0.1:8000/api/users` y `http://127.0.0.1:3000/api/users` devolviendo datos reales de RDS.
- `2026-05-17 23:50` — En `Usuarios de red` se agregó botón `Descargar formato` junto a `Importar CSV`, generando plantilla Excel (`formato_usuarios_red.xls`) con cabeceras y fila ejemplo para carga masiva.
- `2026-05-17 23:50` — En la tabla de usuarios se ocultó visualmente el campo `Password` (enmascarado como `********`) para proteger credenciales en pantalla.
- `2026-05-18 00:00` — Se reemplazó la plantilla generada por la plantilla oficial indicada por el usuario (`formato_usuarios_red.xlt`), publicada en `FortiLink-Dash-Frontend/public/formato_usuarios_red.xlt` y vinculada al botón `Descargar formato`.
- `2026-05-18 00:10` — Se ejecutó depuración en la nube eliminando artefactos no esenciales en EC2 backend/frontend (backups temporales `.bak`, duplicados fuera de estructura, logs y `FortiLink-Dash-Frontend-upload.tar.gz`), manteniendo intacto el runtime real.
- `2026-05-18 00:10` — Se validó operación posterior a depuración: `fortilink-backend` y `fortilink-frontend` activos, API `/api/users` funcional y plantilla `/formato_usuarios_red.xlt` con `HTTP 200`.
- `2026-05-18 00:10` — Se generó respaldo de versión en GitHub: commit `351da85` en `main` y tag `backup-prod-20260518-0010` publicado en `origin`.
- `2026-05-18 20:22` — Se validó mapa SQL real de ingreso/validación de usuarios en RDS: `DESCRIBE users` confirmó campos `ID`, `Username`, `Password`, `Departamento`, `Cargo`; `SHOW CREATE VIEW radcheck` confirmó mapeo a RADIUS con `attribute='Cleartext-Password'`, `value=users.Password` y `op=':='`.
- `2026-05-18 21:01` — Se realizó mapeo integral de `logs_seguridad` para normalización/extracción: inventario de tablas (`users`, `security_events`, `radcheck` y auxiliares RADIUS), análisis de índices/llaves, identificación de brechas de normalización (duplicidad de credenciales y ausencia de FK) y propuesta de modelo objetivo con consultas base de extracción.
- `2026-05-18 23:05` — Analytics implementado en producción: tablas RDS `traffic_sessions`, `services_catalog`, `domains_catalog`, `ingest_cursor`; API `/api/analytics/*`; parser syslog en EC2 `52.4.87.6` con timer `fortilink-ingest.timer` (cada 1 min); ingest inicial ~74.7k sesiones desde `/var/log/fortigate/fortigate.log`.
- `2026-05-18 23:06` — Frontend: nueva ruta `/dashboard/analytics` (dona servicios, barras destinos, línea banda ancha, treemap usuarios/sitios) con enlace **Analytics** en sidebar; build y reinicio `fortilink-frontend` OK.
- `2026-05-19 03:37` — Subsanación hallazgos auditoría: `EnvironmentFile` en `fortilink-backend.service`; FortiGate syslog migrado a `52.4.87.6:6514` (mode reliable, enc-algorithm high) vía API; rsyslog TLS unificado a `fortigate.log`; eliminado directorio `%HOSTNAME%`; NGINX HTTPS :443 en frontend con cert firmado por CA interna; guía IPsec en `docs/GUIA_IPSEC_FORTIGATE_AWS.md`.
- `2026-05-19` — **Alcance:** VPN/IPsec FortiGate↔AWS declarada **fuera de alcance** (sin IP pública estable ni licencia VPN en FortiGate). Integración vigente: API HTTPS, syslog→RDS, RADIUS→RDS. Ver `docs/GUIA_IPSEC_FORTIGATE_AWS.md` sección «Decisión del equipo».
- `2026-05-19` — Políticas FortiGate 5/6/7 (lan/lan2/lan3→wan1): `logtraffic=all` y `logtraffic-start=enable` para registrar tráfico **forward** con usuario en syslog/RDS. Guía: `docs/GUIA_TRAFICO_FORWARD_CON_USUARIO.md`.
- `2026-05-19` — Ranking sitios por usuario: parser `dstname`, backfill dominios, API `/api/analytics/sites-ranking`, UI tarjetas en `/dashboard/analytics`; manual y prompt actualizados; respaldo GitHub en `main`.
- `2026-05-22` — **Lab v2 cerrado en VMs:** réplica syslog AWS en `.111`; dump RDS restaurado en MariaDB `.112`; integración backend/frontend; FreeRADIUS en `.110` con filtro realm `@duocuc`; FortiGate lab apunta syslog/RADIUS a IPs locales. Documentación: `LAB_V2.md`, scripts `deploy/local/*`. **Pendiente subida a producción** (trabajo separado de AWS).
- `2026-06-02` — **Auth dashboard lab:** JWT, `dashboard_users`, RBAC, permisos granulares (`permissions_json`), UI atribuciones por clic en usuario, WAN protegida, deploy `.109`/`.110`. Creado `PENDIENTES.md` con tareas abiertas (activo/inactivo, inicio, navegación, bloqueo equipos).
- `2026-06-03` — **AWS v3:** recreación mínima cuenta estudiante; backend `34.231.132.86` + RDS + syslog + frontend; Forti RADIUS/cautivo depurado (`auth-http-basic` off, `FL_RADIUS_CP`, fix `lan` hard-switch); documentos `CAPTIVE_RADIUS_MAP.md` y prompt maestro actualizados; **v3.0** propuesto para GitHub.
- `2026-06-01` — **Cisco Catalyst 2960 en lan5** documentado (foto + dash IOS 12.2); análisis Evaluación 3 (Ansible/pyATS/NETCONF pendientes); respaldo `_respaldos/20260601_rest_session/`; prompt maestro y `PENDIENTES` §8 actualizados.
- `2026-06-03` — RDS `bd-seguridad-proyecto` y EC2 v3 estaban **stopped**; arranque sin recrear; smoke AWS PASS; `AWS_V3_OPERACION.md` actualizado.

