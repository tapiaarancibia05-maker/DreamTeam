# Pendientes — FortiLink Dash

> **Última conexión documentada:** 2026-06-11 (Cisco AWS vía Forti + paneles clientes LAN + dedup lan5)  
> **Entorno activo:** **solo AWS v3** — despliegue y pruebas en nube (ver `AWS_V3_OPERACION.md` § flujo)  
> **Instrucción para el LLM:** Si el usuario pregunta por *pendientes* (global o por sección), leer este archivo y responder con lo que falta según la sección correspondiente. Actualizar este archivo al cerrar cada sesión.

---

## Resumen ejecutivo (última sesión)

| Prioridad | Tarea | Sección |
|-----------|-------|---------|
| ~~Alta~~ | ~~Activo / inactivo Sprint 1 (desplegado en AWS)~~ | §1, §2 |
| ~~🔴 Alta~~ | ~~Ordenar pantalla de inicio post-login~~ | §3 ✅ 2026-06-03 |
| ~~🔴 Alta~~ | ~~Reglas de navegación (rutas según permisos)~~ | §3 ✅ 2026-06-03 |
| ~~🔴 Alta~~ | ~~Bloqueo equipos mal uso (núcleo Sprint 3)~~ | §4 ✅ 2026-06-03 |
| ~~🟡 Media~~ | ~~Tag **v3.0.0** en GitHub~~ → `f0da289` (2026-06-03) | §7 ✅ |
| 🟡 Media | Validar portal cautivo en todas las LANs (prueba física PC; API OK) | §5 |
| ~~🟡 Media~~ | ~~MariaDB `.112` autostart + LAB_STACK auth~~ | §6 ✅ doc/script |
| ~~🟡 Media~~ | ~~Eval 3: Ansible + pyATS + plan NETCONF~~ | §8 ✅ repo |
| 🟢 Baja | Informe técnico PDF entrega final (borrador en `docs/documentacion-tecnica/`) | §8 |

**Hecho recientemente (no en tabla alta):** Panel Cisco `/dashboard/cisco` online desde AWS (salto SSH Forti + CPE forward 22), `lanClients` enriquecidos (MAC/hostname/IP), `directLanClients` en Forti sin duplicar PCs de lan5, deploy AWS v3 (2026-06-11). Antes: SOC MAC 6.2, comentarios bloqueos, FP4-LAN, §9 borrador (2026-06-06).

| ~~🟡 Media~~ | ~~Cisco panel online desde AWS~~ → validado SW-LAN5 vía Forti jump | `docs/CISCO_AWS_FORTI_JUMP.md` ✅ 2026-06-11 |
| 🔴 Alta | **Alertas de violación de seguridad de red** (detección + panel + acciones) | §9 |
| 🟡 Media | Reglas automáticas mal uso (umbrales) — base para alertas | §4, §9 |

---

## §1 — Usuarios del dashboard (panel web)

### Hecho (2026-06-01 / 2026-06-02)

- Login JWT (`/api/auth/login`, `/api/auth/me`).
- Tabla `dashboard_users` + seed admin.
- RBAC por rol y permisos personalizados (`permissions_json`).
- CRUD administrador en `/dashboard/configuracion/usuarios-dashboard`.
- Panel **Atribuciones**: clic en nombre → permisos marcados; lápiz → editar.
- Desplegado en lab `.109` / `.110`.

### Pendiente

- [x] **Activo / inactivo por usuario (panel):** toggle en tabla + `PUT { is_active }` (2026-06-03 Sprint 1).
- [x] Impedir que el **último administrador activo** pierda gestión (`_guard_last_dashboard_manager` en backend).
- [x] Desplegar frontend AWS con toggles Sprint 1 (`deploy-frontend-aws.ps1`, 2026-06-03).
- [ ] Sincronizar permisos en sesión sin re-login forzado (opcional: refresh token o aviso “permisos actualizados”).

---

## §2 — Usuarios de red (portal cautivo / RADIUS)

### Hecho

- CRUD `/api/users` sobre `logs_seguridad.users`.
- UI `/dashboard/configuracion/usuarios-red` (alta, edición, CSV).
- FreeRADIUS en `.110` → MariaDB `.112` (`radcheck`).

### Pendiente

- [x] **Activo / inactivo por usuario de red:** columna `users.is_active`, vista `radcheck` filtrada, toggle UI, migración RDS AWS ejecutada (Sprint 1).
- [ ] Confirmar login captive portal con tráfico RADIUS real desde FortiGate (políticas `auth-path=enable`).
- [ ] Segundo usuario de prueba si hay varios PCs con credenciales distintas.

---

## §3 — Navegación e inicio del programa ✅ (Sprint 2, 2026-06-03)

### Hecho

- Fuente única `route-permissions.ts`: `ROUTE_ACCESS_RULES`, `NAV_MENU_ITEMS`, `homeRouteForUser`, `canAccessPath`.
- Landing: Analytics → SOC → FortiGate según permisos; login respeta `?next=` solo si `canAccessPath`.
- Menú lateral con orden fijo (`visibleNavItems`); `home-route.ts` reexporta la misma lógica.
- Middleware (`fortilink_perms` / `fortilink_home` en cookies) + `DashboardAccessGuard` + `RouteGuard` en `/dashboard` y SOC.
- Matriz documentada en `docs/NAVIGATION_PERMISSIONS.md`.

### Pendiente

- (ninguno en §3)

---

## §4 — Bloqueo de equipos en la red (mal uso) ✅ núcleo Sprint 3 (2026-06-03)

### Hecho

- API IP/URL/MAC + `POST /api/soc/blocks/enforce` (usuario cautivo → `users.is_active=0` + IP si hay en analytics).
- Tabla `blocked_devices` + `GET /api/soc/blocks/audit` + migración `migrate_blocked_devices.py`.
- UI SOC: tabs MAC y Auditoría; Analytics: botones bloquear sitio/usuario (`soc:action`).
- Diseño criterios: `docs/MISUSE_BLOCKING.md` (reglas automáticas = futuro).

### Pendiente

- [ ] Reglas **automáticas** (umbrales bandwidth, RADIUS fallidos, horario) — ver también **§9 alertas**.
- [ ] Integración FortiGate **lab** (`192.168.1.101`) si se reencenden VMs.
- [ ] Desbloqueo usuario cautivo desde auditoría (UI liberar + `reactivate`).

---

## §5 — Portal cautivo / FortiGate

### Hecho (2026-06-03)

- RADIUS AWS: `RDS_RADIUS` → `34.231.132.86`; `diagnose test authserver` OK.
- Grupo `FL_RADIUS_CP`; `auth-http-basic=disable` (sin popup navegador).
- Scripts: `map_captive_radius_full.py`, `depurate_captive_portal_radius.py`, `fix_lan_captive_hard_switch_lab.py`.
- Doc: `deploy/aws-backup/CAPTIVE_RADIUS_MAP.md`.
- Fix interfaz **`lan`** (hard-switch): quitar HTTP/HTTPS de `allowaccess`; política 3 sin `lan`.

### Pendiente

- [ ] Confirmar login cautivo en **todas** las LANs (`lan`, lan2–lan5) desde PC real (checklist `deploy/aws-backup/CAPTIVE_LAN_CHECKLIST.md`).
- [x] Script verificación API: `verify_captive_all_lans.py` + doc checklist §5.
- [ ] Mantener FreeRADIUS SQL module completo tras `integrate-lab.sh` (no sobrescribir queries en lab local).

---

## §6 — Lab v2 (infraestructura)

### Hecho

- Deploy `deploy-lab-from-github.ps1`.
- `finish-dashboard-auth-lab.ps1` + `migrate_permissions_column.py`.
- WAN protegida en dashboard (no apagar interfaz crítica).

### Pendiente

- [x] Script `deploy/local/setup-mariadb-autostart.sh` (ejecutar en VM `.112` al encender lab).
- [x] Commit/push rama `lab-v2` con módulo auth completo (en remoto; seguir pusheando hitos).
- [x] `LAB_STACK.md` actualizado (auth RBAC, MariaDB, FreeRADIUS notes).

---

## §7 — Producción AWS / release v3.0

### Hecho (2026-06-03)

- AWS **cuenta estudiante** recreada (no es la cuenta `34.192.x`).
- Mismo producto que lab v2 desplegado en IPs nuevas (ver `PROMPT_RECREACION_MINIMO.md`).
- Commits en `lab-v2` pusheados (SOC backend, UI SOC, scripts deploy/smoke, fix sesión frontend).
- Frontend/backend SOC desplegados en EC2 v3; pruebas smoke/full OK.

### Pendiente

- [x] **Tag `v3.0.0`** en remoto → commit `f0da289` (actualizado desde tag 2-jun; force-push tag).
- [x] `LAB_V2.md` + `RELEASE_v3.0.0.md` — nota superseded AWS v3.
- [ ] Producción histórica `34.192.x`: sin cambios salvo emergencia.
- [ ] P1 históricos (cuenta vieja): puerto `8443` desde EC2 antiguo, syslog TLS, rotación tokens.

---

## §8 — Evaluación 3 (automatización / rúbrica académica)

### Hecho (laboratorio físico)

- Switch **Cisco Catalyst 2960** conectado al puerto Forti **`lan5`** (`192.168.50.99/24`).
- FortiLink Dash detecta el equipo como `Switch` con **IOS 12.2(35)SE5** (tabla clientes LAN / `device-monitor`).
- Prototipo Forti + AWS + Linux + red física documentado en bitácora y prompt maestro.

### Pendiente

- [x] IP gestión `192.168.50.10`, usuario `fortilink`, baseline Telnet aplicado (`apply_lan5_baseline.py`).
- [x] `automation/ansible/` — inventario `cisco_lan5`, playbook `ios_facts.yml`.
- [x] `automation/pyats/` — `testbed.yaml`, `test_connectivity.py`.
- [x] Plan **NETCONF** — `docs/EVALUACION3_AUTOMATION.md` (justificación 2960 + alternativas).
- [x] Automatización Telnet desde PC (`apply_lan5_baseline.py`, `gather_lan5_show.py`).
- [ ] Instalar Ansible y ejecutar `ios_facts.yml` (opcional; evidencia ya con scripts Python).
- [ ] Guardar capturas en informe PDF.
- [ ] Informe académico entrega final: exportar PDF desde `docs/documentacion-tecnica/` + capturas y evidencias Ansible.
- [x] Borrador informe técnico en GitHub (`docs/documentacion-tecnica/` Partes I–III).
- [x] UI «Red Cisco» en `/dashboard/cisco` (backend AWS vía salto Forti; 2026-06-11).

---

## §9 — Alertas de violación de seguridad de red

> Objetivo: avisar en el panel (y opcionalmente registrar en BD) cuando se detecte conducta o evento que **viole políticas de seguridad** del laboratorio, con enlace a bloqueo SOC o revisión por el operador.

### Contexto (ya existe en el producto)

- Syslog Forti → ingesta → `traffic_sessions` / analytics.
- SOC: compliance baseline, bloqueos IP/URL/MAC, auditoría `blocked_devices`.
- Criterios de mal uso documentados en `docs/MISUSE_BLOCKING.md` (varios marcados *futuro*).

### Pendiente — diseño y datos

- [x] Documento de alcance: `docs/NETWORK_SECURITY_ALERTS.md` (tipos de alerta, severidad, umbrales, fuentes).
- [ ] Catálogo de **violaciones** alineado al informe/rúbrica, por ejemplo:
  - Tráfico a dominio/IP en lista de bloqueo o categoría prohibida (UTM/webfilter si aplica).
  - Picos de sesiones o bytes por usuario (`traffic_sessions`).
  - Intentos RADIUS fallidos repetidos (`user_auth_events` / syslog).
  - Acceso fuera de horario laboratorio (ventana configurable).
  - Dispositivo nuevo o MAC no vista en VLAN cautiva.
  - Incumplimiento baseline SOC (regresión FP0–FP4) como alerta **infra**, no solo barra de compliance.
- [ ] Tabla RDS propuesta: `security_alerts` (id, tipo, severidad, user_label, ip, mac, detail, source, status `open|acked|resolved`, created_at, resolved_by).
- [ ] Job backend periódico `evaluate_security_alerts.py` (cron en EC2 o timer systemd) que evalúe reglas y inserte alertas sin duplicar spam (dedup por ventana de tiempo).

### Pendiente — API backend

- [ ] `GET /api/soc/alerts` — listado filtrable (estado, severidad, desde/hasta).
- [ ] `GET /api/soc/alerts/summary` — contadores para badge en menú (abiertas / críticas).
- [ ] `PATCH /api/soc/alerts/{id}` — marcar reconocida/resuelta + nota.
- [ ] `POST /api/soc/alerts/{id}/enforce` — acción rápida: bloquear IP/URL/usuario vía flujo existente `blocks/enforce`.
- [ ] Permisos RBAC: `alerts:view`, `alerts:action` (o reutilizar `soc:view` / `soc:action` con sub-ruta documentada).

### Pendiente — frontend (AWS)

- [ ] Ruta `/dashboard/soc/alerts` (o pestaña **Alertas** dentro de SOC).
- [ ] Lista con filtros + detalle (usuario, IP, MAC, dominio, regla disparada).
- [ ] Badge en menú **SOC** con número de alertas abiertas.
- [ ] Acciones: reconocer, resolver, **bloquear** (si `soc:action`), enlace a Analytics/SOC bloqueos.
- [ ] (Opcional) toast o banner global al login si hay alertas críticas sin reconocer.

### Pendiente — integración Forti / operación

- [ ] Confirmar que syslog en `32.192.27.94` incluye eventos UTM/denied/traffic necesarios para reglas (muestreo `diagnose` / parser ingesta).
- [ ] Probar al menos **una regla end-to-end** en AWS (ej. N intentos RADIUS fallidos → alerta → bloqueo desde panel).
- [ ] Actualizar `MANUAL_USUARIO_FORTILINK_DASH.md` §7 SOC cuando exista la UI de alertas.

### Criterio de cierre (MVP)

1. Al menos **2 tipos de violación** generan filas en `security_alerts` de forma automática.
2. Operador con `soc:view` las ve en el panel; con `soc:action` puede bloquear o marcar resuelta.
3. Documentación y entrada en bitácora con evidencia (captura + SQL `SELECT COUNT(*) FROM security_alerts`).

---

## Historial de actualización

| Fecha | Notas |
|-------|--------|
| 2026-06-11 | Cisco panel AWS online (jump Forti); `lanClients` + `directLanClients`; dedup lan5; sync informes/manuales v1.2–v1.3. |
| 2026-06-06 | SOC: fix MAC 6.2, API `/blocks/macs`, comentarios IP/MAC, desbloqueo validado, FP4-LAN, deploy AWS, manual v1.2. |
| 2026-06-04 | Nueva **§9** — alertas de violación de seguridad de red (diseño, API, UI, MVP); enlace §4 reglas automáticas. |
| 2026-06-03 | Tag `v3.0.0` → `f0da289` en `origin/lab-v2` (release Sprints 1-3 + Eval 3). |
| 2026-06-03 | §6–§8: LAB_STACK/auth, RELEASE_v3, automation Ansible/pyATS, EVALUACION3 doc. |
| 2026-06-03 | Sprint 3 §4: blocked_devices, MAC, enforce usuario/URL, analytics bloqueo; §5 checklist cautivo. |
| 2026-06-03 | Sprint 2 §3 navegación RBAC; deploy frontend AWS. |
| 2026-06-03 | Sprint 1: activo/inactivo panel+red, último admin, migración `users.is_active` en RDS AWS. |
| 2026-06-03 | Informe técnico `docs/documentacion-tecnica/`; revisión pendientes; manuales en GitHub `755f632`. |
| 2026-06-01 | Cisco 2960 lan5 inventariado; respaldo `_respaldos/20260601_rest_session/`; §8 Eval 3 creado. |
| 2026-06-03 | SOC API+UI; compliance 100%; deploy frontend; fix sesión; Git lab-v2; prompt/bitácora actualizados. |
| 2026-06-02 | Creado archivo. Auth RBAC lab desplegado. Pendientes: activo/inactivo, inicio, reglas navegación, bloqueo equipos. |
| 2026-05-22 | Lab v2 stack cerrado (referencia en BITACORA). |
