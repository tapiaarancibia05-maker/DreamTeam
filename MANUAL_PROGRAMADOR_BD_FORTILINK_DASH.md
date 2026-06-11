# Manual del programador — FortiLink Dash

**Versión:** 1.3  
**Fecha:** 2026-06-11 (Sprint 7 alertas + watchdog)  
**Motor:** MySQL 8.4 (Amazon RDS)  
**Base de datos:** `logs_seguridad`  
**Proyecto:** FortiLink Dash (backend FastAPI + frontend Next.js + syslog FortiGate + módulo SOC)  
**Entorno operativo:** AWS v3 — ver `AWS_V3_OPERACION.md`  
**Manual de usuario (operadores):** `MANUAL_USUARIO_FORTILINK_DASH.md`

---

## Tabla de contenidos

1. [Resumen ejecutivo](#1-resumen-ejecutivo)
2. [Arquitectura de datos](#2-arquitectura-de-datos)
3. [Conexión desde el backend](#3-conexión-desde-el-backend)
4. [Inventario de tablas y vistas](#4-inventario-de-tablas-y-vistas)
5. [Módulo de usuarios de red y RADIUS](#5-módulo-de-usuarios-de-red-y-radius)
5A. [Autenticación del panel y permisos](#5a-autenticación-del-panel-y-permisos)
6. [Módulo de analytics (tráfico FortiGate)](#6-módulo-de-analytics-tráfico-fortigate)
7. [Pipeline de ingesta syslog](#7-pipeline-de-ingesta-syslog)
7A. [Módulo SOC (FortiGate API)](#7a-módulo-soc-fortigate-api)
8. [API REST y consultas SQL equivalentes](#8-api-rest-y-consultas-sql-equivalentes)
9. [Frontend y rutas que consumen la BD](#9-frontend-y-rutas-que-consumen-la-bd)
10. [Operaciones y mantenimiento](#10-operaciones-y-mantenimiento)
11. [Seguridad y buenas prácticas](#11-seguridad-y-buenas-prácticas)
12. [Archivos de referencia en el repositorio](#12-archivos-de-referencia-en-el-repositorio)
13. [Historial de cambios en la BD](#13-historial-de-cambios-en-la-bd)
14. [Entornos AWS (v3 activo vs histórico)](#14-entornos-aws-v3-activo-vs-histórico)

---

## 1. Resumen ejecutivo

La base de datos `logs_seguridad` en RDS cumple **tres roles** en FortiLink Dash:

| Rol | Tablas principales | Consumidor |
|-----|-------------------|------------|
| **Login del panel web** | `dashboard_users` | API `/api/auth/*`, JWT, RBAC en Next.js |
| **Autenticación portal cautivo** | `users`, vista `radcheck`, tablas auxiliares RADIUS | FreeRADIUS en EC2 backend → FortiGate |
| **Analytics de tráfico** | `traffic_sessions`, catálogos, `ingest_cursor` | API `/api/analytics/*` → `/dashboard/analytics` |

El **módulo SOC** (compliance, bloqueos IP/URL) opera sobre la **API del FortiGate**, no sobre tablas nuevas en RDS.

Existe además la tabla legada **`security_events`**; **no** usarla para usuarios nuevos ni analytics.

**Dos tipos de credenciales (no mezclar):**

| Tipo | Almacenamiento | Uso |
|------|----------------|-----|
| Panel FortiLink | `dashboard_users.password_hash` (bcrypt) | Login en `http://<frontend>:3000/login` |
| Red / cautivo | `users.Password` (texto plano RADIUS) | Portal cautivo Forti + `radcheck` |

**Principio de diseño:** sin FK entre módulos. `traffic_sessions.user_name` se relaciona con `users.Username` solo por convención de string.

---

## 2. Arquitectura de datos

```mermaid
flowchart TB
  subgraph FortiGate
    FG[FortiGate Forti_Dream]
  end

  subgraph SyslogEC2["EC2 Syslog 32.192.27.94"]
    LOG["/var/log/fortigate/fortigate.log"]
    ING[ingest_fortigate_syslog.py]
    TIMER[fortilink-ingest.timer]
  end

  subgraph BackendEC2["EC2 Backend 34.231.132.86"]
    API[FastAPI + JWT]
    RADIUS[FreeRADIUS]
    SOC[SOC baseline / blocks]
  end

  subgraph RDS["RDS bd-seguridad-proyecto"]
    DASH[(dashboard_users)]
    USERS[(users)]
    RAD[(radcheck VIEW)]
    TS[(traffic_sessions)]
    CUR[(ingest_cursor)]
  end

  subgraph FrontendEC2["EC2 Frontend 32.192.129.186"]
    UI[Next.js Dashboard]
  end

  FG -->|syslog UDP/TCP| LOG
  TIMER --> ING
  LOG --> ING
  ING -->|INSERT batch| TS
  ING --> CUR

  API -->|CRUD| DASH
  API -->|CRUD| USERS
  API -->|SELECT agregados| TS
  RADIUS -->|SELECT| RAD
  RAD --> USERS
  SOC -->|REST API| FG

  UI -->|JWT + /api/*| API
  FG -->|RADIUS auth| RADIUS
```

**Flujo de autenticación (panel web):**

1. Usuario envía credenciales a `POST /api/auth/login`.
2. Backend valida `dashboard_users` (bcrypt, `is_active=1`).
3. Emite JWT (12 h); frontend guarda token y consulta `GET /api/auth/me`.
4. Cada ruta protegida valida permisos (`permissions.py`).

**Flujo de autenticación (portal cautivo):**

1. El cliente se asocia en `lan`, `lan2`, `lan3`, `lan4` o **`lan5`** (ej. switch Cisco Catalyst 2960).
2. FortiGate redirige al portal cautivo y envía credenciales a **FreeRADIUS** (backend EC2).
3. FreeRADIUS consulta la vista **`radcheck`**, que lee **`users.Username`** y **`users.Password`**.
4. Si hay coincidencia → `Access-Accept`; el usuario navega con su identidad en logs (`user="..."` en tráfico forward).

**Flujo de analytics:**

1. FortiGate envía logs al servidor syslog.
2. Cada minuto (timer systemd) se ejecuta el script de ingesta.
3. El script lee solo **bytes nuevos** del archivo (cursor en `ingest_cursor`).
4. Las líneas `type="traffic"` se parsean e insertan en `traffic_sessions`.
5. El backend expone agregaciones; el frontend dibuja gráficos.

---

## 3. Conexión desde el backend

### 3.1 Variables de entorno

Definidas en `.env.local` del backend (AWS v3: ruta típica en EC2 según despliegue, p. ej. `/home/ubuntu/FortiLink-Dash-Backend/.env.local`):

| Variable | Descripción | Ejemplo (AWS v3) |
|----------|-------------|------------------|
| `DB_HOST` | Endpoint RDS | `bd-seguridad-proyecto.cw1ou600cpu7.us-east-1.rds.amazonaws.com` |
| `DB_PORT` | Puerto MySQL | `3306` |
| `DB_USER` | Usuario con permisos DML/DDL según rol | *(usuario de aplicación)* |
| `DB_PASSWORD` | Contraseña | *(secreto)* |
| `DB_NAME` | Nombre de BD | `logs_seguridad` |
| `JWT_SECRET` | Firma JWT panel (opcional; fallback interno si falta) | *(secreto)* |

Credenciales RDS locales (no commitear): `deploy/aws-backup/created/secrets.local.json`.

En el servidor syslog (`/opt/fortilink-ingest/.env`) se usan las **mismas variables `DB_*`** más:

| Variable | Descripción |
|----------|-------------|
| `SYSLOG_FORTIGATE_PATH` | Ruta del log (default `/var/log/fortigate/fortigate.log`) |

### 3.2 Capa de acceso en Python

Archivo: `FortiLink-Dash-Backend/app/db.py`

- `get_db_config()` — lee variables y devuelve `DbConfig` o `None` si faltan credenciales.
- `db_connection(cfg)` — context manager con `pymysql`, `DictCursor`, `utf8mb4`, `autocommit=False`.

Todos los routers que tocan RDS usan el patrón:

```python
cfg = get_db_config()
with db_connection(cfg) as conn:
    with conn.cursor() as cur:
        cur.execute("...", params)
    conn.commit()  # o rollback en except
```

---

## 4. Inventario de tablas y vistas

### 4.1 Tabla `users` (usuarios de red — producción actual)

**Propósito:** fuente única de verdad para credenciales del portal cautivo y pantalla “Usuarios de red”.

| Columna | Tipo | Null | Descripción |
|---------|------|------|-------------|
| `ID` | INT, AUTO_INCREMENT | NO | PK |
| `Username` | VARCHAR | NO | Usuario único (ej. `cri.tapiaa@duocuc`) |
| `Password` | VARCHAR | NO | Contraseña en texto plano para RADIUS `Cleartext-Password` |
| `Departamento` | VARCHAR | SÍ | Metadato organizacional |
| `Cargo` | VARCHAR | SÍ | Metadato organizacional |

**Restricciones:**

- `Username` tiene índice **UNIQUE** (inserción duplicada → error 409 en API).

**Quién escribe:**

- API `POST/PUT/DELETE /api/users`
- API `POST /api/users/import-csv` (UPSERT por username)
- Inserciones SQL manuales (solo mantenimiento)

**Quién lee:**

- API `GET /api/users`
- Vista `radcheck` → FreeRADIUS

---

### 4.2 Vista `radcheck` (FreeRADIUS)

**Propósito:** adaptar `users` al esquema estándar de FreeRADIUS 3.x.

Estructura lógica (validada en producción):

```sql
-- Conceptual; la definición exacta está en RDS con SHOW CREATE VIEW radcheck;
SELECT
  Username   AS username,
  'Cleartext-Password' AS attribute,
  Password   AS value,
  ':='       AS op
FROM users;
```

| Campo RADIUS | Origen |
|--------------|--------|
| `username` | `users.Username` |
| `attribute` | Constante `'Cleartext-Password'` |
| `value` | `users.Password` |
| `op` | `':='` |

**Importante:** al cambiar password vía API, el portal cautivo usa el nuevo valor en el **siguiente** intento de login; no hay caché en la vista.

---

### 4.3 Tablas auxiliares RADIUS

Requeridas por FreeRADIUS; **no las gestiona FortiLink Dash** directamente:

| Tabla | Uso típico |
|-------|------------|
| `radreply` | Atributos de respuesta por usuario |
| `radpostauth` | Log de intentos accept/reject |
| `radusergroup` | Membresía usuario ↔ grupo |
| `radgroupcheck` | Checks por grupo |
| `radgroupreply` | Replies por grupo |

---

### 4.4 Tabla `security_events` (legado)

**Propósito histórico:** almacenar eventos de seguridad / validación antes de existir `users`.

| Aspecto | Detalle |
|---------|---------|
| Columnas extra añadidas (2026-05-17) | `User`, `Password` |
| Uso actual recomendado | Solo lectura / auditoría; **no** usar para nuevos usuarios |
| Motivo | Duplicidad de credenciales respecto a `users`; sin FK ni sincronización automática |

Si se necesita un usuario en portal cautivo → **siempre** `users`.

---

### 4.5 Tabla `traffic_sessions` (analytics)

**Propósito:** una fila por evento de tráfico parseado desde syslog FortiGate.

Script de creación: `FortiLink-Dash-Backend/scripts/create_analytics_tables.sql`

| Columna | Tipo | Descripción |
|---------|------|-------------|
| `id` | BIGINT PK AI | Identificador interno |
| `session_id` | INT | Campo FortiGate `sessionid` |
| `event_ts` | DATETIME | `date` + `time` del log (hora del evento en Forti) |
| `src_ip` | VARCHAR(45) | IP origen |
| `src_name` | VARCHAR(120) | Nombre origen |
| `src_mac` | VARCHAR(17) | MAC origen |
| `dst_ip` | VARCHAR(45) | IP destino |
| `dst_port` | INT | Puerto destino |
| `src_intf` | VARCHAR(30) | Interfaz origen (`lan2`, `wan1`, …) |
| `dst_intf` | VARCHAR(30) | Interfaz destino |
| `service` | VARCHAR(50) | Servicio Forti (`HTTPS`, `DNS`, `tcp/8443`, …) |
| `domain` | VARCHAR(255) | Hostname si existe (`hostname`, `dsthostname`, `url`) |
| `protocol` | VARCHAR(10) | `proto` (6=TCP, 17=UDP, …) |
| `action` | VARCHAR(20) | `accept`, `deny`, … |
| `user_name` | VARCHAR(120) | Campo `user` del log (usuario autenticado) |
| `sent_bytes` | BIGINT | `sentbyte` |
| `rcvd_bytes` | BIGINT | `rcvdbyte` |
| `sent_pkt` | INT | `sentpkt` |
| `rcvd_pkt` | INT | `rcvdpkt` |
| `duration` | INT | Duración de sesión en segundos |
| `policy_id` | INT | `policyid` |
| `raw_log` | TEXT | Línea original truncada a 4000 caracteres |
| `created_at` | TIMESTAMP | Momento de inserción en RDS |

**Índices:**

- `idx_ts_event_ts (event_ts)` — filtros por rango de fechas
- `idx_ts_user (user_name)`
- `idx_ts_service (service)`
- `idx_ts_domain (domain)`
- `idx_ts_src_intf (src_intf)`
- `idx_ts_dst_ip (dst_ip)`

**Notas de modelado:**

- No hay UNIQUE sobre `(session_id, event_ts)`; el mismo sessionid puede generar varias filas (cierre, timeout, múltiples registros).
- La ingesta es **append-only**; no se hace deduplicación en insert.
- Muchos logs en producción son `subtype="local"` (tráfico al propio firewall); por eso `user_name` suele estar vacío en gran parte de los datos hasta que haya más tráfico `forward` con usuario.

---

### 4.6 Tabla `services_catalog`

Catálogo opcional para clasificar servicios (semilla inicial en SQL).

| Columna | Tipo |
|---------|------|
| `id` | INT PK AI |
| `name` | VARCHAR(50) UNIQUE |
| `category` | VARCHAR(50) |

Valores iniciales: `DNS`, `HTTPS`, `HTTP`, `udp/443`, `udp/53`, `SMTP`, `IMAP`.

**Uso futuro:** JOIN con `traffic_sessions.service` para reportes por categoría (aún no implementado en API).

---

### 4.7 Tabla `domains_catalog`

Catálogo opcional de dominios categorizados (vacía al crear; población manual o ETL futuro).

| Columna | Tipo |
|---------|------|
| `id` | INT PK AI |
| `domain` | VARCHAR(255) UNIQUE |
| `category` | VARCHAR(80) |

---

### 4.8 Tabla `ingest_cursor`

**Propósito:** controlar lectura incremental del archivo syslog (evitar reprocesar todo el archivo cada vez).

| Columna | Tipo | Descripción |
|---------|------|-------------|
| `source_key` | VARCHAR(64) PK | Identificador de fuente (`fortigate.log`) |
| `byte_offset` | BIGINT | Posición en bytes del último read |
| `lines_processed` | BIGINT | Contador acumulado de líneas leídas |
| `updated_at` | TIMESTAMP | Última actualización |

**Comportamiento:**

- Primera ejecución: offset `0`, lee desde el inicio (o desde EOF si el archivo rotó — ver mantenimiento).
- Cada run: `seek(byte_offset)` → procesa → guarda nuevo `tell()`.
- Flag `--reset` en el script: fuerza offset `0` (reprocesa todo el archivo; puede duplicar filas en `traffic_sessions`).

---

### 4.9 Tabla `dashboard_users` (usuarios del panel web)

**Propósito:** autenticación JWT del dashboard FortiLink (separada de `users` del portal cautivo).

DDL: `FortiLink-Dash-Backend/scripts/create_dashboard_users_table.sql`  
Migración permisos: `scripts/migrate_permissions_column.py` (columna `permissions_json`).

| Columna | Tipo | Descripción |
|---------|------|-------------|
| `id` | INT PK AI | Identificador |
| `username` | VARCHAR(120) UK | Login del panel |
| `password_hash` | VARCHAR(255) | bcrypt (`app/auth.py`) |
| `full_name` | VARCHAR(200) | Nombre visible |
| `email` | VARCHAR(200) | Contacto |
| `role` | ENUM | `administrador`, `supervisor`, `usuario` |
| `permissions_json` | JSON NULL | Lista de permisos; `NULL` = permisos del rol |
| `is_active` | TINYINT(1) | `0` impide login |
| `created_at` / `updated_at` | TIMESTAMP | Auditoría |
| `last_login_at` | TIMESTAMP NULL | Último acceso |

**Quién escribe:** `POST/PUT/DELETE /api/dashboard-users` (requiere `dashboard_users:manage`).  
**Seed inicial:** `scripts/seed_dashboard_admin.py` (usuario `admin` por defecto en lab/AWS).

**Permisos efectivos:** `app/permissions.py` — catálogo `ALL_PERMISSIONS`, matrices por rol y override JSON.

---

## 5. Módulo de usuarios de red y RADIUS

### 5.1 Qué se implementó

1. Creación de tabla `users` separada de `security_events`.
2. Vista `radcheck` apuntando a `users`.
3. Reconfiguración FreeRADIUS para usar MySQL en RDS.
4. API REST CRUD + importación CSV.
5. UI en `/dashboard/configuracion/usuarios-red`.

### 5.2 Endpoints y SQL

| Método | Ruta | Operación SQL |
|--------|------|---------------|
| GET | `/api/users?username=` | `SELECT ... FROM users WHERE Username LIKE %q%` o listado completo |
| POST | `/api/users` | `INSERT INTO users (...)` |
| PUT | `/api/users/{id}` | `UPDATE users SET ... WHERE ID=%s` |
| DELETE | `/api/users/{id}` | `DELETE FROM users WHERE ID=%s` |
| POST | `/api/users/import-csv` | `INSERT ... ON DUPLICATE KEY UPDATE` |

**CSV esperado:** columnas `username`, `password` obligatorias; `departamento`, `cargo` opcionales. Codificación UTF-8 (BOM permitido).

### 5.3 Relación con analytics

```sql
-- Usuarios con tráfico identificado (ejemplo)
SELECT u.Username, COUNT(*) AS sesiones
FROM users u
LEFT JOIN traffic_sessions t ON t.user_name = u.Username
GROUP BY u.Username;
```

No hay FK: usuarios en `traffic_sessions` pueden no existir en `users` (`sin_usuario` en gráficos) y viceversa.

---

## 5A. Autenticación del panel y permisos

### 5A.1 Endpoints

| Método | Ruta | Auth | Operación |
|--------|------|------|-----------|
| POST | `/api/auth/login` | No | Valida `dashboard_users`, devuelve JWT |
| GET | `/api/auth/me` | Bearer JWT | Perfil + lista `permissions` |
| GET | `/api/auth/permissions/catalog` | JWT | Catálogo para UI de atribuciones |
| GET/POST/PUT/DELETE | `/api/dashboard-users` | JWT + `dashboard_users:manage` | CRUD cuentas del panel |

Código: `app/auth.py`, `app/routers/dashboard_users.py`.

### 5A.2 Permisos (RBAC)

| ID | Rol por defecto | Descripción |
|----|-----------------|-------------|
| `dashboard:view` | todos | Ver FortiGate (interfaces, clientes LAN) |
| `dashboard:action` | admin, supervisor | Subir/bajar interfaces |
| `analytics:view` | admin, supervisor | Ver `/dashboard/analytics` |
| `soc:view` | admin, supervisor | Compliance y listas de bloqueo |
| `soc:action` | admin, supervisor | Bloquear/desbloquear IP/URL |
| `network_users:manage` | admin, supervisor | CRUD `users` (cautivo) |
| `dashboard_users:manage` | solo admin | CRUD `dashboard_users` |
| `fortigate:config` | admin | Configuración activa Forti |
| `fortigate:admin_actions` | admin | Acciones avanzadas dispositivo |

Legacy aceptado en API SOC: `dashboard:view` / `dashboard:action` como alias de permisos antiguos.

### 5A.3 Frontend

- Login: `/login` — `AuthProvider`, token en cliente.
- API: `src/lib/auth/api-base.ts` → `resolveApiUrl()` + `NEXT_PUBLIC_API_URL` (evita rewrites Next que colgaban en AWS).
- Guardias: `RouteGuard` por permiso en cada página.
- Home post-login: `homeRouteForUser()` — prioriza Analytics, luego SOC, luego FortiGate.

---

## 6. Módulo de analytics (tráfico FortiGate)

### 6.1 Qué se implementó (2026-05-18)

1. Tablas `traffic_sessions`, catálogos, `ingest_cursor`.
2. Parser `app/fortigate_syslog_parser.py`.
3. Script `scripts/ingest_fortigate_syslog.py`.
4. Router `app/routers/analytics.py` registrado en `app/main.py` con prefijo `/api`.
5. Página frontend `/dashboard/analytics` con Recharts.
6. Despliegue ingesta en EC2 syslog con timer cada 1 minuto.

### 6.2 Formato de log FortiGate

Ejemplo real (truncado):

```text
May 17 18:58:42 host date=2026-05-17 time=11:58:42 devname="Forti_Dream" ...
type="traffic" subtype="local" ... srcip=192.168.1.86 ... service="udp/6667"
action="deny" sentbyte=0 rcvdbyte=0 sessionid=746396 user="cri.tapiaa@duocuc" ...
```

El parser:

1. Filtra líneas que contienen `type="traffic"` (acepta `type=traffic` sin comillas).
2. Extrae pares `clave=valor` con regex (valores entre comillas o sin espacios).
3. Construye `event_ts` desde `date` + `time`.
4. Mapea campos FortiGate → columnas SQL (ver tabla en §4.5).
5. Devuelve `None` si falta fecha/hora o no es tráfico.

Archivo: `FortiLink-Dash-Backend/app/fortigate_syslog_parser.py` — función `parse_traffic_line(line)`.

### 6.3 Mapeo FortiGate → `traffic_sessions`

| Campo log | Columna BD |
|-----------|------------|
| `sessionid` | `session_id` |
| `date` + `time` | `event_ts` |
| `srcip` | `src_ip` |
| `srcname` | `src_name` |
| `srcmac` / `mastersrcmac` | `src_mac` |
| `dstip` | `dst_ip` |
| `dstport` | `dst_port` |
| `srcintf` | `src_intf` |
| `dstintf` | `dst_intf` |
| `service` | `service` |
| `dstname` / `dsthostname` / `hostname` / `url` | `domain` (prioridad `dstname`) |
| `proto` | `protocol` |
| `action` | `action` |
| `user` | `user_name` |
| `sentbyte` | `sent_bytes` |
| `rcvdbyte` | `rcvd_bytes` |
| `sentpkt` | `sent_pkt` |
| `rcvdpkt` | `rcvd_pkt` |
| `duration` | `duration` |
| `policyid` | `policy_id` |
| línea completa | `raw_log` |

---

## 7. Pipeline de ingesta syslog

### 7.1 Componentes

| Componente | Ubicación AWS v3 |
|------------|------------------|
| Log | `/var/log/fortigate/fortigate.log` en **`32.192.27.94`** |
| Código | `/opt/fortilink-ingest/` |
| Venv Python | `/opt/fortilink-ingest/venv/` |
| Env | `/opt/fortilink-ingest/.env` |
| Servicio | `fortilink-ingest.service` |
| Timer | `fortilink-ingest.timer` (cada 1 min) |

### 7.2 Algoritmo del script

Archivo: `scripts/ingest_fortigate_syslog.py`

```
1. Cargar DB_* desde .env (load_env)
2. Leer byte_offset desde ingest_cursor WHERE source_key='fortigate.log'
3. Abrir log en modo binario, seek(offset)
4. Por cada línea:
   a. parse_traffic_line → si None, skipped++
   b. acumular en batch (500 filas)
   c. executemany INSERT INTO traffic_sessions
5. Guardar nuevo offset = f.tell()
6. COMMIT
```

**Parámetros CLI:**

| Flag | Efecto |
|------|--------|
| `--log-path PATH` | Override de ruta |
| `--reset` | Empezar desde byte 0 |
| `--max-lines N` | Limitar líneas por ejecución (pruebas) |

### 7.3 Inserción SQL (batch)

```sql
INSERT INTO traffic_sessions (
  session_id, event_ts, src_ip, src_name, src_mac, dst_ip, dst_port,
  src_intf, dst_intf, service, domain, protocol, action, user_name,
  sent_bytes, rcvd_bytes, sent_pkt, rcvd_pkt, duration, policy_id, raw_log
) VALUES (...);
```

### 7.4 Migración inicial de tablas

```bash
cd FortiLink-Dash-Backend
.venv/bin/python scripts/run_analytics_migration.py
```

Ejecuta `scripts/create_analytics_tables.sql` statement por statement (ignora `USE logs_seguridad` si la conexión ya apunta a la BD correcta).

---

## 7A. Módulo SOC (FortiGate API)

No añade tablas obligatorias en RDS. Lee/escribe configuración Forti vía API v2.

| Área | Rutas API | Permiso |
|------|-----------|---------|
| Compliance baseline | `GET /api/soc/baseline/compliance` | `soc:view` |
| Bloqueos IP | `GET/POST/DELETE /api/soc/blocks/ips` | `soc:view` / `soc:action` |
| Bloqueos URL | `GET/POST/DELETE /api/soc/blocks/urls` | `soc:view` / `soc:action` |
| Bloqueo puerto | `POST /api/soc/blocks/ports` | `soc:action` |

Código: `app/soc/`, `app/routers/soc.py`. Documentación operativa: `FortiLink-Dash-Backend/docs/SOC_BASELINE.md`.

Variables backend: `SOC_SYSLOG_HOST=32.192.27.94`, `SOC_BASELINE_ENABLE_WEB_FILTER=false` (evita conflicto con cautivo).

UI: `/dashboard/soc/compliance`, `/dashboard/soc/blocks`.

---

## 8. API REST y consultas SQL equivalentes

### 8.0 Autenticación y usuarios del panel

Ver §5A. No usa SQL directo desde el frontend; el login ejecuta:

```sql
SELECT id, username, password_hash, role, is_active, permissions_json
FROM dashboard_users WHERE username = %s LIMIT 1;
```

Todas las rutas analytics usan filtro temporal:

```python
since = datetime.utcnow() - timedelta(days=days)  # days entre 1 y 90
WHERE event_ts >= since
```

### 8.1 `GET /api/analytics/summary?days=7`

**Respuesta:** `sessions`, `total_bytes`, `unique_users`, `unique_destinations`, `days`.

```sql
SELECT
  COUNT(*) AS sessions,
  COALESCE(SUM(sent_bytes + rcvd_bytes), 0) AS total_bytes,
  COUNT(DISTINCT user_name) AS unique_users,
  COUNT(DISTINCT COALESCE(NULLIF(domain,''), dst_ip)) AS unique_destinations
FROM traffic_sessions
WHERE event_ts >= :since;
```

### 8.2 `GET /api/analytics/services?days=7&limit=10`

Gráfico: **dona — servicios más utilizados** (por bytes).

```sql
SELECT
  COALESCE(service, 'desconocido') AS label,
  COUNT(*) AS sessions,
  SUM(sent_bytes + rcvd_bytes) AS bytes
FROM traffic_sessions
WHERE event_ts >= :since
  AND service IS NOT NULL AND service != ''
GROUP BY label
ORDER BY bytes DESC
LIMIT :limit;
```

### 8.3 `GET /api/analytics/domains?days=7&limit=15`

Gráfico: **barras — destinos más visitados**.

Si no hay dominio DNS en el log, se usa `CONCAT('ip:', dst_ip)`.

```sql
SELECT
  COALESCE(NULLIF(domain, ''), CONCAT('ip:', dst_ip)) AS label,
  COUNT(*) AS visits,
  SUM(sent_bytes + rcvd_bytes) AS bytes
FROM traffic_sessions
WHERE event_ts >= :since AND dst_ip IS NOT NULL
GROUP BY label
ORDER BY visits DESC
LIMIT :limit;
```

### 8.4 `GET /api/analytics/bandwidth?days=7&granularity=day|hour`

Gráfico: **línea — banda ancha en el tiempo**.

- `granularity=hour` si `days <= 2` (lo elige el frontend automáticamente).
- Formato bucket: `%Y-%m-%d %H:00:00` o `%Y-%m-%d`.

```sql
SELECT
  DATE_FORMAT(event_ts, :fmt) AS bucket,
  SUM(sent_bytes) AS sent_bytes,
  SUM(rcvd_bytes) AS rcvd_bytes,
  SUM(sent_bytes + rcvd_bytes) AS total_bytes
FROM traffic_sessions
WHERE event_ts >= :since
GROUP BY bucket
ORDER BY bucket ASC;
```

### 8.5 `GET /api/analytics/users-sites?days=7&limit=15`

Gráfico: **treemap — usuarios con más sitios distintos**.

```sql
SELECT
  COALESCE(user_name, 'sin_usuario') AS label,
  COUNT(DISTINCT COALESCE(NULLIF(domain, ''), dst_ip)) AS sites,
  COUNT(*) AS sessions,
  SUM(sent_bytes + rcvd_bytes) AS bytes
FROM traffic_sessions
WHERE event_ts >= :since
GROUP BY label
ORDER BY sites DESC, bytes DESC
LIMIT :limit;
```

### 8.6 `GET /api/analytics/sites-ranking?days=7&limit=80&per_user=8`

Gráfico: **tarjetas — sitios más visitados por usuario** (dominios reales, no IPs).

Respuesta:

```json
{
  "days": 7,
  "per_user": 8,
  "users": [
    {
      "user_label": "cri.tapiaa@duocuc",
      "total_visits": 1020,
      "sites": [
        { "site": "th.bing.com", "visits": 58, "bytes": 5412267, "pct": 5.7 }
      ]
    }
  ]
}
```

Reglas de agregación:

- Solo filas con `domain` no vacío (rellenado desde `dstname` en ingest o `backfill_domain_from_raw.py`).
- Excluye `service IN ('AUTH','DNS','udp/53')` y `dst_port = 53`.
- Excluye dominios de autenticación: `radius`, `rds_radius`.
- Normaliza usuario `@duocuc.cl` → `@duocuc` (misma lógica que otros endpoints).

### 8.7 `POST /api/analytics/ingest/run`

Solo si en el **backend** existe `SYSLOG_FORTIGATE_PATH` y el archivo es legible. En producción la ingesta habitual corre en el servidor syslog, no en el backend.

### 8.8 Backfill de dominios desde `raw_log`

```bash
.venv/bin/python scripts/backfill_domain_from_raw.py
```

Procesa líneas con `dstname=` / `dsthostname=` en `raw_log` y actualiza `domain` cuando faltaba (ingest histórico anterior al parser con `dstname`).

### 8.9 FortiGate y Cisco (sin RDS)

#### `GET /api/fortigate/interfaces`

Respuesta incluye `interfaces[]` y **`directLanClients[]`** (clientes LAN consolidados para la UI).

| Campo `directLanClients` | Descripción |
|--------------------------|-------------|
| `port` | Interfaz Forti (ej. `lan5`) |
| `deviceType` | Tipo inferido (switch, PC, etc.) |
| `hostname` | Nombre o etiqueta |
| `mac` | Dirección MAC |
| `ip` | IP si disponible |
| `speedMbps` | Velocidad de enlace |
| `status` | `Online` / `Offline` |

Lógica (`app/forti_lan_clients.py`): si Cisco API responde, **lan5** muestra solo el switch `192.168.50.10`; MACs de puertos Fa del 2960 se excluyen del monitor Forti en otras LAN; otras interfaces up usan device-monitor reciente (≤ 90 s).

#### Cisco — `/api/cisco`

| Método | Ruta | Respuesta relevante |
|--------|------|---------------------|
| GET | `/health` | `transport`, `fortiJump`, reachability |
| GET | `/device` | hostname, modelo IOS |
| GET | `/interfaces` | `interfaces[]` + **`lanClients[]`** (puertos up con MAC) |
| PUT | `/interfaces/{port}` | shutdown / descripción |

Módulos: `cisco_client.py`, `cisco_identity.py` (enriquecimiento MAC/hostname/IP), `cisco_forti_jump.py` (salto SSH→Telnet). Transporte AWS: `CISCO_TRANSPORT=forti_ssh`.

Scripts de verificación en EC2:

```bash
python scripts/probe_forti_direct_clients.py
python scripts/probe_cisco_enriched.py
python scripts/diagnose_cisco_forti_path.py
```

### 8.10 Alertas de seguridad §9 (Sprint 7)

#### Tabla `security_alerts`

Migración: `scripts/migrate_security_alerts.py`. Campos principales: `alert_type`, `rule_id` (V2, V5…), `severity`, `user_label`, `src_ip`, `message`, `status` (`open`|`acked`|`resolved`).

#### API — `/api/soc/alerts`

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/summary` | Contadores `open`, `openHigh`, `acked`, `resolved` |
| GET | `/` | Listado (`?status=open`) |
| POST | `/evaluate` | Ejecuta `run_all_evaluators()` (`soc:action`) |
| PATCH | `/{id}` | `{ status: acked\|resolved, note }` |
| POST | `/{id}/enforce` | Bloqueo usuario (V2) o IP vía `block_registry` |

Módulos: `security_alerts_store.py`, `app/soc/alert_evaluator.py`, `scripts/evaluate_security_alerts.py`.

Reglas MVP:

| ID | Fuente | Condición |
|----|--------|-----------|
| V2 | `traffic_sessions` | Bytes por usuario ≥ `ALERT_TRAFFIC_BYTES_THRESHOLD` en ventana |
| V5 | Compliance SOC | `overall_pct` &lt; `ALERT_COMPLIANCE_MIN_PCT` |

#### Frontend — monitor 24/7

`components/soc/security-alert-watchdog.tsx` en `dashboard/layout.tsx`:

- Poll cada 12 s (`fetchAlerts('open')`).
- Primera carga: baseline (no popup por alertas históricas).
- Popup emergencia + `EmergencySiren` (`lib/soc/emergency-sound.ts`): bucle WAV muteado (`initEmergencySirenChannel`); unmute al alertar; **Silenciar** solo audio.
- Notificación `Notification` API si pestaña en segundo plano.

---

## 9. Frontend y rutas que consumen la BD

| Ruta UI | API principal | BD / origen |
|---------|---------------|-------------|
| `/login` | `POST /api/auth/login` | `dashboard_users` |
| `/dashboard` (FortiGate) | `/api/fortigate/interfaces` (`directLanClients`) | Forti API + lógica backend |
| `/dashboard/cisco` | `/api/cisco/interfaces` (`lanClients`) | Switch vía jump Forti |
| `/dashboard/datacenter` | Enlaces a Forti/Cisco | — |
| `/dashboard/analytics` | `/api/analytics/*` | `traffic_sessions` |
| `/dashboard/soc/compliance` | `/api/soc/baseline/compliance` | Forti API |
| `/dashboard/soc/blocks` | `/api/soc/blocks/*` | Forti API |
| `/dashboard/soc/alerts` | `/api/soc/alerts/*` | RDS `security_alerts` |
| Layout `/dashboard/*` | Poll alertas | `SecurityAlertWatchdog` (popup/sirena) |
| `/dashboard/configuracion/usuarios-red` | `/api/users` | `users` |
| `/dashboard/configuracion/usuarios-dashboard` | `/api/dashboard-users` | `dashboard_users` |

**Cliente HTTP:** en producción AWS, el bundle usa `NEXT_PUBLIC_API_URL=http://34.231.132.86:8000` (build `deploy-frontend-aws.ps1`). Rewrites Next en `/api/auth/*` y `/api/soc/*` existen como respaldo; la sesión depende de llamada directa al backend.

Menú lateral (`dashboard/layout.tsx`): entradas visibles según `hasPermission(...)`.

La pantalla analytics:

- Filtros: 1, 7, 30 días.
- Tarjetas KPI desde `/summary`.
- Gráficos Recharts: servicios, destinos globales, banda ancha, treemap usuarios.
- Panel **sitios por usuario** desde `/sites-ranking` (tarjetas con barras de porcentaje).

---

## 10. Operaciones y mantenimiento

### 10.0 RDS o EC2 en estado **Stopped**

La instancia `bd-seguridad-proyecto` puede existir pero estar detenida (consola AWS → RDS → **us-east-1**). Arranque:

```powershell
aws rds start-db-instance --db-instance-identifier bd-seguridad-proyecto --profile cristian --region us-east-1
aws ec2 start-instances --instance-ids i-0e72e50da02c0a2da i-0b088ee58c12e8a44 i-0373246caeb59ae08 --profile cristian --region us-east-1
```

Detalle: `AWS_V3_OPERACION.md`.

### 10.0.1 Diagnóstico `dashboard_users` (EC2 → RDS)

```bash
cd FortiLink-Dash-Backend
. .venv/bin/activate
python scripts/diagnose_rds_dashboard_users.py
```

Si falla el panel pero el script OK: revisar JWT, permiso `dashboard_users:manage` y reglas `_guard_last_dashboard_manager` en `app/routers/dashboard_users.py`.

### 10.0.2 Cisco desde AWS (backend)

| Script | Uso |
|--------|-----|
| `patch_cisco_env_remote.py` | Variables `CISCO_*` / Forti SSH en EC2 `.env.local` |
| `enable_aws_ssh_for_cisco_jump.py` | Políticas Forti (**riesgo GUI** — leer `docs/FORTI_ADMIN_RECOVERY.md`) |
| `test_cisco_forti_jump.py` | Prueba salto SSH → Telnet switch |
| `diagnose_cisco_forti_path.py` | Diagnóstico completo EC2→Forti→Cisco |
| `probe_cisco_enriched.py` | Interfaces + `lanClients` en consola |
| `probe_forti_direct_clients.py` | `directLanClients` y regla anti-duplicación |
| `cisco_campus_relay.py` | Relay HTTP alternativo si CPE bloquea SSH :22 |

Transportes: `CISCO_TRANSPORT` = `forti_ssh` | `direct` | `relay`. En producción (2026-06-11): **`forti_ssh`** validado con CPE forward puerto **22**. Ver `docs/CISCO_AWS_FORTI_JUMP.md`.

### 10.1 Crear / actualizar esquema analytics

```bash
# En backend EC2, desde el repo
.venv/bin/python scripts/run_analytics_migration.py
```

O manualmente:

```bash
mysql -h $DB_HOST -u $DB_USER -p $DB_NAME < scripts/create_analytics_tables.sql
```

### 10.2 Ejecutar ingesta manual (syslog EC2)

```bash
sudo bash -c 'cd /opt/fortilink-ingest && set -a && source .env && set +a && ./venv/bin/python scripts/ingest_fortigate_syslog.py'
```

Con reinicio desde cero (genera duplicados):

```bash
... ingest_fortigate_syslog.py --reset
```

### 10.3 Verificar timer

```bash
sudo systemctl status fortilink-ingest.timer
sudo systemctl status fortilink-ingest.service
journalctl -u fortilink-ingest.service -n 50
```

### 10.4 Consultas de diagnóstico

```sql
-- Volumen por día
SELECT DATE(event_ts) AS d, COUNT(*) AS n
FROM traffic_sessions
GROUP BY d ORDER BY d DESC LIMIT 14;

-- Top servicios últimos 7 días
SELECT service, COUNT(*) c, SUM(sent_bytes+rcvd_bytes) bytes
FROM traffic_sessions
WHERE event_ts >= NOW() - INTERVAL 7 DAY
GROUP BY service ORDER BY bytes DESC LIMIT 10;

-- Estado del cursor
SELECT * FROM ingest_cursor;

-- Usuarios de red
SELECT ID, Username, Departamento, Cargo FROM users ORDER BY ID;

-- Vista RADIUS
SHOW CREATE VIEW radcheck;
```

### 10.5 Rotación de logs

Si `fortigate.log` se **trunca o rota** (nuevo archivo vacío), el `byte_offset` puede quedar mayor que el tamaño del archivo nuevo. Síntoma: la ingesta no inserta nada.

**Solución:** resetear cursor o offset a 0:

```sql
UPDATE ingest_cursor SET byte_offset = 0, lines_processed = 0 WHERE source_key = 'fortigate.log';
```

O ejecutar ingest con `--reset` (aceptando posibles duplicados históricos).

### 10.6 Purgar datos antiguos (opcional, no automatizado)

```sql
DELETE FROM traffic_sessions WHERE event_ts < NOW() - INTERVAL 90 DAY;
```

Considerar particionamiento por fecha si el volumen crece mucho.

---

## 11. Seguridad y buenas prácticas

1. **Credenciales:** nunca commitear `.env.local`. El manual no incluye passwords reales.
2. **Passwords en `users`:** texto plano por requisito de `Cleartext-Password` en RADIUS; la UI enmascara con `********` pero la API GET devuelve el valor real — restringir acceso al backend.
3. **RDS:** security group debe permitir solo EC2 backend y syslog (puerto 3306).
4. **Separación de responsabilidades:**
   - Cambios en usuarios → solo `users` + probar `radtest`.
   - Analytics → solo `traffic_sessions`; no alterar `users`.
5. **Duplicados en analytics:** si se necesita idempotencia futura, añadir hash de línea (`SHA256(raw_log)`) con UNIQUE — no implementado en v1.
6. **Zona horaria:** `event_ts` refleja `date`/`time` del log Forti (tz en log, ej. `-0700`); las agregaciones API usan `datetime.utcnow()` para el corte — documentar si se requiere alinear a Chile.

---

## 12. Archivos de referencia en el repositorio

| Archivo | Función |
|---------|---------|
| `FortiLink-Dash-Backend/app/db.py` | Conexión MySQL |
| `FortiLink-Dash-Backend/app/config.py` | Carga `.env.local` |
| `FortiLink-Dash-Backend/app/auth.py` | JWT, bcrypt, dependencias auth |
| `FortiLink-Dash-Backend/app/permissions.py` | RBAC y catálogo permisos |
| `FortiLink-Dash-Backend/app/routers/dashboard_users.py` | CRUD panel |
| `FortiLink-Dash-Backend/app/routers/users.py` | CRUD usuarios red |
| `FortiLink-Dash-Backend/app/routers/analytics.py` | Consultas agregadas |
| `FortiLink-Dash-Backend/app/routers/soc.py` | API SOC |
| `FortiLink-Dash-Backend/app/soc/fortigate_baseline_core.py` | Motor baseline |
| `FortiLink-Dash-Backend/scripts/create_dashboard_users_table.sql` | DDL panel |
| `FortiLink-Dash-Backend/scripts/seed_dashboard_admin.py` | Admin inicial |
| `FortiLink-Dash-Frontend/src/contexts/auth-context.tsx` | Sesión cliente |
| `FortiLink-Dash-Frontend/src/lib/auth/api-base.ts` | URL API + timeout |
| `AWS_V3_OPERACION.md` | Runbook AWS v3 |
| `MANUAL_USUARIO_FORTILINK_DASH.md` | Manual operador |
| `FortiLink-Dash-Backend/app/fortigate_syslog_parser.py` | Parser línea syslog |
| `FortiLink-Dash-Backend/scripts/create_analytics_tables.sql` | DDL analytics |
| `FortiLink-Dash-Backend/scripts/run_analytics_migration.py` | Aplicar DDL |
| `FortiLink-Dash-Backend/scripts/backfill_domain_from_raw.py` | Rellenar `domain` desde `dstname` en `raw_log` |
| `FortiLink-Dash-Backend/scripts/ingest_fortigate_syslog.py` | Ingesta |
| `FortiLink-Dash-Backend/scripts/fortilink-ingest.service` | Unit systemd |
| `FortiLink-Dash-Backend/scripts/fortilink-ingest.timer` | Timer systemd |
| `FortiLink-Dash-Frontend/src/app/dashboard/analytics/page.tsx` | UI gráficos |
| `BITACORA.md` | Historial operativo del proyecto |

---

## 13. Historial de cambios en la BD

| Fecha | Cambio |
|-------|--------|
| 2026-05-17 | Columnas `User`, `Password` en `security_events` |
| 2026-05-17 | Tabla `users` + vista `radcheck` + integración RADIUS |
| 2026-05-17 | API `/api/users` y UI usuarios de red |
| 2026-05-18 | Tablas analytics + ingesta syslog + API `/api/analytics` + dashboard analytics |
| 2026-05-19 | Parser `dstname`, backfill dominios, `/api/analytics/sites-ranking`, UI ranking por usuario |
| 2026-05-18 | Carga inicial ~74k filas en `traffic_sessions` desde `fortigate.log` |
| 2026-06-02 | Tabla `dashboard_users`, JWT, `permissions_json`, RBAC |
| 2026-06-03 | AWS v3 (cuenta `217722172106`), RDS `bd-seguridad-proyecto`, IPs nuevas |
| 2026-06-03 | Módulo SOC (API Forti); UI `/dashboard/soc/*` |
| 2026-06-03 | Fix frontend sesión (`resolveApiUrl`, `NEXT_PUBLIC_API_URL`) |

---

## 14. Entornos AWS (v3 activo vs histórico)

| | **AWS v3 (activo)** | **Producción histórica (congelada)** |
|--|---------------------|--------------------------------------|
| Cuenta | `217722172106` | Cuenta anterior |
| Backend | `34.231.132.86:8000` | `34.192.212.126` |
| Frontend | `32.192.129.186:3000` | `54.243.81.170` |
| Syslog | `32.192.27.94` | `52.4.87.6` |
| RDS id | `bd-seguridad-proyecto` | Instancia distinta en cuenta vieja |
| Forti API | `fortidream.fortiddns.com:8443` | Histórico `:443` desde EC2 vieja |
| Documentación | `AWS_V3_OPERACION.md` | `BITACORA.md` etapas 1–20 |

**Lab local** (VMs `.109`–`.112`): referencia `LAB_V2.md`; apagado — no usar como entorno de ejecución salvo pruebas locales.

---

## Diagrama entidad-relación (lógico)

```mermaid
erDiagram
  dashboard_users {
    int id PK
    string username UK
    string password_hash
    string role
    json permissions_json
    tinyint is_active
  }

  users ||--o{ radcheck : "expone via VIEW"
  users {
    int ID PK
    string Username UK
    string Password
    string Departamento
    string Cargo
  }

  traffic_sessions {
    bigint id PK
    datetime event_ts
    string user_name
    string service
    string domain
    bigint sent_bytes
    bigint rcvd_bytes
  }

  services_catalog {
    int id PK
    string name UK
    string category
  }

  domains_catalog {
    int id PK
    string domain UK
    string category
  }

  ingest_cursor {
    string source_key PK
    bigint byte_offset
  }

  security_events {
    int id PK
    string User
    string Password
    string event_type
  }

  users ||..o{ traffic_sessions : "user_name = Username (lógico)"
  services_catalog ||..o{ traffic_sessions : "name = service (futuro)"
  domains_catalog ||..o{ traffic_sessions : "domain (futuro)"
```

---

*Manual v1.3 — equipo de desarrollo FortiLink Dash. Cambios de esquema o API: actualizar este archivo, `MANUAL_USUARIO_FORTILINK_DASH.md` (si afecta UI), `BITACORA.md` y `PROMPT_MAESTRO_FORTILINK_DASH_V1.md`.*
