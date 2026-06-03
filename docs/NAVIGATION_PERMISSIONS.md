# Navegación y permisos (Sprint 2)

Fuente única en frontend: `FortiLink-Dash-Frontend/src/lib/auth/route-permissions.ts`.

## Landing post-login

| Prioridad | Permiso | Ruta |
|-----------|---------|------|
| 1 | `analytics:view` | `/dashboard/analytics` |
| 2 | `soc:view` | `/dashboard/soc/compliance` |
| 3 | `dashboard:view` | `/dashboard` |

Función: `homeRouteForUser(user)`.

## Matriz ruta ↔ permiso

| Prefijo de ruta | Permiso requerido (cualquiera) |
|-----------------|--------------------------------|
| `/dashboard/configuracion/usuarios-dashboard` | `dashboard_users:manage` |
| `/dashboard/configuracion/usuarios-red` | `network_users:manage` |
| `/dashboard/analytics` | `analytics:view` |
| `/dashboard/soc` | `soc:view` |
| `/dashboard` | `dashboard:view` |

Reglas evaluadas de más específica a más general (`ROUTE_ACCESS_RULES`).

## Menú lateral (orden fijo)

1. Analytics de red — `analytics:view`
2. SOC — `soc:view`
3. FortiGate — `dashboard:view`
4. Configuración (submenú): Usuarios Dashboard / Usuarios de red — según `NAV_CONFIG_ITEMS`

## Capas de protección

| Capa | Archivo | Comportamiento |
|------|---------|----------------|
| Middleware | `src/middleware.ts` | Cookie `fortilink_perms`; redirige a `/login?next=` o home cookie |
| Cliente layout | `dashboard-access-guard.tsx` | `canAccessPath` tras cargar sesión |
| Página | `route-guard.tsx` | Permiso explícito por vista |
| Login `?next=` | `auth-context` + `login/page` | Solo si `canAccessPath` |

Cookies de sesión: `fortilink_token`, `fortilink_perms`, `fortilink_home` (`storage.ts`).
