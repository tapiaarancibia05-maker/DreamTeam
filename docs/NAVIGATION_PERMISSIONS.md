# Navegación y permisos (Sprint 2)

Fuente única en frontend: `FortiLink-Dash-Frontend/src/lib/auth/route-permissions.ts`.

## Landing post-login

| Prioridad | Permiso | Ruta |
|-----------|---------|------|
| 1 | `analytics:view` | `/dashboard/analytics` |
| 2 | `soc:view` | `/dashboard/soc/compliance` |
| 3 | `datacenter:view` | `/dashboard/datacenter` |
| 4 | `cisco:view` | `/dashboard/cisco` |
| 5 | `dashboard:view` | `/dashboard` |

Función: `homeRouteForUser(user)`.

## Matriz ruta ↔ permiso

| Prefijo de ruta | Permiso requerido (cualquiera) |
|-----------------|--------------------------------|
| `/dashboard/configuracion/usuarios-dashboard` | `dashboard_users:manage` |
| `/dashboard/configuracion/usuarios-red` | `network_users:manage` |
| `/dashboard/analytics` | `analytics:view` |
| `/dashboard/soc` | `soc:view` |
| `/dashboard/cisco` | `cisco:view`, `dashboard:view` |
| `/dashboard/datacenter` | `datacenter:view`, `dashboard:view` |
| `/dashboard` | `dashboard:view` |

Reglas evaluadas de más específica a más general (`ROUTE_ACCESS_RULES`).

## Menú lateral (orden en `NAV_MAIN_ITEMS`)

1. Data Center — `datacenter:view`
2. Cisco — `cisco:view`
3. FortiGate — `dashboard:view`
4. Analytics de red — `analytics:view`
5. SOC — `soc:view`
6. Configuración (submenú): Usuarios Dashboard / Usuarios de red — según `NAV_CONFIG_ITEMS`

**SOC subnav** (`soc-subnav.tsx`): Cumplimiento · Bloqueos · **Alertas** (badge `openHigh`).

**Monitor global:** `SecurityAlertWatchdog` en `dashboard/layout.tsx` — requiere `soc:view`; independiente de la ruta activa.

## Capas de protección

| Capa | Archivo | Comportamiento |
|------|---------|----------------|
| Middleware | `src/middleware.ts` | Cookie `fortilink_perms`; redirige a `/login?next=` o home cookie |
| Cliente layout | `dashboard-access-guard.tsx` | `canAccessPath` tras cargar sesión |
| Página | `route-guard.tsx` | Permiso explícito por vista |
| Login `?next=` | `auth-context` + `login/page` | Solo si `canAccessPath` |

Cookies de sesión: `fortilink_token`, `fortilink_perms`, `fortilink_home` (`storage.ts`).
