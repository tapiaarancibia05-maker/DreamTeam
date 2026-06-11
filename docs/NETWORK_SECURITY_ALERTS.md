# Alertas de violación de seguridad de red (§9)

> **Estado:** MVP implementado (Sprint 7 / §9, 2026-06-11). Reglas activas: **V2** (pico tráfico), **V5** (regresión compliance).

## Objetivo

Detectar y mostrar en FortiLink Dash situaciones que **violan las políticas de seguridad** del laboratorio, para que un operador (SOC) pueda revisar y, si corresponde, bloquear o escalar — sin depender solo de revisar Analytics manualmente.

## Relación con módulos actuales

| Módulo actual | Rol respecto a alertas |
|---------------|------------------------|
| Analytics | Fuente de tráfico por usuario/sitio |
| SOC compliance | Salud de baseline (alerta si score cae) |
| SOC bloqueos | Acción tras una alerta |
| `blocked_devices` | Historial de acciones, no eventos previos |
| `docs/MISUSE_BLOCKING.md` | Criterios de mal uso (varios *futuro*) |

## Tipos de violación propuestos (MVP+)

| ID | Violación | Fuente datos | Severidad sugerida |
|----|-----------|--------------|------------------|
| V1 | Tráfico a URL/IP ya bloqueada o en lista deny | Analytics + listas SOC | Alta |
| V2 | Umbral de bytes/sesiones por usuario en ventana | `traffic_sessions` | Media |
| V3 | RADIUS fallidos ≥ N en T minutos | `user_auth_events` / syslog | Alta |
| V4 | Acceso fuera de horario permitido | Timestamp sesiones + config | Media |
| V5 | Regresión baseline SOC (FP crítico OFF) | `/api/soc/baseline/compliance` | Alta (infra) |
| V6 | MAC nueva en VLAN cautiva no registrada | Clientes Forti / DHCP | Baja |

## Modelo de datos (implementado)

Tabla `security_alerts` (`migrate_security_alerts.py`):

- `alert_type`, `severity` (`low`|`medium`|`high`|`critical`)
- `user_label`, `src_ip`, `mac`, `target` (URL/dominio si aplica)
- `message`, `rule_id`, `source` (`ingest`|`evaluator`|`manual`)
- `status` (`open`|`acked`|`resolved`)
- `created_at`, `acked_at`, `resolved_at`, `resolved_by`

## API (implementada)

`GET /api/soc/alerts`, `GET /summary`, `POST /evaluate`, `PATCH /{id}`, `POST /{id}/enforce`. Evolutivo: ver `PENDIENTES.md` §9 (timer, V1/V3/V4/V6).

## UI (implementada)

- Menú SOC → **Alertas** (`/dashboard/soc/alerts`)
- Badge en subnav con contador `openHigh`
- Acciones: reconocer, resolver, bloquear (`enforce`)

### Popup de emergencia 24/7 (`SecurityAlertWatchdog`)

Componente global en `dashboard/layout.tsx` — activo con permiso `soc:view`.

| Aspecto | Comportamiento |
|---------|----------------|
| Detección | Poll `GET /api/soc/alerts?status=open` cada **12 s**; solo alertas **nuevas** tras login |
| Aviso visual | Overlay rojo a pantalla completa, animación pulsante |
| Sonido | Sirena Web Audio (`emergency-sound.ts`) hasta acción del operador |
| Pestaña oculta | Notificación nativa del navegador (si el usuario concede permiso) |
| **Silenciar** | Detiene sirena; alerta permanece en pestaña Alertas |
| **Atender y bloquear** | Segundo popup con bloqueo usuario/IP vía `POST /alerts/{id}/enforce` |

## Permisos

- Ver: `soc:view` (o `alerts:view`)
- Actuar: `soc:action` (o `alerts:action`)

---

## Implementación (MVP)

| Componente | Ubicación |
|------------|-----------|
| Tabla RDS | `scripts/migrate_security_alerts.py` |
| Store | `app/security_alerts_store.py` |
| Evaluador | `app/soc/alert_evaluator.py`, `scripts/evaluate_security_alerts.py` |
| API | `GET/PATCH/POST /api/soc/alerts/*` en `app/routers/soc.py` |
| UI | `/dashboard/soc/alerts` |

Variables opcionales en backend: `ALERT_TRAFFIC_BYTES_THRESHOLD`, `ALERT_TRAFFIC_WINDOW_MINUTES`, `ALERT_COMPLIANCE_MIN_PCT`, `ALERT_DEDUP_MINUTES`.

Pendiente evolutivo: V1, V3, V4, V6 y timer systemd — ver `PENDIENTES.md` §9.
