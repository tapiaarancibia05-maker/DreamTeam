# Pendientes — FortiLink Dash

> **Última conexión documentada:** 2026-06-02  
> **Entorno activo:** Lab v2 (VMs `.109`–`.112`)  
> **Instrucción para el LLM:** Si el usuario pregunta por *pendientes* (global o por sección), leer este archivo y responder con lo que falta según la sección correspondiente. Actualizar este archivo al cerrar cada sesión.

---

## Resumen ejecutivo (última sesión)

| Prioridad | Tarea | Sección |
|-----------|-------|---------|
| 🔴 Alta | Activo / inactivo por usuario (red y/o dashboard unificado) | §1, §2 |
| 🔴 Alta | Ordenar pantalla de inicio post-login | §3 |
| 🔴 Alta | Reglas de navegación (rutas según permisos) | §3 |
| 🔴 Alta | Bloqueo de equipos en red por mal uso | §4 |
| 🟡 Media | Validar portal cautivo end-to-end (RADIUS desde Forti) | §5 |
| 🟡 Media | Estabilidad VM MariaDB `.112` al reiniciar | §6 |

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
- Menú lateral filtrado por permisos (`hasPermission`).
- `RouteGuard` en páginas sensibles.

### Pendiente

- [ ] **Ordenar el inicio del programa:** definir orden fijo del menú y landing por rol (p. ej. Administrador → Analytics; Supervisor → Analytics; Usuario → Dashboard solo lectura).
- [ ] **Reglas de navegación:** documentar y codificar matriz ruta ↔ permiso; bloquear acceso directo por URL (middleware + backend); redirigir a home permitido si falta permiso.
- [ ] Unificar `home-route.ts` y middleware con la misma fuente de permisos efectivos.

---

## §4 — Bloqueo de equipos en la red (mal uso)

### Pendiente (sin implementar)

- [ ] **Diseño:** criterios de mal uso (consumo, sitios, intentos fallidos, horario, etc.).
- [ ] **Backend:** API para bloquear/desbloquear por MAC/IP/usuario (FortiGate API: ban, quarantine, address group, policy deny).
- [ ] **Frontend:** acción en dashboard o analytics para administrador/supervisor.
- [ ] **Persistencia:** registro en BD (`blocked_devices` o similar) + auditoría.
- [ ] **Integración FortiGate lab** (`192.168.1.101`): probar bloqueo en interfaz LAN del lab.

---

## §5 — Portal cautivo / FortiGate lab

### Hecho

- Scripts diagnóstico y `auth-path` en políticas cautivas.
- Grupo RADIUS `RDS_RADIUS` / `RDS_CAPTIVE_GROUP`.

### Pendiente

- [ ] Verificar paquetes RADIUS en `.110` durante login real desde PC en LAN.
- [ ] Mantener FreeRADIUS SQL module completo tras `integrate-lab.sh` (no sobrescribir queries).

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

## §7 — Producción AWS

### Pendiente (sin cambios en esta sesión)

- [ ] Subir lab v2 a producción solo cuando el usuario lo solicite explícitamente.
- [ ] P1 históricos: puerto `8443`, syslog TLS, rotación tokens.

---

## Historial de actualización

| Fecha | Notas |
|-------|--------|
| 2026-06-02 | Creado archivo. Auth RBAC lab desplegado. Pendientes: activo/inactivo, inicio, reglas navegación, bloqueo equipos. |
| 2026-05-22 | Lab v2 stack cerrado (referencia en BITACORA). |
