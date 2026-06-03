# Baseline SOC en FortiLink Dash Backend

> **Entorno activo:** backend AWS `http://34.231.132.86:8000` — ver `AWS_V3_OPERACION.md`.

## Configuración (`.env.local` en EC2 AWS)

| Variable | Ejemplo |
|----------|---------|
| `FORTIGATE_HOST` | `fortidream.fortiddns.com:8443` |
| `FORTIGATE_API_KEY` | Token usuario **Dream** |
| `FORTIGATE_TOKEN_IN_QUERY` | `true` (lab) |
| `FORTIGATE_VERIFY_SSL` | `false` |
| `FORTIGATE_API_USER` | `Dream` |
| `SOC_SYSLOG_HOST` | `32.192.27.94` |
| `SOC_BASELINE_ENABLE_WEB_FILTER` | `false` (evita política 300 vs cautivo) |

## CLI

```bash
cd FortiLink-Dash-Backend
python scripts/fortigate_baseline.py --status
python scripts/fortigate_baseline.py
```

## Permisos dashboard

| Permiso | Uso |
|---------|-----|
| `soc:view` | Compliance y listas de bloqueo |
| `soc:action` | POST/DELETE bloqueos IP, URL, puerto |

Por defecto: **administrador** y **supervisor** tienen ambos; **usuario** no accede al módulo SOC.

## API REST (JWT)

| Método | Ruta | Permiso |
|--------|------|---------|
| GET | `/api/soc/baseline/compliance` | `soc:view` |
| GET/POST/DELETE | `/api/soc/blocks/ips` | `soc:view` / `soc:action` |
| GET/POST/DELETE | `/api/soc/blocks/urls` | `soc:view` / `soc:action` |
| POST | `/api/soc/blocks/ports` | `soc:action` |

## UI (Next.js)

- `/dashboard/soc/compliance` — barras de cumplimiento y normativas
- `/dashboard/soc/blocks` — tabs IP y URL con bloqueo/desbloqueo

## Estructura código

- `app/soc/fortigate_baseline_core.py` — motor baseline v3
- `app/soc/client.py` — cliente con auth FortiLink
- `app/soc/bootstrap.py` — parches al importar
- `app/routers/soc.py` — endpoints FastAPI

## Pruebas: `SOC_SMOKE_PASSWORD`

Es la **contraseña del login del dashboard FortiLink** (usuario en MariaDB `dashboard_users`), **no** el token del FortiGate.

| Variable | Qué es |
|----------|--------|
| `FORTIGATE_API_KEY` | Token API usuario **Dream** en el FortiGate |
| `SOC_SMOKE_PASSWORD` | Clave con la que entras al panel (frontend `:9002`) |

Si creaste el admin con `scripts/seed_dashboard_admin.py`, por defecto:

- Usuario: `admin` (`SOC_SMOKE_USER`)
- Contraseña: `FortiLink_Admin_2026!` (o la de `DASHBOARD_SEED_ADMIN_PASSWORD` en `.env.local`)

PowerShell (solo para la sesión de terminal):

```powershell
$env:SOC_SMOKE_USER = "admin"
$env:SOC_SMOKE_PASSWORD = "FortiLink_Admin_2026!"
python scripts/smoke_soc_blocks.py
```

Si no recuerdas la clave, usa la misma con la que inicias sesión en el navegador en FortiLink Dash, o crea/resetea un usuario en la página de usuarios del dashboard (rol administrador o supervisor con `dashboard:action`).
