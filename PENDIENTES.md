# Pendientes — FortiLink Dash

> **Última conexión documentada:** 2026-06-01 (inventario Cisco lan5 + respaldo)  
> **Entorno activo:** **solo AWS v3** (`AWS_V3_OPERACION.md`) — VMs lab apagadas  
> **Instrucción para el LLM:** Si el usuario pregunta por *pendientes* (global o por sección), leer este archivo y responder con lo que falta según la sección correspondiente. Actualizar este archivo al cerrar cada sesión.

---

## Resumen ejecutivo (última sesión)

| Prioridad | Tarea | Sección |
|-----------|-------|---------|
| 🔴 Alta | Activo / inactivo por usuario (red y/o dashboard unificado) | §1, §2 |
| 🔴 Alta | Ordenar pantalla de inicio post-login | §3 |
| 🔴 Alta | Reglas de navegación (rutas según permisos) | §3 |
| 🔴 Alta | Bloqueo de equipos en red por mal uso | §4 |
| 🟡 Media | Tag **v3.0.0** en GitHub (commits en `lab-v2`; tag opcional) | §7 |
| 🟢 Baja | Validar portal cautivo en todas las LANs tras fix `lan` | §5 |
| 🟡 Media | Estabilidad VM MariaDB `.112` al reiniciar | §6 |
| 🟡 Media | Evaluación 3: Ansible + pyATS + plan NETCONF (Cisco lan5) | §8 |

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

- [ ] **Activo / inactivo por usuario:** el dashboard ya tiene `is_active` en cuentas del panel; falta UX clara (toggle rápido en listado) y definir si aplica también a **usuarios de red** (§2).
- [ ] Impedir que el último administrador activo se desactive o pierda `dashboard_users:manage`.
- [ ] Sincronizar permisos en sesión sin re-login forzado (opcional: refresh token o aviso “permisos actualizados”).

---

## §2 — Usuarios de red (portal cautivo / RADIUS)

### Hecho

- CRUD `/api/users` sobre `logs_seguridad.users`.
- UI `/dashboard/configuracion/usuarios-red` (alta, edición, CSV).
- FreeRADIUS en `.110` → MariaDB `.112` (`radcheck`).

### Pendiente

- [ ] **Activo / inactivo por usuario de red:** agregar campo (p. ej. `is_active` o `estado`) en `users`, excluir inactivos de `radcheck`/RADIUS y mostrar toggle en la UI.
- [ ] Confirmar login captive portal con tráfico RADIUS real desde FortiGate (políticas `auth-path=enable`).
- [ ] Segundo usuario de prueba si hay varios PCs con credenciales distintas.

---

## §3 — Navegación e inicio del programa

### Hecho

- Post-login redirige a Analytics si el usuario tiene `analytics:view`, si no a Dashboard.
- Menú lateral filtrado por permisos (`hasPermission`); entradas **Analytics**, **SOC**, **FortiGate**, Configuración.
- `RouteGuard` en páginas sensibles (incl. módulo `/dashboard/soc/*`).

### Pendiente

- [ ] **Ordenar el inicio del programa:** definir orden fijo del menú y landing por rol (p. ej. Administrador → Analytics; Supervisor → Analytics; Usuario → Dashboard solo lectura).
- [ ] **Reglas de navegación:** documentar y codificar matriz ruta ↔ permiso; bloquear acceso directo por URL (middleware + backend); redirigir a home permitido si falta permiso.
- [ ] Unificar `home-route.ts` y middleware con la misma fuente de permisos efectivos.

---

## §4 — Bloqueo de equipos en la red (mal uso)

### Hecho (2026-06-03 — vía módulo SOC)

- API bloqueo IP/URL: `POST/DELETE /api/soc/blocks/ips|urls` (grupo `SOC_BLOCKLIST`, política 99).
- UI: `/dashboard/soc/blocks` (tabs IP y URL) en AWS `32.192.129.186:3000`.
- Smoke: bloqueo/desbloqueo IP de prueba RFC5737 OK desde PC.

### Pendiente

- [ ] **Diseño:** criterios de mal uso automatizados (consumo, sitios, intentos fallidos, horario).
- [ ] Bloqueo por **MAC/usuario** de portal cautivo (no solo IP en Forti).
- [ ] **Persistencia:** registro en BD (`blocked_devices` o similar) + auditoría en panel.
- [ ] Acceso desde **analytics** (bloquear desde ranking dominio/usuario).
- [ ] Integración FortiGate **lab** (`192.168.1.101`) si se reencenden VMs.

---

## §5 — Portal cautivo / FortiGate

### Hecho (2026-06-03)

- RADIUS AWS: `RDS_RADIUS` → `34.231.132.86`; `diagnose test authserver` OK.
- Grupo `FL_RADIUS_CP`; `auth-http-basic=disable` (sin popup navegador).
- Scripts: `map_captive_radius_full.py`, `depurate_captive_portal_radius.py`, `fix_lan_captive_hard_switch_lab.py`.
- Doc: `deploy/aws-backup/CAPTIVE_RADIUS_MAP.md`.
- Fix interfaz **`lan`** (hard-switch): quitar HTTP/HTTPS de `allowaccess`; política 3 sin `lan`.

### Pendiente

- [ ] Confirmar login cautivo en **todas** las LANs (`lan`, lan2–lan5) desde PC real.
- [ ] Mantener FreeRADIUS SQL module completo tras `integrate-lab.sh` (no sobrescribir queries en lab local).

---

## §6 — Lab v2 (infraestructura)

### Hecho

- Deploy `deploy-lab-from-github.ps1`.
- `finish-dashboard-auth-lab.ps1` + `migrate_permissions_column.py`.
- WAN protegida en dashboard (no apagar interfaz crítica).

### Pendiente

- [ ] MariaDB `.112`: arranque automático fiable (`systemctl enable mariadb`).
- [ ] Commit/push rama `lab-v2` con módulo auth completo.
- [ ] Actualizar `LAB_STACK.md` con auth y permisos granulares.

---

## §7 — Producción AWS / release v3.0

### Hecho (2026-06-03)

- AWS **cuenta estudiante** recreada (no es la cuenta `34.192.x`).
- Mismo producto que lab v2 desplegado en IPs nuevas (ver `PROMPT_RECREACION_MINIMO.md`).
- Commits en `lab-v2` pusheados (SOC backend, UI SOC, scripts deploy/smoke, fix sesión frontend).
- Frontend/backend SOC desplegados en EC2 v3; pruebas smoke/full OK.

### Pendiente

- [ ] **Tag `v3.0.0`** (opcional) sobre `lab-v2` actual.
- [ ] Actualizar `LAB_V2.md` → nota “superseded by v3 AWS” o fusionar en README.
- [ ] Producción histórica `34.192.x`: sin cambios salvo emergencia.
- [ ] P1 históricos (cuenta vieja): puerto `8443` desde EC2 antiguo, syslog TLS, rotación tokens.

---

## §8 — Evaluación 3 (automatización / rúbrica académica)

### Hecho (laboratorio físico)

- Switch **Cisco Catalyst 2960** conectado al puerto Forti **`lan5`** (`192.168.50.99/24`).
- FortiLink Dash detecta el equipo como `Switch` con **IOS 12.2(35)SE5** (tabla clientes LAN / `device-monitor`).
- Prototipo Forti + AWS + Linux + red física documentado en bitácora y prompt maestro.

### Pendiente

- [ ] Registrar **IP de gestión SSH** del 2960 en `192.168.50.0/24`.
- [ ] Crear `automation/ansible/` (inventario `cisco-lan5`, playbook `ios_facts` / `show vlan brief`).
- [ ] Crear `automation/pyats/` (testbed + test conectividad SSH).
- [ ] Plan **NETCONF** (recurso IOS-XE/CML o justificación docente; 2960 no soporta NETCONF nativo).
- [ ] Informe académico: diagrama lan5 + capturas dash + evidencias playbooks.
- [ ] (Opcional) UI «Red Cisco» o agente local que reporte al backend.

---

## Historial de actualización

| Fecha | Notas |
|-------|--------|
| 2026-06-01 | Cisco 2960 lan5 inventariado; respaldo `_respaldos/20260601_rest_session/`; §8 Eval 3 creado. |
| 2026-06-03 | SOC API+UI; compliance 100%; deploy frontend; fix sesión; Git lab-v2; prompt/bitácora actualizados. |
| 2026-06-02 | Creado archivo. Auth RBAC lab desplegado. Pendientes: activo/inactivo, inicio, reglas navegación, bloqueo equipos. |
| 2026-05-22 | Lab v2 stack cerrado (referencia en BITACORA). |
